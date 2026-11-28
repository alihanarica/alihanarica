# Databricks notebook source
# MAGIC %md
# MAGIC # 1. Set up the Unity Catalog objects
# MAGIC
# MAGIC Creates five schemas and a volume, loads synthetic KYC data and applies the policies:
# MAGIC column masks on names and dates of birth, the mapping table behind the row filter, and tags.
# MAGIC
# MAGIC The document-reading step is simulated: its output (one JSON record per document) is written to a Unity Catalog volume,
# MAGIC and the `documents` table is built from the volume, so the lineage starts at the files.
# MAGIC
# MAGIC Run on serverless compute. Databricks Free Edition is enough; its default catalog is `workspace`.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Catalog")
CATALOG = dbutils.widgets.get("catalog")

import json
import os
import sys

sys.path.append(os.path.abspath("../src"))
from kyc_review.data import SCHEMAS, generate
from kyc_review.sql import Layout, audit_ddl, documents_from_volume, governance_statements

L = Layout(catalog=CATALOG)

# COMMAND ----------

try:
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {CATALOG}")
except Exception as e:  # not every workspace lets users create catalogs
    print(f"Using existing catalog {CATALOG} ({e.__class__.__name__})")

for schema, comment in L.schemas().items():
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {schema} COMMENT '{comment}'")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {L.raw}.kyc_documents "
          f"COMMENT 'Output of the document-reading step: one JSON record per document. Synthetic.'")

display(spark.sql(f"SHOW SCHEMAS IN {CATALOG} LIKE '{L.prefix}_*'"))

# COMMAND ----------

# MAGIC %md ## Tables from the core systems
# MAGIC Customers, review cases and screening hits, with a comment on every column. Synthetic and the same on every run (seed 11).

# COMMAND ----------

TABLE_COMMENTS = {
    "customers": "Customer master data. Contains names and dates of birth. Synthetic.",
    "kyc_reviews": "Open KYC review cases. Synthetic.",
    "screening_hits": "Possible matches against sanctions and PEP lists. Synthetic lists.",
}

data = generate(seed=11)
for table in ["customers", "kyc_reviews", "screening_hits"]:
    cols = SCHEMAS[table]
    ddl = ", ".join(f"{c} {t} COMMENT '{comment}'" for c, t, comment in cols)
    spark.sql(f"CREATE OR REPLACE TABLE {L.raw}.{table} ({ddl}) COMMENT '{TABLE_COMMENTS[table]}'")
    rows = [tuple(r[c] for c, _, _ in cols) for r in data[table]]
    spark.createDataFrame(rows, schema=", ".join(f"{c} {t}" for c, t, _ in cols)) \
         .write.insertInto(f"{L.raw}.{table}", overwrite=True)
    print(f"{L.raw}.{table}: {len(rows)} rows")

# COMMAND ----------

# MAGIC %md ## Document extractions: from a volume to a table

# COMMAND ----------

lines = "\n".join(json.dumps(d, default=str) for d in data["documents"])
dbutils.fs.put(f"{L.volume_path()}/extractions.jsonl", lines, overwrite=True)

spark.sql(documents_from_volume(L))
for c, _, comment in SCHEMAS["documents"]:
    spark.sql(f"ALTER TABLE {L.raw}.documents ALTER COLUMN {c} COMMENT '{comment}'")

display(spark.sql(f"SELECT doc_type, COUNT(*) AS documents FROM {L.raw}.documents GROUP BY doc_type"))

# COMMAND ----------

# MAGIC %md ## Policies: column masks, row-filter mapping table and tags
# MAGIC The current user is added as a data steward and given every region, so the rest of the demo runs end to end.

# COMMAND ----------

for stmt in governance_statements(L):
    spark.sql(stmt)
spark.sql(audit_ddl(L))
print("Policies applied")

# COMMAND ----------

# MAGIC %md ## See the masks work
# MAGIC As a data steward you see names and dates of birth. Remove yourself from the steward list and the same query returns masked values.

# COMMAND ----------

query = f"SELECT customer_id, full_name, date_of_birth, risk_rating FROM {L.raw}.customers LIMIT 5"
display(spark.sql(query))

spark.sql(f"DELETE FROM {L.gov}.data_stewards WHERE user_email = current_user()")
display(spark.sql(query))

spark.sql(f"INSERT INTO {L.gov}.data_stewards SELECT current_user()")  # put yourself back

# COMMAND ----------

display(spark.sql(f"""
  SELECT schema_name, table_name, column_name, tag_name, tag_value
  FROM {CATALOG}.information_schema.column_tags
  WHERE schema_name LIKE '{L.prefix}_%'
"""))
