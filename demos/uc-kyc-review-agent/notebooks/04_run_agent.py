# Databricks notebook source
# MAGIC %md
# MAGIC # 4. Run the agent and approve its proposals
# MAGIC
# MAGIC The agent works through the queue in due-date order, reads the checks through the Unity Catalog tools and proposes an outcome:
# MAGIC `propose_clear`, `needs_review` or `escalate`. Every record starts as `pending_approval` and carries the data version and the rules version.
# MAGIC A reviewer decides. The agent never closes a case and never sees a name or a date of birth.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Catalog")
dbutils.widgets.text("top_n", "20", "Reviews to work through")
CATALOG = dbutils.widgets.get("catalog")
TOP_N = int(dbutils.widgets.get("top_n"))

import os
import sys

sys.path.append(os.path.abspath("../src"))
from kyc_review.agent import RULES_VERSION, KycReviewAgent, as_rows
from kyc_review.sql import Layout

L = Layout(catalog=CATALOG)


def run_sql(query):
    return [r.asDict() for r in spark.sql(query).collect()]


def table_version(table):
    return spark.sql(f"DESCRIBE HISTORY {table} LIMIT 1").first()["version"]


agent = KycReviewAgent(run_sql, table_version, L)
print('Rules version', RULES_VERSION)

# COMMAND ----------

decisions = agent.run(top_n=TOP_N)
audit_cols = [f.name for f in spark.table(f"{L.audit}.review_decisions").schema.fields]
rows = [tuple(r[c] for c in audit_cols) for r in as_rows(decisions)]
spark.createDataFrame(rows, schema=spark.table(f"{L.audit}.review_decisions").schema) \
     .createOrReplaceTempView("new_decisions")
# Same review, data version, rules version and outcome give the same ID, so a rerun adds nothing twice.
spark.sql(f"""
  MERGE INTO {L.audit}.review_decisions t USING new_decisions s ON t.decision_id = s.decision_id
  WHEN NOT MATCHED THEN INSERT *
""")

for d in decisions:
    print(f"{d.subject_id}  {d.proposed_outcome}\n  {d.reason}\n")

# COMMAND ----------

display(spark.sql(f"""
  SELECT decision_id, subject_id, proposed_outcome, data_version, rules_version, status, reason
  FROM {L.audit}.review_decisions
  WHERE status = 'pending_approval'
  ORDER BY created_at DESC
"""))

# COMMAND ----------

# MAGIC %md ## Approve
# MAGIC In a real project this is a button in the case management tool. Here, a reviewer approves the first two proposed clears.

# COMMAND ----------

to_approve = [d.decision_id for d in decisions if d.proposed_outcome == 'propose_clear'][:2]
ids = ", ".join(f"'{i}'" for i in to_approve)
spark.sql(f"""
  UPDATE {L.audit}.review_decisions
  SET status = 'approved', approved_by = current_user(), approved_at = current_timestamp()
  WHERE decision_id IN ({ids}) AND status = 'pending_approval'
""")

display(spark.sql(f"""
  SELECT proposed_outcome, status, COUNT(*) AS decisions FROM {L.audit}.review_decisions
  GROUP BY proposed_outcome, status ORDER BY 1, 2
"""))
