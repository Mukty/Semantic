# Unity Catalog semantics for the connected-party demo

Align names with Ontos: domain CreditRisk. Everything is synthetic.

## 1. Domains and subdomains (Discover page)
Domains are built on governed tags. Curators create them (MANAGE DISCOVER, held by account and workspace admins by default).
| Level | Name | Tag created | Description |
|---|---|---|---|
| Domain | CreditRisk | CreditRisk | Credit risk and connected-party analytics |
| Subdomain | ConnectedParties | CreditRisk/ConnectedParties | Ownership, control and connected-party identification |
| Subdomain | GroupExposure | CreditRisk/GroupExposure | Facilities, group exposure and limit monitoring |
Steps
1. Discover > Create domain > pick or create the governed tag CreditRisk > add display name, description, owners > Create.
2. Edit Sections > Publish. It starts as a draft visible only to curators.
3. Open the domain > Create subdomain. Enter ConnectedParties (auto-prefixed with the parent), Create, Publish. Repeat for GroupExposure.
4. Republish the parent so the subdomain cards appear.
Assign assets: open the subdomain > Add to Domain > Catalog tab (tables, metric views) or Workspace tab (dashboards, Genie spaces). One asset at a time.
| Subdomain | Assets |
|---|---|
| ConnectedParties | gold_ownership, gold_control, gold_company, gold_person, mv_ownership_quality |
| GroupExposure | gold_facility, group_exposure, mv_group_exposure, mv_borrower_facilities, your Genie space |
Shortcut: tagging a schema with the domain tag passes it to the assets inside it, but you can't remove an inherited tag from one asset. Use per-asset assignment if you want the split above.
Not sure views are accepted by the asset picker; if group_exposure is refused, assign mv_group_exposure only.

## 2. Pages (business glossary, Beta)
Each Page belongs to exactly one domain or subdomain. Create: Discover > Pages filter > Create page. Fill Domain, Owner, Definition, Business use, Examples, Related assets, Sources. Genie Code can draft a Page from source material.
| Page | Domain | Definition | Related assets |
|---|---|---|---|
| Ultimate Controller | ConnectedParties | A person who controls a company by holding more than 50 percent at every step of an ownership chain. Demo rule, not policy. | gold_control, mv_group_exposure |
| Connected Party | ConnectedParties | A borrower that shares an ultimate controller with another borrower, so their risks should be assessed together. | gold_control |
| Ownership Stake | ConnectedParties | The share of a company held by a person or another company, read from a shareholder register. Percentages for a company total 100. | gold_ownership, mv_ownership_quality |
| Control Rule | ConnectedParties | Control passes through a chain only if every step is above 50 percent. The demo follows up to four steps. | gold_control |
| Group Exposure | GroupExposure | Total approved facilities across all borrowers under one ultimate controller, in USD millions. | group_exposure, mv_group_exposure |
| Group Exposure Limit | GroupExposure | The maximum group exposure before escalation. The demo uses USD 100m. A breach triggers human review, not an automatic decision. | mv_group_exposure |
| Credit Facility | GroupExposure | An approved credit line granted to a borrower, read from a facility letter. | gold_facility, mv_borrower_facilities |
Example for Business use on Group Exposure: "Credit risk reviews groups over the limit. The agent recommends review; an officer decides."
Sources to attach: the register and facility PDFs in the volume, and the notebook.

## 3. Optional UC metadata
- Mark the Gold tables Certified with the system certification tag (UI: table > Certification).
- Table and column comments are in metric_views.sql.

## 4. Caveats
- Domains are account-level. Free Edition may not expose account settings, and the Discover page may need enabling by an account admin. Check first.
- Pages are Beta. Metric views are a Public Preview feature in some docs.
- If control_path has two routes from one owner to a borrower, exposure would double count. Not the case for this data.
