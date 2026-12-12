# Connected-party risk demo (synthetic data)

Question it answers: who is really behind these borrowers, and does their combined exposure breach a limit?
Everything here is synthetic. No real bank, client or employer data. The limit (USD 100m) and the control rule (over 50 percent at every step) are simplified inventions.

## Layout
| Path | What it is |
|---|---|
| data/documents | 21 synthetic PDFs: 8 trade licences, 8 shareholder registers, 5 facility letters |
| notebooks/01_build_pipeline.py | Parse PDFs, extract with an LLM, build Silver and Gold tables and the group_exposure view |
| notebooks/02_metric_views.py | Creates three Unity Catalog metric views plus table comments |
| ontology/ontobricks_connected_party.ttl | OWL ontology, import into OntoBricks |
| ontology/ontos_connected_party_concepts.ttl | Business concepts in Ontos taxonomy format |
| sql/metric_views.sql | The same metric views as plain SQL |
| docs/ | Step-by-step guides for Genie and OntoBricks, Ontos, and Unity Catalog domains and Pages |

## Run order
1. Import both notebooks into Databricks (or connect this repo as a Git folder).
2. Run the first cell of 01_build_pipeline.py, set the widgets (catalog, schema, chat model), then upload data/documents/*.pdf to the volume it prints.
3. Run the rest of 01. Check gold_ownership has 13 rows and James Carter shows 120 USD m across 3 borrowers.
4. Run 02_metric_views.py with the same catalog and schema.
5. Create a Genie space (docs/GENIE_AND_ONTOBRICKS_GUIDE.md section 2).
6. Optional: OntoBricks graph, Ontos contracts and product, UC domains and Pages.

## Not tested
Written without access to a Databricks workspace. Expect to adjust model names and some menu steps. Ontos and OntoBricks are Databricks Labs projects, not supported products. The ontologies are small custom models, not ACORD or FIBO.
