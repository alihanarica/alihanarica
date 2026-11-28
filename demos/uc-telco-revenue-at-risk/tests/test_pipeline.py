"""Tests for the local harness. They run the same SQL that the Databricks notebooks run,
transpiled to DuckDB, and check the numbers and the agent's behaviour."""
import sys
from pathlib import Path

import pytest
import sqlglot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from telco_rar.agent import RevenueAtRiskAgent  # noqa: E402
from telco_rar.data import generate  # noqa: E402
from telco_rar.local import LocalPipeline  # noqa: E402
from telco_rar.sql import (Layout, audit_ddl, gold_statements, governance_statements,  # noqa: E402
                           row_filter_statements, tool_ddl_databricks, tools)


@pytest.fixture(scope="module")
def pipe():
    p = LocalPipeline()
    p.decisions = p.run_all(top_n=10)
    return p


def test_data_is_deterministic_and_consistent():
    a, b = generate(7), generate(7)
    assert a == b
    customers = {c["customer_id"] for c in a["customers"]}
    sites = {s["site_id"] for s in a["sites"]}
    assert all(cs["customer_id"] in customers and cs["site_id"] in sites for cs in a["customer_sites"])
    assert all(i["site_id"] in sites for i in a["network_incidents"])


def test_every_open_incident_is_ranked_once(pipe):
    rows = pipe.query(f"SELECT incident_id, priority_rank FROM {pipe.L.gold}.incident_exposure")
    open_ids = {i["incident_id"] for i in pipe.data["network_incidents"] if i["status"] == "open"}
    affected = {cs["site_id"] for cs in pipe.data["customer_sites"]}
    expected = {i["incident_id"] for i in pipe.data["network_incidents"]
                if i["status"] == "open" and i["site_id"] in affected}
    assert {r["incident_id"] for r in rows} == expected <= open_ids
    assert sorted(r["priority_rank"] for r in rows) == list(range(1, len(rows) + 1))


def test_penalties_never_exceed_the_contract_cap(pipe):
    over = pipe.query(f"""
        SELECT COUNT(*) AS n FROM {pipe.L.gold}.customer_exposure e
        JOIN {pipe.L.raw}.sla_contracts s USING (customer_id)
        WHERE e.penalty_exposure_eur > s.monthly_penalty_cap_eur + 0.01""")[0]["n"]
    assert over == 0


def test_degraded_service_carries_no_sla_penalty(pipe):
    p3 = pipe.query(f"SELECT SUM(penalty_exposure_eur) AS p FROM {pipe.L.gold}.customer_exposure "
                    f"WHERE severity = 'P3'")[0]["p"]
    assert (p3 or 0) == 0


def test_revenue_at_risk_adds_up(pipe):
    bad = pipe.query(f"""SELECT COUNT(*) AS n FROM {pipe.L.gold}.customer_exposure
        WHERE ABS(revenue_at_risk_eur - penalty_exposure_eur - churn_exposure_eur) > 0.02""")[0]["n"]
    assert bad == 0


def test_tools_return_ranked_and_consistent_rows(pipe):
    top = pipe.query(f"SELECT * FROM {pipe.L.agent}.top_incidents_at_risk(5)")
    assert [r["priority_rank"] for r in top] == [1, 2, 3, 4, 5]
    values = [r["revenue_at_risk_eur"] for r in top]
    assert values == sorted(values, reverse=True)
    first = top[0]
    cust = pipe.query(f"SELECT * FROM {pipe.L.agent}.customers_at_risk('{first['incident_id']}')")
    assert len(cust) == first["customers_affected"]
    assert abs(sum(c["revenue_at_risk_eur"] for c in cust) - first["revenue_at_risk_eur"]) <= 1


def test_tools_expose_no_contact_data():
    for t in tools(Layout()):
        assert "contact_phone" not in {c for c, _ in t["returns"]}


def test_agent_only_proposes(pipe):
    assert len(pipe.decisions) == 10
    assert all(d.status == "pending_approval" and d.approved_by is None for d in pipe.decisions)
    logged = pipe.query(f"SELECT COUNT(*) AS n FROM {pipe.L.audit}.agent_decisions "
                        f"WHERE status = 'pending_approval'")[0]["n"]
    assert logged == 10


def test_agent_policy(pipe):
    for d in pipe.decisions:
        inc = pipe.query(f"SELECT * FROM {pipe.L.gold}.incident_exposure "
                         f"WHERE incident_id = '{d.subject_id}'")[0]
        if inc["severity"] == "P1":
            assert d.proposed_action.startswith("dispatch_field_team")
        assert f"{inc['customers_affected']} enterprise customers" in d.reason


def test_decision_ids_are_stable(pipe):
    again = LocalPipeline().run_all(top_n=10)
    assert [d.decision_id for d in again] == [d.decision_id for d in pipe.decisions]


def test_agent_rejects_bad_input(pipe):
    agent = RevenueAtRiskAgent(pipe.query, lambda t: "local", pipe.L)
    for bad in (0, 51, "10; DROP TABLE x"):
        with pytest.raises(ValueError):
            agent.run(top_n=bad)


def test_databricks_sql_parses():
    L = Layout()
    statements = gold_statements(L) + [tool_ddl_databricks(L, t) for t in tools(L)] + [audit_ddl(L)]
    for s in statements:
        sqlglot.parse_one(s, read="databricks")
    # Policy statements use Unity Catalog syntax that sqlglot keeps as raw commands;
    # check that each one at least names an object in this demo's layout.
    for s in governance_statements(L) + row_filter_statements(L):
        assert f"{L.catalog}.{L.prefix}_" in s
