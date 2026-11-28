"""All SQL for the demo, written once in Databricks SQL.

The notebooks run these statements on Databricks with Unity Catalog. The local test
harness transpiles the query parts to DuckDB with sqlglot, so the same logic is tested
outside Databricks. Governance statements (masks, row filters, tags, grants) only run
on Databricks.
"""
from dataclasses import dataclass

from .data import AS_OF


@dataclass(frozen=True)
class Layout:
    """Where every object lives: <catalog>.<prefix>_<layer>.<object>."""
    catalog: str = "workspace"
    prefix: str = "telco"

    @property
    def raw(self): return f"{self.catalog}.{self.prefix}_raw"
    @property
    def gold(self): return f"{self.catalog}.{self.prefix}_gold"
    @property
    def agent(self): return f"{self.catalog}.{self.prefix}_agent"
    @property
    def gov(self): return f"{self.catalog}.{self.prefix}_gov"
    @property
    def audit(self): return f"{self.catalog}.{self.prefix}_audit"

    def schemas(self):
        return {
            self.raw: "Source data as delivered by the network, CRM and contract systems.",
            self.gold: "Revenue-at-risk tables built from the raw layer. Lineage is tracked by Unity Catalog.",
            self.agent: "Governed SQL functions that the agent is allowed to call. Read-only.",
            self.gov: "Policy objects: masking and row-filter functions and their mapping tables.",
            self.audit: "Decision records written by the agent and completed by people.",
        }


AS_OF_SQL = f"DATE'{AS_OF.date().isoformat()}'"


def gold_statements(L: Layout) -> list:
    """CREATE TABLE AS SELECT statements for the gold layer, in run order."""
    customer_exposure = f"""
CREATE OR REPLACE TABLE {L.gold}.customer_exposure
COMMENT 'Revenue at risk per open incident and affected customer: SLA penalty exposure plus churn exposure.'
AS
WITH open_incidents AS (
  SELECT incident_id, site_id, severity, affected_service, hours_open, est_restore_hours,
         hours_open + est_restore_hours AS expected_outage_hours,
         -- P1 = service down, P2 = partial outage, P3 = degraded (no SLA penalty).
         CASE severity WHEN 'P1' THEN 1.0 WHEN 'P2' THEN 0.5 ELSE 0.0 END AS penalty_weight,
         CASE severity WHEN 'P1' THEN 1.0 WHEN 'P2' THEN 0.5 ELSE 0.2 END AS severity_weight
  FROM {L.raw}.network_incidents
  WHERE status = 'open'
),
accounts AS (
  SELECT c.customer_id, c.company_name, c.segment, c.account_manager, c.monthly_revenue_eur,
         s.sla_tier, s.penalty_per_hour_eur, s.monthly_penalty_cap_eur,
         LEAST(0.6,
               CASE WHEN DATEDIFF(c.contract_end_date, {AS_OF_SQL}) < 180 THEN 0.25
                    WHEN DATEDIFF(c.contract_end_date, {AS_OF_SQL}) < 365 THEN 0.12
                    ELSE 0.05 END
               + 0.03 * c.complaints_90d) AS churn_propensity
  FROM {L.raw}.customers c
  JOIN {L.raw}.sla_contracts s ON s.customer_id = c.customer_id
),
exposure AS (
  SELECT o.incident_id, o.site_id, st.city, st.region, o.severity, o.affected_service,
         o.hours_open, o.est_restore_hours, o.expected_outage_hours,
         a.customer_id, a.company_name, a.segment, a.sla_tier, a.account_manager,
         ROUND(LEAST(o.expected_outage_hours * o.penalty_weight * a.penalty_per_hour_eur,
                     a.monthly_penalty_cap_eur), 2)
           AS penalty_exposure_eur,
         -- Assumption: one serious outage adds 15% of the account's churn propensity.
         ROUND(a.churn_propensity * o.severity_weight * 0.15 * a.monthly_revenue_eur * 12, 2)
           AS churn_exposure_eur
  FROM open_incidents o
  JOIN {L.raw}.customer_sites cs ON cs.site_id = o.site_id
  JOIN accounts a ON a.customer_id = cs.customer_id
  JOIN {L.raw}.sites st ON st.site_id = o.site_id
)
SELECT *, ROUND(penalty_exposure_eur + churn_exposure_eur, 2) AS revenue_at_risk_eur
FROM exposure
"""
    incident_exposure = f"""
CREATE OR REPLACE TABLE {L.gold}.incident_exposure
COMMENT 'Open incidents ranked by enterprise revenue at risk. One row per incident.'
AS
SELECT incident_id, site_id, city, region, severity, affected_service,
       hours_open, est_restore_hours, expected_outage_hours,
       COUNT(*) AS customers_affected,
       SUM(CASE WHEN sla_tier = 'Platinum' THEN 1 ELSE 0 END) AS platinum_customers,
       ROUND(SUM(penalty_exposure_eur), 0) AS penalty_exposure_eur,
       ROUND(SUM(churn_exposure_eur), 0) AS churn_exposure_eur,
       ROUND(SUM(revenue_at_risk_eur), 0) AS revenue_at_risk_eur,
       ROW_NUMBER() OVER (ORDER BY SUM(revenue_at_risk_eur) DESC, incident_id) AS priority_rank
FROM {L.gold}.customer_exposure
GROUP BY incident_id, site_id, city, region, severity, affected_service,
         hours_open, est_restore_hours, expected_outage_hours
"""
    return [customer_exposure, incident_exposure]


