# Databricks notebook source
# MAGIC %md
# MAGIC # 2. Run the KYC checks
# MAGIC
# MAGIC One gold table, `review_checks`, with one row per open review and the result of each check:
# MAGIC identity document present and valid, name match after transliteration (Müller = MUELLER), date of birth match,
# MAGIC scan quality and screening. It holds no names or dates of birth, only the check results.
# MAGIC
# MAGIC The thresholds are in `RULES` in `src/kyc_review/sql.py`. A compliance team would own and sign them off.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Catalog")
CATALOG = dbutils.widgets.get("catalog")

import os
import sys

sys.path.append(os.path.abspath("../src"))
from kyc_review.sql import RULES, Layout, gold_statements, row_filter_statements

L = Layout(catalog=CATALOG)
print(RULES)

# COMMAND ----------

for stmt in gold_statements(L):
    spark.sql(stmt)
for stmt in row_filter_statements(L):  # CREATE OR REPLACE drops table policies
    spark.sql(stmt)

display(spark.sql(f"""
  SELECT outcome, COUNT(*) AS reviews, ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS percent
  FROM {L.gold}.review_checks GROUP BY outcome ORDER BY outcome
"""))

# COMMAND ----------

display(spark.sql(f"""
  SELECT findings, COUNT(*) AS reviews FROM {L.gold}.review_checks
  WHERE outcome <> 'propose_clear' GROUP BY findings ORDER BY reviews DESC
"""))

# COMMAND ----------

# MAGIC %md ## See the row filter work
# MAGIC Reviewers see only their own branch regions. Remove one region and its cases disappear from every query and every tool call.

# COMMAND ----------

region = "Bavaria"
count = f"SELECT branch_region, COUNT(*) AS reviews FROM {L.gold}.review_checks GROUP BY branch_region ORDER BY 1"
display(spark.sql(count))

spark.sql(f"DELETE FROM {L.gov}.region_access WHERE user_email = current_user() AND region = '{region}'")
display(spark.sql(count))

spark.sql(f"INSERT INTO {L.gov}.region_access SELECT current_user(), '{region}'")  # give it back

# COMMAND ----------

# MAGIC %md ## Lineage
# MAGIC Open `review_checks` in Catalog Explorer and choose **Lineage**: the path runs back through `documents` to the files in the `kyc_documents` volume.

# COMMAND ----------

display(spark.sql(f"DESCRIBE HISTORY {L.gold}.review_checks LIMIT 5"))
