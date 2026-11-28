# Databricks notebook source
# MAGIC %md
# MAGIC # 4. Run the agent and approve its proposals
# MAGIC
# MAGIC The agent calls the two Unity Catalog tools, proposes an action for each of the top incidents and writes a decision record.
# MAGIC Every record starts as `pending_approval`, carries the Delta version of the data it read, and names the tool it used.
# MAGIC A person approves or rejects it. The agent never dispatches anyone itself.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Catalog")
dbutils.widgets.text("top_n", "10", "Incidents to review")
CATALOG = dbutils.widgets.get("catalog")
TOP_N = int(dbutils.widgets.get("top_n"))

import os
import sys

sys.path.append(os.path.abspath("../src"))
from telco_rar.agent import RevenueAtRiskAgent, as_rows
from telco_rar.sql import Layout

L = Layout(catalog=CATALOG)


def run_sql(query):
    return [r.asDict() for r in spark.sql(query).collect()]


def table_version(table):
    return spark.sql(f"DESCRIBE HISTORY {table} LIMIT 1").first()["version"]


agent = RevenueAtRiskAgent(run_sql, table_version, L)

# COMMAND ----------

decisions = agent.run(top_n=TOP_N)
audit_cols = [f.name for f in spark.table(f"{L.audit}.agent_decisions").schema.fields]
rows = [tuple(r[c] for c in audit_cols) for r in as_rows(decisions)]
spark.createDataFrame(rows, schema=spark.table(f"{L.audit}.agent_decisions").schema) \
     .createOrReplaceTempView("new_decisions")
# Same incident, same data version and same proposal give the same ID, so a rerun adds nothing twice.
spark.sql(f"""
  MERGE INTO {L.audit}.agent_decisions t USING new_decisions s ON t.decision_id = s.decision_id
  WHEN NOT MATCHED THEN INSERT *
""")

for d in decisions:
    print(f"{d.subject_id}  {d.proposed_action}\n  {d.reason}\n")

# COMMAND ----------

display(spark.sql(f"""
  SELECT decision_id, subject_id, proposed_action, data_version, status, reason
  FROM {L.audit}.agent_decisions
  WHERE status = 'pending_approval'
  ORDER BY created_at DESC
"""))

# COMMAND ----------

# MAGIC %md ## Approve
# MAGIC In a real project this is a button in the operations tool. Here, approve the first two proposals by ID.

# COMMAND ----------

to_approve = [d.decision_id for d in decisions[:2]]
ids = ", ".join(f"'{i}'" for i in to_approve)
spark.sql(f"""
  UPDATE {L.audit}.agent_decisions
  SET status = 'approved', approved_by = current_user(), approved_at = current_timestamp()
  WHERE decision_id IN ({ids}) AND status = 'pending_approval'
""")

display(spark.sql(f"""
  SELECT status, COUNT(*) AS decisions FROM {L.audit}.agent_decisions GROUP BY status
"""))