# Agent tools. Each one becomes a Unity Catalog SQL table function on Databricks and a
# DuckDB table macro in the local harness. The agent can call these and nothing else.
def tools(L: Layout) -> list:
    return [
        {
            "name": "top_incidents_at_risk",
            "comment": "Agent tool. Open network incidents ranked by enterprise revenue at risk "
                       "(SLA penalty exposure plus churn exposure). Read-only.",
            "params": [("top_n", "INT", "How many incidents to return, highest revenue at risk first")],
            "returns": [("priority_rank", "INT"), ("incident_id", "STRING"), ("site_id", "STRING"),
                        ("city", "STRING"), ("region", "STRING"), ("severity", "STRING"),
                        ("affected_service", "STRING"), ("expected_outage_hours", "DOUBLE"),
                        ("customers_affected", "BIGINT"), ("platinum_customers", "BIGINT"),
                        ("penalty_exposure_eur", "DOUBLE"), ("churn_exposure_eur", "DOUBLE"),
                        ("revenue_at_risk_eur", "DOUBLE")],
            "from": f"{L.gold}.incident_exposure WHERE priority_rank <= top_n",
            "order": "priority_rank",
        },
        {
            "name": "customers_at_risk",
            "comment": "Agent tool. Customers affected by one open incident, largest exposure first. "
                       "Returns no personal contact data. Read-only.",
            "params": [("incident", "STRING", "Incident ID, for example INC-4007")],
            "returns": [("customer_id", "STRING"), ("company_name", "STRING"), ("segment", "STRING"),
                        ("sla_tier", "STRING"), ("account_manager", "STRING"),
                        ("penalty_exposure_eur", "DOUBLE"), ("churn_exposure_eur", "DOUBLE"),
                        ("revenue_at_risk_eur", "DOUBLE")],
            "from": f"{L.gold}.customer_exposure WHERE incident_id = incident",
            "order": "revenue_at_risk_eur DESC, customer_id",
        },
    ]


def tool_select(tool: dict) -> str:
    cols = ", ".join(f"CAST({c} AS {t}) AS {c}" for c, t in tool["returns"])
    return f"SELECT {cols} FROM {tool['from']} ORDER BY {tool['order']}"


def tool_ddl_databricks(L: Layout, tool: dict) -> str:
    params = ", ".join(f"{p} {t} COMMENT '{c}'" for p, t, c in tool["params"])
    returns = ", ".join(f"{c} {t}" for c, t in tool["returns"])
    return (f"CREATE OR REPLACE FUNCTION {L.agent}.{tool['name']}({params})\n"
            f"RETURNS TABLE ({returns})\n"
            f"COMMENT '{tool['comment']}'\n"
            f"RETURN {tool_select(tool)}")


