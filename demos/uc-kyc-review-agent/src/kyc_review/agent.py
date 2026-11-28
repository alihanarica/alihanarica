"""The KYC review agent.

It works through the review queue in due-date order, reads the checks through governed
Unity Catalog functions and proposes one of three outcomes:

* propose_clear: every check passed; a reviewer confirms and closes the case
* needs_review:  route to an analyst with the specific findings
* escalate:      strong screening match or high-risk customer; goes to a compliance officer

The agent never sees names or dates of birth, and it never closes a case. Every proposal
is written as pending_approval with the data version and the rules version it used.
"""
import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Callable, Optional

from .sql import RULES, Layout

AGENT_NAME = "kyc-review-agent/1.0"
REVIEW_ID = re.compile(r"^KYC-\d+$")
RULES_VERSION = hashlib.sha256(json.dumps(RULES, sort_keys=True).encode()).hexdigest()[:8]
PERSONAL_FIELDS = {"full_name", "date_of_birth", "extracted_name", "extracted_dob"}

ROUTING = {
    "propose_clear": "Reviewer confirms the checks and closes the case.",
    "needs_review": "Route to a KYC analyst to resolve the findings.",
    "escalate": "Escalate to a compliance officer before any contact with the customer.",
}


@dataclass
class Decision:
    decision_id: str
    created_at: datetime
    agent: str
    tool: str
    data_version: str
    rules_version: str
    subject_id: str
    proposed_outcome: str
    reason: str
    evidence_json: str
    status: str = "pending_approval"
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None


class KycReviewAgent:
    def __init__(self, run_sql: Callable[[str], list], table_version: Callable[[str], str],
                 layout: Layout = Layout()):
        self.run_sql = run_sql
        self.table_version = table_version
        self.L = layout
        self._today = None

    def explain(self, review: dict, checks: dict) -> str:
        outcome = checks["outcome"]
        if outcome == "propose_clear":
            what = (f"All checks passed: valid {checks['id_doc_type'].replace('_', ' ')}, "
                    f"name match {checks['name_match_score']:.2f}, date of birth matches, "
                    f"scan confidence {checks['ocr_confidence']:.2f}, no relevant screening match.")
        else:
            what = f"Findings: {checks['findings']}."
        return (f"{review['review_trigger']} review, {review['risk_rating']} risk, "
                f"due {review['due_date']}{self._overdue(review['due_date'])}. {what} {ROUTING[outcome]}")

    def _overdue(self, due) -> str:
        days = (self._today - due).days if self._today and due else 0
        return f" ({days} days overdue)" if days > 0 else ""

    def run(self, top_n: int = 20, now: Optional[datetime] = None) -> list:
        if not isinstance(top_n, int) or not 1 <= top_n <= 100:
            raise ValueError("top_n must be an integer between 1 and 100")
        now = now or datetime.now()
        self._today = now.date()
        version = str(self.table_version(f"{self.L.gold}.review_checks"))
        decisions = []
        for review in self.run_sql(f"SELECT * FROM {self.L.agent}.next_reviews_due({top_n})"):
            if not REVIEW_ID.match(review["review_id"]):  # tool output is data, not code
                continue
            rows = self.run_sql(
                f"SELECT * FROM {self.L.agent}.review_check_details('{review['review_id']}')")
            if not rows:
                continue
            checks = rows[0]
            if PERSONAL_FIELDS & set(checks):  # a guard, in case a tool is ever widened
                raise RuntimeError("Tool returned personal data; stopping.")
            outcome = checks["outcome"]
            key = f"{review['review_id']}|{version}|{RULES_VERSION}|{outcome}"
            decisions.append(Decision(
                decision_id=hashlib.sha256(key.encode()).hexdigest()[:16],
                created_at=now, agent=AGENT_NAME,
                tool=f"{self.L.agent}.next_reviews_due + review_check_details",
                data_version=version, rules_version=RULES_VERSION,
                subject_id=review["review_id"], proposed_outcome=outcome,
                reason=self.explain(review, checks),
                evidence_json=json.dumps(checks, default=str),
            ))
        return decisions


def as_rows(decisions: list) -> list:
    return [asdict(d) for d in decisions]
