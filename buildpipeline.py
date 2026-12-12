# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///


# COMMAND ----------

spark.sql("SELECT current_catalog()").show()

# COMMAND ----------

dbutils.widgets.text("catalog", "accenture", "Catalog")
dbutils.widgets.text("schema", "connected_party_demo", "Schema")
dbutils.widgets.text("model", "databricks-meta-llama-3-3-70b-instruct", "Chat model (see Serving page)")
CATALOG, SCHEMA, MODEL = (dbutils.widgets.get(k) for k in ("catalog", "schema", "model"))
VOLUME_PATH = f"/Volumes/{CATALOG}/{SCHEMA}/docs/"

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CATALOG}.{SCHEMA}.docs")
spark.sql(f"USE {CATALOG}.{SCHEMA}")
print("Upload the 21 PDFs to", VOLUME_PATH, "then run the next cells.")

# COMMAND ----------

spark.sql(f"""CREATE OR REPLACE TABLE bronze_docs AS SELECT path, ai_parse_document(content) AS parsed
FROM READ_FILES('{VOLUME_PATH}', format => 'binaryFile')""")

# COMMAND ----------

import json, re
from pyspark.sql import Row
prompt = ('Return only JSON: {"company": str, "amount_usd_m": number or null, '
          '"shareholders": [{"name": str, "type": "Person" or "Company", "pct": number}]}. '
          'company is the company or borrower the document is about. Document: ')
rows = spark.sql(f"SELECT path, ai_query('{MODEL}', concat('{prompt}', to_json(parsed))) AS j FROM bronze_docs").collect()
docs, owns = [], []
for r in rows:
    d = json.loads(re.search(r"\{.*\}", r.j, re.S).group(0))
    f = r.path.split("/")[-1]
    amt = d.get("amount_usd_m")
    docs.append(Row(file=f, doc_type=f.split("_")[0], company=d["company"], amount=float(amt) if amt else 0.0))
    if f.startswith("register"):
        owns += [Row(owner=s["name"], owner_type=s["type"], company=d["company"], pct=float(s["pct"]), source_file=f) for s in d["shareholders"]]
spark.createDataFrame(docs).write.mode("overwrite").saveAsTable("silver_docs")
spark.createDataFrame(owns).write.mode("overwrite").saveAsTable("gold_ownership")

# COMMAND ----------

for q in [
"CREATE OR REPLACE TABLE gold_company AS SELECT DISTINCT company AS name FROM silver_docs",
"CREATE OR REPLACE TABLE gold_person AS SELECT DISTINCT owner AS name FROM gold_ownership WHERE owner_type='Person'",
"CREATE OR REPLACE TABLE gold_facility AS SELECT concat('FAC-',company) AS facility_id, company, amount AS amountUSDm FROM silver_docs WHERE doc_type='facility'",
# control = more than 50% at every step (demo rule, up to 4 steps)
"""CREATE OR REPLACE TABLE gold_control AS
WITH e AS (SELECT owner, company FROM gold_ownership WHERE pct > 50),
h2 AS (SELECT a.owner, b.company, concat(a.owner,' > ',a.company,' > ',b.company) path FROM e a JOIN e b ON a.company=b.owner),
h3 AS (SELECT h.owner, e.company, concat(h.path,' > ',e.company) path FROM h2 h JOIN e ON h.company=e.owner),
h4 AS (SELECT h.owner, e.company, concat(h.path,' > ',e.company) path FROM h3 h JOIN e ON h.company=e.owner)
SELECT owner, company, concat(owner,' > ',company) path FROM e UNION SELECT * FROM h2 UNION SELECT * FROM h3 UNION SELECT * FROM h4""",
"""CREATE OR REPLACE VIEW group_exposure AS
SELECT c.owner AS ultimate_controller, count(*) AS borrowers, sum(f.amountUSDm) AS exposure_usd_m,
 100 AS demo_limit_usd_m, sum(f.amountUSDm) > 100 AS breach, collect_list(c.path) AS evidence_paths
FROM gold_control c JOIN gold_facility f ON c.company=f.company
WHERE c.owner IN (SELECT name FROM gold_person) GROUP BY c.owner"""]:
    spark.sql(q)
display(spark.table("group_exposure"))
