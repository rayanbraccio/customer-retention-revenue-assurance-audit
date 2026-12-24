# SQL Analysis Package

These scripts reproduce the principal quality controls, executive KPIs, churn segmentation and revenue analysis used in the case study.

## SQL dialect

The queries are written for **SQLite** and use the cleaned customer-level dataset.

Import:

`data/processed/telco_customer_churn_clean.csv`

as a table named:

`telco_customer_churn_clean`

The table must retain the column names supplied in the CSV.

## Execution order

1. `01_data_quality_validation.sql`
2. `02_executive_kpis.sql`
3. `03_churn_segmentation.sql`
4. `04_priority_segment_and_revenue.sql`
5. [Selection rules and coverage](05_retention_decision.sql)

Each file is read-only and can be executed independently after the table has been created.

## Expected control totals

- Customers: 7,043
- Churned customers: 1,869
- Churn rate: 26.54%
- Gross MRR: $456,116.60
- Churned-account MRR: $139,130.85
- Priority segment: 1,138 customers, 716 churns, 62.92% churn

## Validation

From the repository root, run `python3 scripts/verify_analysis.py`. The script executes all five SQL files in memory and checks the published totals. The five files return 20 result sets.

Query 04 works in integer cents and uses half-even rounding for the monthly revenue scenarios. At 10% of $139,130.85, that gives $13,913.08. The annualized estimate applies the percentage before rounding.

Query 05 first compares churn inside and outside the rule within the same customer pool. It then counts the overlap and union of the two rules. The 589 accounts that meet both criteria enter the combined total once. The historical comparison cannot tell us whether an intervention would have retained these customers.
