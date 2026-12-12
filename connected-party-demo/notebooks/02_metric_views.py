# Databricks notebook source
# Creates the metric views for the connected-party demo. Run fab_notebook.py first (it creates the Gold tables).
dbutils.widgets.text("catalog", "accenture", "Catalog")
dbutils.widgets.text("schema", "connected_party_demo", "Schema")
dbutils.widgets.text("limit_usd_m", "100", "Demo group limit (USD millions)")
CATALOG, SCHEMA = dbutils.widgets.get("catalog"), dbutils.widgets.get("schema")
LIMIT = float(dbutils.widgets.get("limit_usd_m"))
FQ = f"`{CATALOG}`.`{SCHEMA}`"          # fully qualified schema, used in DDL and in the YAML source queries
spark.sql(f"USE CATALOG `{CATALOG}`")
spark.sql(f"USE SCHEMA `{SCHEMA}`")

# COMMAND ----------
# Check the Gold tables exist before creating anything.
needed = ["gold_ownership", "gold_control", "gold_facility", "gold_person"]
missing = [t for t in needed if not spark.catalog.tableExists(f"{CATALOG}.{SCHEMA}.{t}")]
assert not missing, f"Run the pipeline notebook first. Missing: {missing}"

# COMMAND ----------
spark.sql(f"""
CREATE OR REPLACE VIEW {FQ}.mv_group_exposure
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Approved facilities grouped by ultimate controller. Demo limit is USD {LIMIT:g}m. Synthetic data."
source: >
  SELECT c.owner AS ultimate_controller, c.company AS borrower, c.path AS control_path,
         f.amountUSDm AS facility_usd_m
  FROM {FQ}.gold_control c
  JOIN {FQ}.gold_facility f ON c.company = f.company
  WHERE c.owner IN (SELECT name FROM {FQ}.gold_person)
dimensions:
  - name: ultimate_controller
    expr: ultimate_controller
    comment: "Person who controls the borrower through more than 50 percent ownership at every step"
  - name: borrower
    expr: borrower
    comment: "Company holding the credit facility"
  - name: control_path
    expr: control_path
    comment: "Chain of owners from the controller to the borrower, used as evidence"
measures:
  - name: total_exposure_usd_m
    expr: SUM(facility_usd_m)
    comment: "Total approved facilities in USD millions"
  - name: borrower_count
    expr: COUNT(DISTINCT borrower)
    comment: "Number of distinct borrowers under the controller"
  - name: limit_utilisation
    expr: SUM(facility_usd_m) / {LIMIT}
    comment: "Group exposure divided by the demo limit of USD {LIMIT:g}m. Above 1.0 is a breach."
$$
""")

# COMMAND ----------
spark.sql(f"""
CREATE OR REPLACE VIEW {FQ}.mv_ownership_quality
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Quality of extracted shareholder registers. Synthetic data."
source: {CATALOG}.{SCHEMA}.gold_ownership
dimensions:
  - name: company
    expr: company
    comment: "Company whose register was read"
  - name: owner_type
    expr: owner_type
    comment: "Person or Company"
  - name: source_file
    expr: source_file
    comment: "Register PDF the row came from"
measures:
  - name: stake_count
    expr: COUNT(1)
    comment: "Number of shareholder rows"
  - name: total_ownership_pct
    expr: SUM(pct)
    comment: "Should equal 100 for each company"
  - name: invalid_pct_rows
    expr: COUNT(1) FILTER (WHERE pct < 0 OR pct > 100)
    comment: "Rows breaking the 0 to 100 rule"
$$
""")

# COMMAND ----------
spark.sql(f"""
CREATE OR REPLACE VIEW {FQ}.mv_borrower_facilities
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Approved credit facilities by borrower, in USD millions. Synthetic data."
source: {CATALOG}.{SCHEMA}.gold_facility
dimensions:
  - name: borrower
    expr: company
    comment: "Company holding the facility"
measures:
  - name: facility_count
    expr: COUNT(1)
    comment: "Number of facilities"
  - name: total_facility_usd_m
    expr: SUM(amountUSDm)
    comment: "Approved amount in USD millions"
$$
""")

# COMMAND ----------
# Table and column comments (shown in Catalog Explorer, Genie and Ontos)
for stmt in [
 f"COMMENT ON TABLE {FQ}.gold_ownership IS 'Shareholder stakes extracted from register PDFs. One row per shareholder per company. Synthetic.'",
 f"COMMENT ON TABLE {FQ}.gold_control IS 'Control chains: owner controls company when holding over 50 percent at every step, up to 4 steps. Demo rule.'",
 f"COMMENT ON TABLE {FQ}.gold_facility IS 'Approved credit facilities by borrower in USD millions, from facility letters. Synthetic.'",
 f"ALTER TABLE {FQ}.gold_ownership ALTER COLUMN pct COMMENT 'Percentage held, 0 to 100'",
 f"ALTER TABLE {FQ}.gold_ownership ALTER COLUMN owner_type COMMENT 'Person or Company'",
 f"ALTER TABLE {FQ}.gold_ownership ALTER COLUMN source_file COMMENT 'Register PDF used as evidence'",
 f"ALTER TABLE {FQ}.gold_facility ALTER COLUMN amountUSDm COMMENT 'Approved facility amount in USD millions'",
]:
    spark.sql(stmt)
try:  # group_exposure is a plain view; skip quietly if it was not created
    spark.sql(f"COMMENT ON VIEW {FQ}.group_exposure IS 'Group exposure by ultimate controller against the demo limit, with evidence paths.'")
except Exception as e:
    print("Skipped group_exposure comment:", str(e)[:120])

# COMMAND ----------
# Check the results
display(spark.sql(f"""
SELECT ultimate_controller, MEASURE(total_exposure_usd_m) AS exposure_usd_m,
       MEASURE(borrower_count) AS borrowers, MEASURE(limit_utilisation) AS limit_utilisation
FROM {FQ}.mv_group_exposure GROUP BY ALL ORDER BY exposure_usd_m DESC"""))
display(spark.sql(f"""
SELECT company, MEASURE(total_ownership_pct) AS total_pct, MEASURE(invalid_pct_rows) AS invalid_rows
FROM {FQ}.mv_ownership_quality GROUP BY ALL ORDER BY company"""))
# Expected with the default data: James Carter, 3 borrowers, 120 USD m, utilisation 1.2. Every company totals 100.
