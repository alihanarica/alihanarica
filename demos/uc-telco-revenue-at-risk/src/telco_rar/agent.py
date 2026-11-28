"""The revenue-at-risk agent.

The agent only reads through governed Unity Catalog functions, proposes an action for
each incident, explains why, and writes a decision record. It never acts on its own:
every record starts as pending_approval and a person approves or rejects it.

The same code runs on Databricks (Spark SQL) and locally (DuckDB). The caller passes
two small functions: one that runs a query and returns rows as dicts, and one that
returns the current version of a table.
"""
import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Callable, Optional

from .sql import Layout

AGENT_NAME = "revenue-at-risk-agent/1.0"
INCIDENT_ID = re.compile(r"^INC-\d+$")


@dataclass
class Decision:
    decision_id: str
    created_at: datetime
    agent: str
    tool: str
    data_version: str
    subject_id: str
    proposed_action: str
    reason: str
    evidence_json: str
    status: str = "pending_approval"
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None


class RevenueAtRiskAgent:
    def __init__(self, run_sql: Callable[[str], list], table_version: Callable[[str], str],
                 layout: Layout = Layout(), high_risk_eur: float = 400_000):
        self.run_sql = run_sql
        self.table_version = table_version
        self.L = layout
        self.high_risk_eur = high_risk_eur

    # --- policy -----------------------------------------------------------------------
    def propose(self, incident: dict, customers: list) -> tuple:
        """Return (action, reason). Deterministic and easy to audit on purpose."""
        rar = incident["revenue_at_risk_eur"]
        if incident["severity"] == "P1" or rar >= self.high_risk_eur:
            action = "dispatch_field_team_and_brief_account_managers"
        elif incident["platinum_customers"] > 0:
            action = "brief_account_managers"
        else:
            action = "monitor_restore_plan"
        top = customers[0] if customers else None
        reason = (
            f"{incident['customers_affected']} enterprise customers affected at {incident['city']} "
            f"({incident['severity']}, {incident['affected_service']}). "
            f"EUR {rar:,.0f} at risk: EUR {incident['penalty_exposure_eur']:,.0f} SLA penalty exposure "
            f"and EUR {incident['churn_exposure_eur']:,.0f} churn exposure."
        )
        if top:
            reason += (f" Largest exposure: {top['company_name']} ({top['sla_tier']}), "
                       f"account manager {top['account_manager']}.")
        return action, reason

    # --- run --------------------------------------------------------------------------
    def run(self, top_n: int = 10, now: Optional[datetime] = None) -> list:
        if not isinstance(top_n, int) or not 1 <= top_n <= 50:
            raise ValueError("top_n must be an integer between 1 and 50")
        now = now or datetime.now()
        version = str(self.table_version(f"{self.L.gold}.incident_exposure"))
        incidents = self.run_sql(f"SELECT * FROM {self.L.agent}.top_incidents_at_risk({top_n})")
        decisions = []
        for inc in incidents:
            if not INCIDENT_ID.match(inc["incident_id"]):  # tool output is data, not code
                continue
            customers = self.run_sql(
                f"SELECT * FROM {self.L.agent}.customers_at_risk('{inc['incident_id']}')")
            action, reason = self.propose(inc, customers)
            evidence = {"incident": inc, "top_customers": customers[:3]}
            key = f"{inc['incident_id']}|{version}|{action}"
            decisions.append(Decision(
                decision_id=hashlib.sha256(key.encode()).hexdigest()[:16],
                created_at=now, agent=AGENT_NAME,
                tool=f"{self.L.agent}.top_incidents_at_risk + customers_at_risk",
                data_version=version, subject_id=inc["incident_id"],
                proposed_action=action, reason=reason,
                evidence_json=json.dumps(evidence, default=str),
            ))
        return decisions


def as_rows(decisions: list) -> list:
    return [asdict(d) for d in decisions]
