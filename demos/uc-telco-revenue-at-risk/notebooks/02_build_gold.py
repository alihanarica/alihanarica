# Databricks notebook source
# MAGIC %md
# MAGIC # 2. Build the revenue-at-risk tables
# MAGIC
# MAGIC Two gold tables, built only from the raw layer, so Unity Catalog records the lineage:
# MAGIC
# MAGIC * `customer_exposure`: one row per open incident and affected customer
# MAGIC * `incident_exposure`: one row per open incident, ranked by revenue at risk
# MAGIC
# MAGIC Revenue at risk = SLA penalty exposure + churn exposure. The assumptions are in the SQL and in the README.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Catalog")
CATALOG = dbutils.widgets.get("catalog")

import os
import sys

sys.path.append(os.path.abspath("../src"))
from telco_rar.sql import Layout, gold_statements, row_filter_statements

L = Layout(catalog=CATALOG)

# COMMAND ----------

for stmt in gold_statements(L):
    spark.sql(stmt)

# CREATE OR REPLACE drops table policies, so the row filter is applied after each build.
for stmt in row_filter_statements(L):
    spark.sql(stmt)

display(spark.sql(f"""
  SELECT priority_rank, incident_id, city, region, severity, customers_affected, platinum_customers,
         penalty_exposure_eur, churn_exposure_eur, revenue_at_risk_eur
  FROM {L.gold}.incident_exposure ORDER BY priority_rank LIMIT 10
"""))

# COMMAND ----------

# MAGIC %md ## See the row filter work
# MAGIC Operations staff see only their own regions. Remove your access to one region and its incidents disappear from every query, including the agent's tools.

# COMMAND ----------

region = "North"
display(spark.sql(f"SELECT region, COUNT(*) AS incidents FROM {L.gold}.incident_exposure GROUP BY region ORDER BY region"))

spark.sql(f"DELETE FROM {L.gov}.region_access WHERE user_email = current_user() AND region = '{region}'")
display(spark.sql(f"SELECT region, COUNT(*) AS incidents FROM {L.gold}.incident_exposure GROUP BY region ORDER BY region"))

# Give the access back.
spark.sql(f"INSERT INTO {L.gov}.region_access SELECT current_user(), '{region}'")

# COMMAND ----------

# MAGIC %md ## Lineage and history
# MAGIC Open `incident_exposure` in Catalog Explorer and choose **Lineage** to see the path back to the raw tables.
# MAGIC Every rebuild is a new Delta version; the agent stamps each decision with the version it read.

# COMMAND ----------

display(spark.sql(f"DESCRIBE HISTORY {L.gold}.incident_exposure LIMIT 5"))
