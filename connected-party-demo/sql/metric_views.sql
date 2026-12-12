-- Run in a notebook or SQL editor. Change the catalog/schema if yours differ.
-- Needs SELECT on the source tables and CREATE TABLE + USE SCHEMA on the schema.
USE CATALOG accenture;
USE SCHEMA connected_party_demo;

-- 1. Group exposure by ultimate controller (the headline metric)
CREATE OR REPLACE VIEW mv_group_exposure
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Approved facilities grouped by ultimate controller. Demo limit is USD 100m. Synthetic data."
source: >
  SELECT c.owner AS ultimate_controller, c.company AS borrower, c.path AS control_path,
         f.amountUSDm AS facility_usd_m
  FROM accenture.connected_party_demo.gold_control c
  JOIN accenture.connected_party_demo.gold_facility f ON c.company = f.company
  WHERE c.owner IN (SELECT name FROM accenture.connected_party_demo.gold_person)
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
    expr: SUM(facility_usd_m) / 100.0
    comment: "Group exposure divided by the demo limit of USD 100m. Above 1.0 is a breach."
$$;

-- 2. Ownership data quality (supports the data contract rules)
CREATE OR REPLACE VIEW mv_ownership_quality
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Quality of extracted shareholder registers. Synthetic data."
source: accenture.connected_party_demo.gold_ownership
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
$$;

-- 3. Facility portfolio by borrower
CREATE OR REPLACE VIEW mv_borrower_facilities
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Approved credit facilities by borrower, in USD millions. Synthetic data."
source: accenture.connected_party_demo.gold_facility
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
$$;

-- Query examples
SELECT ultimate_controller,
       MEASURE(total_exposure_usd_m) AS exposure_usd_m,
       MEASURE(borrower_count) AS borrowers,
       MEASURE(limit_utilisation) AS limit_utilisation
FROM mv_group_exposure
GROUP BY ALL
ORDER BY exposure_usd_m DESC;

SELECT company, MEASURE(total_ownership_pct) AS total_pct, MEASURE(invalid_pct_rows) AS invalid_rows
FROM mv_ownership_quality GROUP BY ALL;

-- Comments on the tables (shown in Catalog Explorer, Genie, Ontos)
COMMENT ON TABLE gold_ownership IS 'Shareholder stakes extracted from register PDFs. One row per shareholder per company. Synthetic.';
COMMENT ON TABLE gold_control IS 'Control chains: owner controls company when holding over 50 percent at every step, up to 4 steps. Demo rule.';
COMMENT ON TABLE gold_facility IS 'Approved credit facilities by borrower in USD millions, from facility letters. Synthetic.';
COMMENT ON VIEW group_exposure IS 'Group exposure by ultimate controller against a demo USD 100m limit, with evidence paths.';
ALTER TABLE gold_ownership ALTER COLUMN pct COMMENT 'Percentage held, 0 to 100';
ALTER TABLE gold_ownership ALTER COLUMN owner_type COMMENT 'Person or Company';
ALTER TABLE gold_ownership ALTER COLUMN source_file COMMENT 'Register PDF used as evidence';
ALTER TABLE gold_facility ALTER COLUMN amountUSDm COMMENT 'Approved facility amount in USD millions';
