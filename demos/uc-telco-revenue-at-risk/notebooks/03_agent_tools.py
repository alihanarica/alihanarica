# Databricks notebook source
# MAGIC %md
# MAGIC # 3. Register the agent's tools as Unity Catalog functions
# MAGIC
# MAGIC The agent does not get table access. It gets two read-only SQL functions, each with a comment that tells a model what the function does.
# MAGIC Because they are Unity Catalog objects, they have an owner, grants, lineage and an audit trail like any table.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Catalog")
dbutils.widgets.text("agent_principal", "account users", "Who may call the tools")
CATALOG = dbutils.widgets.get("catalog")
PRINCIPAL = dbutils.widgets.get("agent_principal")

import os
import sys

sys.path.append(os.path.abspath("../src"))
from telco_rar.sql import Layout, tool_ddl_databricks, tools

L = Layout(catalog=CATALOG)

# COMMAND ----------

for t in tools(L):
    spark.sql(tool_ddl_databricks(L, t))
    print(f"Registered {L.agent}.{t['name']}")

# COMMAND ----------

# MAGIC %md ## Grants
# MAGIC Give the agent's principal (a service principal in a real project) the right to call the tools and nothing else.

# COMMAND ----------

grants = [f"GRANT USE CATALOG ON CATALOG {CATALOG} TO `{PRINCIPAL}`",
          f"GRANT USE SCHEMA ON SCHEMA {L.agent} TO `{PRINCIPAL}`"]
grants += [f"GRANT EXECUTE ON FUNCTION {L.agent}.{t['name']} TO `{PRINCIPAL}`" for t in tools(L)]
for g in grants:
    try:
        spark.sql(g)
        print("OK  ", g)
    except Exception as e:  # e.g. the principal does not exist in this workspace
        print("SKIP", g, "|", e.__class__.__name__)

# COMMAND ----------

display(spark.sql(f"DESCRIBE FUNCTION EXTENDED {L.agent}.top_incidents_at_risk"))

# COMMAND ----------

display(spark.sql(f"SELECT * FROM {L.agent}.top_incidents_at_risk(5)"))

# COMMAND ----------

first = spark.sql(f"SELECT incident_id FROM {L.agent}.top_incidents_at_risk(1)").first()["incident_id"]
display(spark.sql(f"SELECT * FROM {L.agent}.customers_at_risk('{first}')"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Next step: give the same tools to a language model
# MAGIC The deterministic agent in notebook 4 needs no model. To let an LLM agent choose the tools, the same functions can be loaded as tools with the Unity Catalog function toolkit, for example:
# MAGIC
# MAGIC ```python
# MAGIC from databricks_langchain import UCFunctionToolkit
# MAGIC toolkit = UCFunctionToolkit(function_names=[
# MAGIC     f"{CATALOG}.telco_agent.top_incidents_at_risk",
# MAGIC     f"{CATALOG}.telco_agent.customers_at_risk",
# MAGIC ])
# MAGIC tools = toolkit.tools
# MAGIC ```
# MAGIC The permissions do not change: the model can call only what the agent's principal may execute.
