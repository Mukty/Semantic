# Ontos setup for the connected-party demo (based on the Ontos User Guide)

Names used: schema accenture.connected_party_demo. Tables: gold_ownership, gold_control, gold_facility, group_exposure (view).
Never use real bank data. Everything here is synthetic.

## 0. Safety settings first
- Settings > Delivery: leave Direct Mode OFF (or Dry Run ON). Direct mode applies GRANTs to Unity Catalog when products are published.
- Do NOT click Deploy Contract. That deploys the contract into a catalog and schema.
- Optional: turn APP_DEMO_MODE off so only your data shows.

## 1. Roles and structure (Getting Started checklist)
1. Settings > RBAC: confirm your group has Admin (APP_ADMIN_DEFAULT_GROUPS).
2. Domains > Create Domain: Name CreditRisk, description "Credit risk and connected-party analytics", parent optional.
3. Teams > Create Team: name credit-risk-data, title Credit Risk Data Team, domain CreditRisk, add yourself (User, your email).
4. Projects > Create Project: name connected-party-risk, type Team, owner team credit-risk-data.

## 2. Load the business concepts (Semantic Models)
1. The guide says custom RDF/RDFS go in /src/backend/src/data/taxonomies/, then restart the app.
2. Open the sample business-concepts.ttl in your instance and copy its prefix and parent class into ontology/ontos_connected_party_concepts.ttl if they differ.
3. Add ontology/ontos_connected_party_concepts.ttl to that folder and redeploy/restart. (Installed from Marketplace and cannot edit files? Use the Semantic Models page's import option if there is one; if not, use the built-in Customer concept and rely on glossary terms.)
4. Semantic Models: check Party, Company, Person, Credit Facility, Ownership Stake, Ultimate Controller, Group Exposure, plus their properties.

## 3. Register the datasets
Datasets > Create Dataset (or Asset Explorer > Dataset if the Datasets page is gone). For each, set Owner Team credit-risk-data, then Add Instance:
| Dataset | Physical path | Asset type | Role | Environment |
|---|---|---|---|---|
| Ownership Register | accenture.connected_party_demo.gold_ownership | uc_table | Main Table | Development |
| Credit Facilities | accenture.connected_party_demo.gold_facility | uc_table | Main Table | Development |
| Group Exposure | accenture.connected_party_demo.group_exposure | uc_view | Main Table | Development |
Set each dataset's status to Active.

## 4. Contract 1: ownership-register-contract (Ownership Register dataset)
1. Open the dataset > Create Contract from Dataset. Schema is inferred from Unity Catalog.
2. Basic info: version 1.0.0, owner team credit-risk-data, domain CreditRisk, status Draft.
3. Description: Purpose "Shareholder facts extracted from registers". Usage "Input to control and exposure analysis". Limitations "Synthetic demo data; extracted by an LLM".
4. Schema object gold_ownership: link to concept Ownership Stake (Linked Business Concepts field).
5. Properties and links:
| Column | Required | Link to property | Rule |
|---|---|---|---|
| owner | yes | Owner Name | not null |
| owner_type | yes | Owner Type | value is Person or Company |
| company | yes | Company Name | not null |
| pct | yes | Ownership Percentage | between 0 and 100 |
| source_file | yes | Source Document | not null |
6. SLOs: Freshness "refreshed after every document load"; Completeness "100% of required fields".
7. Link the contract at contract level to Ownership Stake too.
8. Lifecycle: Quick Submit (Draft > Proposed), then Under Review > Approve. If you hit an own-request approval error, see section 9.

## 5. Contract 2: group-exposure-contract (Group Exposure dataset)
Same steps. Schema group_exposure, concept Group Exposure.
| Column | Link | Rule |
|---|---|---|
| ultimate_controller | Owner Name | not null |
| borrowers | | greater than 0 |
| exposure_usd_m | Exposure Amount | greater than or equal to 0 |
| evidence_paths | Control Path | not null |
Approve it.

## 6. Data product
1. Products > Create Product. Name connected-party-risk-view, title Connected Party Risk View, version 1.0.0, type Aggregate, owner team credit-risk-data, domain CreditRisk, status Draft.
2. Description: "Group exposure by ultimate controller, with ownership evidence."
3. Link Contract: both contracts.
4. Input ports: Credit Facilities (Table: accenture.connected_party_demo.gold_facility), Ownership Register (Table: accenture.connected_party_demo.gold_ownership).
5. Output ports (each needs a contract, set dataContractId):
   - group_exposure: type View, location accenture.connected_party_demo.group_exposure, format Delta, contract group-exposure-contract.
   - ownership_register: type Table, location accenture.connected_party_demo.gold_ownership, contract ownership-register-contract.
6. Tags: finance, aggregate, synthetic. Link the product to concept Group Exposure.
7. Optional: Move to Sandbox, then Submit for Review. Steward approves.
8. Open the product (status Approved) > Publish to Marketplace. The system checks Approved status and a contract on every output port. Status becomes Active.
9. Stop at Active. Certified needs 30+ days of SLO history, so do not claim it.

## 7. Two compliance policies (Compliance > Create Policy, then Run Policy with a small limit)
Policy A, category Governance, severity High: active products need an owner
MATCH (prod:data_product)
WHERE prod.status IN ['active', 'certified']
ASSERT prod.owner != 'unknown' AND LENGTH(prod.owner) > 0
ON_FAIL FAIL 'Active data products must have a valid owner assigned'

Policy B, category Governance, severity Medium: contracts must carry business meaning
MATCH (c:data_contract)
WHERE c.status IN ['approved', 'active']
ASSERT HAS_CONCEPT('Ownership Stake') OR HAS_CONCEPT('Group Exposure')
ON_FAIL FAIL 'Contracts must be linked to a business concept'
Run both. Screenshot the results. If B errors, simplify it or drop it.

## 8. Agent tie-in: Ontos MCP
1. Settings > MCP Tokens > Create Token. Name connected-party-agent. Scopes: data-products:read, contracts:read, semantic:read, search:read. Expiry 30 days. Copy it immediately.
2. Endpoint: POST <app url>/mcp, header X-API-Key. Test: {"jsonrpc":"2.0","method":"tools/list","id":1}
3. Useful tools: search_data_products, get_data_contract, search_glossary_terms, find_entities_by_concept.
4. Demo questions: "Which data product holds group exposure?" "Who owns it?" "What does Ultimate Controller mean?" "Which contracts link to Ownership Stake?"
5. Databricks Apps usually require Databricks sign-in on the app URL, so an outside curl may be refused. If so, test from a Databricks notebook or show the Ontos in-app assistant, if your version has one.
Story: the Genie agent answers WHAT the numbers are; the Ontos MCP answers WHERE they come from, WHAT they mean, WHO owns them.

## 9. Single-user trap
Default approval workflows route approvals to someone other than the requester. If you are the only user, you may be blocked. Options:
- Ask a colleague or second account to hold Data Steward and approve.
- Or Compliance > Workflows (also Settings > Workflows): deactivate "Data Product Review Request", "Data Contract Review Request", "Data Product Publish Approval" and "Status Change Request" for the demo, then reactivate. Say so in the interview.

## 10. Demo order (90 seconds)
Semantic Models (concepts) > Contract rules and links > Product page (owner, ports, status) > Compliance run > MCP question.
