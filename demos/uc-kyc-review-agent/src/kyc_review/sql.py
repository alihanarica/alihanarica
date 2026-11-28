"""All SQL for the KYC demo, written once in Databricks SQL.

The notebooks run it on Databricks with Unity Catalog. The local harness transpiles the
query parts to DuckDB with sqlglot. Masks, row filters, tags, volumes and grants run
only on Databricks.
"""
from dataclasses import dataclass

from .data import AS_OF

# Thresholds a compliance team would own and sign off. Kept in one place on purpose.
RULES = {
    "name_match_min": 0.92,     # after transliteration (ü = ue, ß = ss)
    "ocr_confidence_min": 0.90,
    "screening_clear_below": 0.60,
    "screening_escalate_from": 0.85,
}


@dataclass(frozen=True)
class Layout:
    catalog: str = "workspace"
    prefix: str = "kyc"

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

    def volume_path(self) -> str:
        return f"/Volumes/{self.catalog}/{self.prefix}_raw/kyc_documents"

    def schemas(self):
        return {
            self.raw: "Customer master data, review cases, document extractions and screening hits.",
            self.gold: "KYC checks per open review, built from the raw layer. Holds no names or dates of birth.",
            self.agent: "Governed SQL functions that the review agent may call. Read-only.",
            self.gov: "Policy objects: masking and row-filter functions and their mapping tables.",
            self.audit: "Decision records. The agent proposes; a person decides.",
        }


AS_OF_SQL = f"DATE'{AS_OF.date().isoformat()}'"


