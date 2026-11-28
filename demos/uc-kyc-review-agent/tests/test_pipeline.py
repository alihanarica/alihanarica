"""Tests for the local harness: the same SQL as the Databricks notebooks, transpiled to
DuckDB, plus the agent. They check the KYC rules and that no personal data leaks."""
import json
import sys
from pathlib import Path

import pytest
import sqlglot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kyc_review.agent import PERSONAL_FIELDS, KycReviewAgent  # noqa: E402
from kyc_review.data import generate, transliterate  # noqa: E402
from kyc_review.local import LocalPipeline  # noqa: E402
from kyc_review.sql import (RULES, Layout, audit_ddl, documents_from_volume,  # noqa: E402
                            gold_statements, governance_statements, row_filter_statements,
                            tool_ddl_databricks, tools)


@pytest.fixture(scope="module")
def pipe():
    p = LocalPipeline()
    p.decisions = p.run_all(top_n=40)
    return p


def checks(pipe, where="TRUE"):
    return pipe.query(f"SELECT * FROM {pipe.L.gold}.review_checks WHERE {where}")


def test_data_is_deterministic():
    assert generate(11) == generate(11)


def test_one_row_per_open_review(pipe):
    rows = checks(pipe)
    assert len(rows) == len(pipe.data["kyc_reviews"])
    assert len({r["review_id"] for r in rows}) == len(rows)


def test_expired_or_missing_documents_are_never_proposed_for_clearing(pipe):
    assert checks(pipe, "outcome = 'propose_clear' AND NOT id_document_valid") == []


def test_strong_screening_or_high_risk_always_escalates(pipe):
    rows = checks(pipe, f"max_screening_score >= {RULES['screening_escalate_from']} OR risk_rating = 'high'")
    assert rows and all(r["outcome"] == "escalate" for r in rows)


def test_clears_pass_every_rule(pipe):
    for r in checks(pipe, "outcome = 'propose_clear'"):
        assert r["name_match_score"] >= RULES["name_match_min"]
        assert r["dob_match"] and r["ocr_confidence"] >= RULES["ocr_confidence_min"]
        assert r["max_screening_score"] < RULES["screening_clear_below"]
        assert r["findings"] in ("", None)


def test_transliterated_names_match(pipe):
    """MUELLER on a document matches Müller in the customer record."""
    customers = {c["customer_id"]: c for c in pipe.data["customers"]}
    translit = [d for d in pipe.data["documents"]
                if d["doc_type"] != "proof_of_address"
                and d["extracted_name"] == transliterate(customers[d["customer_id"]]["full_name"]).upper()
                and transliterate(customers[d["customer_id"]]["full_name"]) != customers[d["customer_id"]]["full_name"]]
    assert translit, "the generator should plant transliterated names"
    for d in translit:
        row = checks(pipe, f"customer_id = '{d['customer_id']}'")
        if row:
            assert row[0]["name_match_score"] == 1.0


def test_every_non_clear_case_has_findings(pipe):
    rows = checks(pipe, "outcome <> 'propose_clear'")
    assert all(r["findings"] for r in rows)


def test_tools_and_gold_hold_no_personal_data(pipe):
    gold_cols = set(checks(pipe)[0])
    assert not PERSONAL_FIELDS & gold_cols
    for t in tools(pipe.L):
        assert not PERSONAL_FIELDS & {c for c, _ in t["returns"]}


def test_queue_summary_adds_up(pipe):
    total = sum(r["reviews"] for r in pipe.query(f"SELECT * FROM {pipe.L.agent}.queue_summary()"))
    assert total == len(pipe.data["kyc_reviews"])


def test_agent_only_proposes_and_logs_versions(pipe):
    assert len(pipe.decisions) == 40
    for d in pipe.decisions:
        assert d.status == "pending_approval" and d.approved_by is None
        assert d.rules_version and d.data_version
        assert not PERSONAL_FIELDS & set(json.loads(d.evidence_json))
    logged = pipe.query(f"SELECT COUNT(*) AS n FROM {pipe.L.audit}.review_decisions")[0]["n"]
    assert logged == 40


def test_agent_follows_the_queue_order(pipe):
    due = [pipe.query(f"SELECT due_date FROM {pipe.L.gold}.review_checks WHERE review_id = '{d.subject_id}'")[0]["due_date"]
           for d in pipe.decisions]
    assert due == sorted(due)


def test_agent_stops_if_a_tool_returns_personal_data(pipe):
    def leaky(sql):
        rows = pipe.query(sql)
        return [dict(r, full_name="X") for r in rows] if "review_check_details" in sql else rows
    with pytest.raises(RuntimeError):
        KycReviewAgent(leaky, lambda t: "local", pipe.L).run(top_n=1)


def test_agent_rejects_bad_input(pipe):
    for bad in (0, 101, "5 OR 1=1"):
        with pytest.raises(ValueError):
            KycReviewAgent(pipe.query, lambda t: "local", pipe.L).run(top_n=bad)


def test_databricks_sql_parses():
    L = Layout()
    for s in gold_statements(L) + [tool_ddl_databricks(L, t) for t in tools(L)] + [audit_ddl(L),
                                                                                    documents_from_volume(L)]:
        sqlglot.parse_one(s, read="databricks")
    for s in governance_statements(L) + row_filter_statements(L):
        assert f"{L.catalog}.{L.prefix}_" in s