def governance_statements(L: Layout) -> list:
    """Databricks-only policy statements, in run order (after the raw tables exist).

    Policy functions use IF NOT EXISTS so a rerun does not try to replace a function
    that a mask or row filter is still using."""
    return [
        # Who may see unmasked personal data, and which regions each person may see.
        f"CREATE TABLE IF NOT EXISTS {L.gov}.data_stewards (user_email STRING COMMENT 'Sees unmasked contact data') "
        f"COMMENT 'People allowed to see unmasked customer contact data.'",
        f"CREATE TABLE IF NOT EXISTS {L.gov}.region_access (user_email STRING, region STRING) "
        f"COMMENT 'Which operations regions each person may see. Used by the row filter.'",
        f"MERGE INTO {L.gov}.data_stewards t USING (SELECT current_user() AS user_email) s "
        f"ON t.user_email = s.user_email WHEN NOT MATCHED THEN INSERT *",
        f"MERGE INTO {L.gov}.region_access t USING (SELECT DISTINCT current_user() AS user_email, region "
        f"FROM {L.raw}.sites) s ON t.user_email = s.user_email AND t.region = s.region "
        f"WHEN NOT MATCHED THEN INSERT *",
        # Column mask: contact phones are visible only to data stewards.
        f"CREATE FUNCTION IF NOT EXISTS {L.gov}.mask_contact(contact STRING) RETURNS STRING "
        f"COMMENT 'Column mask: shows contact data only to data stewards.' "
        f"RETURN CASE WHEN EXISTS (SELECT 1 FROM {L.gov}.data_stewards d WHERE d.user_email = current_user()) "
        f"THEN contact ELSE '*** masked ***' END",
        f"ALTER TABLE {L.raw}.customers ALTER COLUMN contact_phone SET MASK {L.gov}.mask_contact",
        # Row filter: operations staff see only their own regions.
        f"CREATE FUNCTION IF NOT EXISTS {L.gov}.region_filter(row_region STRING) RETURNS BOOLEAN "
        f"COMMENT 'Row filter: returns rows only for regions the current user may see.' "
        f"RETURN EXISTS (SELECT 1 FROM {L.gov}.region_access a "
        f"WHERE a.user_email = current_user() AND a.region = row_region)",
        # Tags for discovery and policy.
        f"ALTER TABLE {L.raw}.customers ALTER COLUMN contact_phone SET TAGS ('pii' = 'phone')",
        f"ALTER TABLE {L.raw}.customers SET TAGS ('domain' = 'telco', 'contains_pii' = 'true')",
        f"ALTER TABLE {L.raw}.network_incidents SET TAGS ('domain' = 'telco', 'source' = 'network operations')",
    ]


def row_filter_statements(L: Layout) -> list:
    """Applied after each gold rebuild, because CREATE OR REPLACE drops table policies."""
    return [
        f"ALTER TABLE {L.gold}.customer_exposure SET ROW FILTER {L.gov}.region_filter ON (region)",
        f"ALTER TABLE {L.gold}.incident_exposure SET ROW FILTER {L.gov}.region_filter ON (region)",
        f"ALTER TABLE {L.gold}.incident_exposure SET TAGS ('domain' = 'telco', 'layer' = 'gold')",
    ]


def audit_ddl(L: Layout) -> str:
    return (f"CREATE TABLE IF NOT EXISTS {L.audit}.agent_decisions ("
            "decision_id STRING COMMENT 'Stable ID for this proposal', "
            "created_at TIMESTAMP COMMENT 'When the agent made the proposal', "
            "agent STRING COMMENT 'Agent name and version', "
            "tool STRING COMMENT 'Unity Catalog function the agent called', "
            "data_version STRING COMMENT 'Delta version of the gold table the agent read', "
            "subject_id STRING COMMENT 'Incident the proposal is about', "
            "proposed_action STRING COMMENT 'What the agent proposes', "
            "reason STRING COMMENT 'Plain-language reason, built from tool output', "
            "evidence_json STRING COMMENT 'Tool rows the proposal is based on', "
            "status STRING COMMENT 'pending_approval, approved or rejected', "
            "approved_by STRING COMMENT 'Person who approved or rejected', "
            "approved_at TIMESTAMP COMMENT 'When they did it') "
            "COMMENT 'Decision records. The agent writes proposals; only people approve them.'")