def _norm(expr: str) -> str:
    """Lower case and German or Turkish transliteration, so Müller matches MUELLER."""
    out = f"LOWER({expr})"
    for a, b in [("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), ("ı", "i")]:
        out = f"REPLACE({out}, '{a}', '{b}')"
    return out


def gold_statements(L: Layout) -> list:
    r = RULES
    checks = f"""
CREATE OR REPLACE TABLE {L.gold}.review_checks
COMMENT 'One row per open KYC review with the result of each check. No names or dates of birth.'
AS
WITH id_docs AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY expiry_date DESC, doc_id) AS rn
  FROM {L.raw}.documents
  WHERE doc_type IN ('passport', 'national_id', 'residence_permit')
),
best_id AS (SELECT * FROM id_docs WHERE rn = 1),
screening AS (
  SELECT customer_id, MAX(match_score) AS max_screening_score, COUNT(*) AS screening_hits
  FROM {L.raw}.screening_hits GROUP BY customer_id
),
checks AS (
  SELECT rv.review_id, rv.customer_id, c.branch_region, c.risk_rating, c.segment, rv.review_trigger,
         rv.due_date,
         b.doc_id AS id_doc_id, b.doc_type AS id_doc_type,
         b.doc_id IS NOT NULL AS has_id_document,
         COALESCE(b.expiry_date >= {AS_OF_SQL}, FALSE) AS id_document_valid,
         CASE WHEN b.doc_id IS NULL THEN 0.0 ELSE ROUND(1 - levenshtein({_norm('c.full_name')}, {_norm('b.extracted_name')})
              / GREATEST(LENGTH({_norm('c.full_name')}), LENGTH({_norm('b.extracted_name')})), 3) END AS name_match_score,
         COALESCE(b.extracted_dob = c.date_of_birth, FALSE) AS dob_match,
         COALESCE(b.ocr_confidence, 0.0) AS ocr_confidence,
         COALESCE(s.max_screening_score, 0.0) AS max_screening_score,
         COALESCE(s.screening_hits, 0) AS screening_hits
  FROM {L.raw}.kyc_reviews rv
  JOIN {L.raw}.customers c ON c.customer_id = rv.customer_id
  LEFT JOIN best_id b ON b.customer_id = rv.customer_id
  LEFT JOIN screening s ON s.customer_id = rv.customer_id
),
decided AS (
  SELECT *,
    CASE
      WHEN max_screening_score >= {r['screening_escalate_from']} OR risk_rating = 'high' THEN 'escalate'
      WHEN id_document_valid AND name_match_score >= {r['name_match_min']} AND dob_match
           AND ocr_confidence >= {r['ocr_confidence_min']}
           AND max_screening_score < {r['screening_clear_below']} THEN 'propose_clear'
      ELSE 'needs_review'
    END AS outcome,
    CONCAT_WS('; ',
      CASE WHEN risk_rating = 'high' THEN 'high-risk customer' END,
      CASE WHEN max_screening_score >= {r['screening_escalate_from']} THEN 'strong screening match' END,
      CASE WHEN max_screening_score >= {r['screening_clear_below']}
            AND max_screening_score < {r['screening_escalate_from']} THEN 'possible screening match' END,
      CASE WHEN NOT has_id_document THEN 'no identity document' END,
      CASE WHEN has_id_document AND NOT id_document_valid THEN 'identity document expired' END,
      CASE WHEN has_id_document AND name_match_score < {r['name_match_min']} THEN 'name does not match document' END,
      CASE WHEN has_id_document AND NOT dob_match THEN 'date of birth does not match document' END,
      CASE WHEN has_id_document AND ocr_confidence < {r['ocr_confidence_min']} THEN 'document scan unclear' END
    ) AS findings
  FROM checks
)
SELECT *, ROW_NUMBER() OVER (ORDER BY due_date, review_id) AS queue_rank
FROM decided
"""
    return [checks]


def tools(L: Layout) -> list:
    common = [("queue_rank", "INT"), ("review_id", "STRING"), ("branch_region", "STRING"),
              ("risk_rating", "STRING"), ("review_trigger", "STRING"), ("due_date", "DATE"),
              ("outcome", "STRING"), ("findings", "STRING")]
    return [
        {
            "name": "next_reviews_due",
            "comment": "Agent tool. Open KYC reviews in due-date order with the outcome of the "
                       "automated checks. Returns no names or dates of birth. Read-only.",
            "params": [("top_n", "INT", "How many reviews to return, earliest due date first")],
            "returns": common,
            "from": f"{L.gold}.review_checks WHERE queue_rank <= top_n",
            "order": "queue_rank",
        },
        {
            "name": "review_check_details",
            "comment": "Agent tool. Every check behind one KYC review: document validity, name and "
                       "date-of-birth match, scan quality and screening. Returns no personal data. Read-only.",
            "params": [("review", "STRING", "Review ID, for example KYC-70012")],
            "returns": [("review_id", "STRING"), ("id_doc_type", "STRING"), ("has_id_document", "BOOLEAN"),
                        ("id_document_valid", "BOOLEAN"), ("name_match_score", "DOUBLE"),
                        ("dob_match", "BOOLEAN"), ("ocr_confidence", "DOUBLE"),
                        ("max_screening_score", "DOUBLE"), ("screening_hits", "BIGINT"),
                        ("outcome", "STRING"), ("findings", "STRING")],
            "from": f"{L.gold}.review_checks WHERE review_id = review",
            "order": "review_id",
        },
        {
            "name": "queue_summary",
            "comment": "Agent tool. Number of open reviews by outcome and region. Read-only.",
            "params": [],
            "returns": [("branch_region", "STRING"), ("outcome", "STRING"), ("reviews", "BIGINT")],
            "from": f"(SELECT branch_region, outcome, COUNT(*) AS reviews FROM {L.gold}.review_checks "
                    f"GROUP BY branch_region, outcome) q",
            "order": "branch_region, outcome",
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


def documents_from_volume(L: Layout) -> str:
    """Build the documents table from the extraction records stored in the volume."""
    return (f"CREATE OR REPLACE TABLE {L.raw}.documents "
            f"COMMENT 'Document extraction records, loaded from the {L.prefix}_raw.kyc_documents volume.' AS "
            f"SELECT CAST(doc_id AS STRING) AS doc_id, CAST(customer_id AS STRING) AS customer_id, "
            f"CAST(doc_type AS STRING) AS doc_type, CAST(issuing_country AS STRING) AS issuing_country, "
            f"CAST(expiry_date AS DATE) AS expiry_date, CAST(extracted_name AS STRING) AS extracted_name, "
            f"CAST(extracted_dob AS DATE) AS extracted_dob, CAST(ocr_confidence AS DOUBLE) AS ocr_confidence, "
            f"CAST(file_path AS STRING) AS file_path "
            f"FROM read_files('{L.volume_path()}/', format => 'json')")


def governance_statements(L: Layout) -> list:
    """Databricks-only policy statements. Policy functions use IF NOT EXISTS so a rerun does
    not try to replace a function that a mask or row filter is still using."""
    steward = (f"EXISTS (SELECT 1 FROM {L.gov}.data_stewards d WHERE d.user_email = current_user())")
    return [
        f"CREATE TABLE IF NOT EXISTS {L.gov}.data_stewards (user_email STRING COMMENT 'Sees unmasked personal data') "
        f"COMMENT 'Compliance staff allowed to see names and dates of birth.'",
        f"CREATE TABLE IF NOT EXISTS {L.gov}.region_access (user_email STRING, region STRING) "
        f"COMMENT 'Which branch regions each reviewer may see. Used by the row filter.'",
        f"MERGE INTO {L.gov}.data_stewards t USING (SELECT current_user() AS user_email) s "
        f"ON t.user_email = s.user_email WHEN NOT MATCHED THEN INSERT *",
        f"MERGE INTO {L.gov}.region_access t USING (SELECT DISTINCT current_user() AS user_email, "
        f"branch_region AS region FROM {L.raw}.customers) s ON t.user_email = s.user_email "
        f"AND t.region = s.region WHEN NOT MATCHED THEN INSERT *",
        f"CREATE FUNCTION IF NOT EXISTS {L.gov}.mask_text(v STRING) RETURNS STRING "
        f"COMMENT 'Column mask for personal text fields: visible to data stewards only.' "
        f"RETURN CASE WHEN {steward} THEN v ELSE '*** masked ***' END",
        f"CREATE FUNCTION IF NOT EXISTS {L.gov}.mask_date(v DATE) RETURNS DATE "
        f"COMMENT 'Column mask for personal dates: visible to data stewards only.' "
        f"RETURN CASE WHEN {steward} THEN v ELSE CAST(NULL AS DATE) END",
        f"ALTER TABLE {L.raw}.customers ALTER COLUMN full_name SET MASK {L.gov}.mask_text",
        f"ALTER TABLE {L.raw}.customers ALTER COLUMN date_of_birth SET MASK {L.gov}.mask_date",
        f"ALTER TABLE {L.raw}.documents ALTER COLUMN extracted_name SET MASK {L.gov}.mask_text",
        f"ALTER TABLE {L.raw}.documents ALTER COLUMN extracted_dob SET MASK {L.gov}.mask_date",
        f"CREATE FUNCTION IF NOT EXISTS {L.gov}.region_filter(row_region STRING) RETURNS BOOLEAN "
        f"COMMENT 'Row filter: reviewers see only their own branch regions.' "
        f"RETURN EXISTS (SELECT 1 FROM {L.gov}.region_access a "
        f"WHERE a.user_email = current_user() AND a.region = row_region)",
        f"ALTER TABLE {L.raw}.customers ALTER COLUMN full_name SET TAGS ('pii' = 'name')",
        f"ALTER TABLE {L.raw}.customers ALTER COLUMN date_of_birth SET TAGS ('pii' = 'date_of_birth')",
        f"ALTER TABLE {L.raw}.documents ALTER COLUMN extracted_name SET TAGS ('pii' = 'name')",
        f"ALTER TABLE {L.raw}.documents ALTER COLUMN extracted_dob SET TAGS ('pii' = 'date_of_birth')",
        f"ALTER TABLE {L.raw}.customers SET TAGS ('domain' = 'kyc', 'contains_pii' = 'true')",
    ]


def row_filter_statements(L: Layout) -> list:
    return [
        f"ALTER TABLE {L.gold}.review_checks SET ROW FILTER {L.gov}.region_filter ON (branch_region)",
        f"ALTER TABLE {L.gold}.review_checks SET TAGS ('domain' = 'kyc', 'layer' = 'gold', 'contains_pii' = 'false')",
    ]


def audit_ddl(L: Layout) -> str:
    return (f"CREATE TABLE IF NOT EXISTS {L.audit}.review_decisions ("
            "decision_id STRING COMMENT 'Stable ID for this proposal', "
            "created_at TIMESTAMP COMMENT 'When the agent made the proposal', "
            "agent STRING COMMENT 'Agent name and version', "
            "tool STRING COMMENT 'Unity Catalog functions the agent called', "
            "data_version STRING COMMENT 'Delta version of the checks table the agent read', "
            "rules_version STRING COMMENT 'Version of the check thresholds', "
            "subject_id STRING COMMENT 'KYC review the proposal is about', "
            "proposed_outcome STRING COMMENT 'propose_clear, needs_review or escalate', "
            "reason STRING COMMENT 'Plain-language reason, built from tool output', "
            "evidence_json STRING COMMENT 'Check results the proposal is based on; no personal data', "
            "status STRING COMMENT 'pending_approval, approved or rejected', "
            "approved_by STRING COMMENT 'Person who approved or rejected', "
            "approved_at TIMESTAMP COMMENT 'When they did it') "
            "COMMENT 'Decision records. The agent never closes a review; a person does.'")
