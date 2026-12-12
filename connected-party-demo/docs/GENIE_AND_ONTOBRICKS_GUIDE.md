# Connected-party risk: build steps

## 1. Data
The notebook has three widgets at the top: catalog, schema, model. Set them, then every table, volume path and query follows. Default schema: connected_party_demo.

1. Unzip. In Databricks: Workspace > Import > notebooks/01_build_pipeline.py.
2. Run the first cell, then upload all PDFs to Catalog > <catalog> > <schema> > docs.
3. Set MODEL to a chat model on the Serving page. Run the rest.
4. Check gold_ownership against the register PDFs.
Expected: James Carter controls Oakfield (40), Riverside (35), Maple (45) = USD 120m, above the USD 100m demo limit.

## 2. Genie agent
Genie > New. Add group_exposure, gold_control, gold_ownership, gold_facility. Instructions:
"Use group_exposure for exposure and limit breaches. Show evidence_paths. Control means more than 50% at each step.
The limit is a fictional demo rule. Never approve or reject; recommend human review."
Ask:
- Which person has a group exposure breach?
- Show how James Carter controls Maple Foods LLC.
- Which register files support that chain? (join gold_ownership.source_file)

## 3. OntoBricks graph (optional; do after Genie works)
Install per github.com/databrickslabs/ontobricks (Apps, SQL warehouse, Lakebase, a UC Volume). Create domain ConnectedParty.
Ontology > Import > OWL > ontology/ontobricks_connected_party.ttl.
Mapping > Studio > click each node > SQL tab. Use <catalog>.<schema> before every table.
Entities (ID Column = id, Label Column = name):
- Company: SELECT name AS id, name FROM gold_company
- Person: SELECT name AS id, name FROM gold_person
- Facility: SELECT facility_id AS id, amountUSDm FROM gold_facility
Relationships (Source Column = source_id, Target Column = target_id):
- personOwnsSharesIn: SELECT owner AS source_id, company AS target_id FROM gold_ownership WHERE owner_type='Person'
- companyOwnsSharesIn: SELECT owner AS source_id, company AS target_id FROM gold_ownership WHERE owner_type='Company'
- controls: SELECT owner AS source_id, company AS target_id FROM gold_control WHERE owner IN (SELECT name FROM gold_person)
- hasFacility: SELECT company AS source_id, facility_id AS target_id FROM gold_facility
Party is only a parent class: leave it unmapped. Ownership is split by owner type so each relationship has one source class.
Knowledge Graph > Build > Synchronize > Explorer.

## 4. Ontos (optional)
One data contract on gold_ownership (pct between 0 and 100) and one data product "Connected Party".

## Say in the interview
Synthetic data; the limit and control rule are simplified, not FAB or Central Bank rules.
Control is computed in SQL; the graph is for exploration.
