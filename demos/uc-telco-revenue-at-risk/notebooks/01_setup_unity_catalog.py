# Databricks notebook source
# MAGIC %md
# MAGIC # 1. Set up the Unity Catalog objects
# MAGIC
# MAGIC Creates five schemas, loads synthetic source data and applies the data policies:
# MAGIC a column mask on customer contact data, the mapping table behind the row filter, and tags.
# MAGIC
# MAGIC Run on serverless compute. Databricks Free Edition is enough. The default catalog there is `workspace`.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Catalog")
CATALOG = dbutils.widgets.get("catalog")

import os
import sys

sys.path.append(os.path.abspath("../src"))
from telco_rar.data import SCHEMAS, generate
from telco_rar.sql import Layout, audit_ddl, governance_statements

L = Layout(catalog=CATALOG)

# COMMAND ----------

# MAGIC %md ## Catalog and schemas
# MAGIC One schema per layer, so permissions can follow the layers: raw data, gold tables, agent tools, policy objects and the decision log.

# COMMAND ----------

try:
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {CATALOG}")
except Exception as e:  # not every workspace lets users create catalogs
    print(f"Using existing catalog {CATALOG} ({e.__class__.__name__})")

for schema, comment in L.schemas().items():
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {schema} COMMENT '{comment}'")

display(spark.sql(f"SHOW SCHEMAS IN {CATALOG} LIKE '{L.prefix}_*'"))

# COMMAND ----------

# MAGIC %md ## Raw tables, with a comment on every column
# MAGIC The data is synthetic and the same on every run (seed 7).

# COMMAND ----------

TABLE_COMMENTS = {
    "sites": "Network sites (points of presence). Synthetic.",
    "customers": "Enterprise customers. Contains personal contact data. Synthetic.",
    "customer_sites": "Which customer services run through which site. Synthetic.",
    "sla_contracts": "SLA tier, penalty rate and penalty cap per customer. Synthetic.",
    "network_incidents": "Network incidents from operations. Synthetic.",
}

data = generate(seed=7)
for table, cols in SCHEMAS.items():
    ddl = ", ".join(f"{c} {t} COMMENT '{comment}'" for c, t, comment in cols)
    spark.sql(f"CREATE OR REPLACE TABLE {L.raw}.{table} ({ddl}) COMMENT '{TABLE_COMMENTS[table]}'")
    rows = [tuple(r[c] for c, _, _ in cols) for r in data[table]]
    df = spark.createDataFrame(rows, schema=", ".join(f"{c} {t}" for c, t, _ in cols))
    df.write.insertInto(f"{L.raw}.{table}", overwrite=True)
    print(f"{L.raw}.{table}: {len(rows)} rows")

# COMMAND ----------

# MAGIC %md ## Policies: column mask, row-filter mapping table and tags
# MAGIC The current user is added as a data steward and given access to every region, so the rest of the demo works end to end.

# COMMAND ----------

for stmt in governance_statements(L):
    spark.sql(stmt)
spark.sql(audit_ddl(L))
print("Policies applied")

# COMMAND ----------

# MAGIC %md ## See the column mask work
# MAGIC As a data steward you see contact phones. Remove yourself from the steward list and the same query returns masked values.

# COMMAND ----------

display(spark.sql(f"SELECT customer_id, company_name, contact_phone FROM {L.raw}.customers LIMIT 5"))

spark.sql(f"DELETE FROM {L.gov}.data_stewards WHERE user_email = current_user()")
display(spark.sql(f"SELECT customer_id, company_name, contact_phone FROM {L.raw}.customers LIMIT 5"))

# Put yourself back.
spark.sql(f"INSERT INTO {L.gov}.data_stewards SELECT current_user()")

# COMMAND ----------

# MAGIC %md ## Find personal data by tag
# MAGIC Tags make policy-relevant columns searchable across the catalog.

# COMMAND ----------

display(spark.sql(f"""
  SELECT schema_name, table_name, column_name, tag_name, tag_value
  FROM {CATALOG}.information_schema.column_tags
  WHERE schema_name LIKE '{L.prefix}_%'
"""))
