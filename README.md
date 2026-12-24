# Customer churn analysis

**Who should get an offer of help when they sign up for fiber?** I tested a four-part targeting rule against 7,043 customer records. It picked up a large share of departures but missed **217 of the 643** among newer month-to-month fiber customers. I would test guided setup on both sides of that rule.

[Read the 18-page report](Case_Study_01_Customer_Churn_Analysis.pdf) · [Explore the Tableau dashboard](https://public.tableau.com/app/profile/rayan.braccio/viz/CustomerRetentionRevenueAssuranceDashboard/ExecutiveDashboard) · [Inspect the selection logic](sql/05_retention_decision.sql)

## The decision in numbers

The IBM Telco Customer Churn dataset records 1,869 departures, or **26.54%** of customers. Their monthly charges total **$139,130.85**. That is the revenue associated with closed accounts. The file cannot tell us how much a retention program could save.

I started with monthly fiber subscribers who paid by electronic check and had no technical support. I then checked what would happen if the team also included all monthly fiber customers with up to 12 months of recorded tenure.

| Selection | Customers | Departures | Share of all departures | Monthly charges on closed accounts |
|---|---:|---:|---:|---:|
| Original four criteria | 1,138 | 716 | 38.31% | $61,358.05 |
| Additional early fiber customers | 327 | 217 | 11.61% | $18,094.00 |
| **Either rule, counted once** | **1,465** | **933** | **49.92%** | **$79,452.05** |

The wider group represents 20.80% of customers and 57.11% of the monthly charges associated with departures. I counted the 589 accounts meeting both rules once. These are historical records, so the counts describe coverage rather than a live outreach list.

## Why the comparison group matters

| Population | Churn inside the original rule | Churn outside it | Difference in percentage points |
|---|---:|---:|---:|
| All customers | 62.92% | 19.53% | 43.39 |
| Month-to-month fiber | 62.92% | 45.05% | 17.87 |
| Month-to-month fiber, 0–12 months | 72.33% | 66.36% | 5.97 |
| Month-to-month fiber, 13+ months | 52.82% | 34.54% | 18.28 |

Each row defines its own comparison. Among newer customers, 426 of 589 inside the rule and 217 of 327 outside it had left. A filter that looks decisive across the entire customer base separates these customers much less clearly. The data cannot establish whether a payment method or the absence of support caused anyone to leave.

## How I would test it

1. **Enroll new monthly fiber customers.** Record whether each account meets the original criteria at activation. Set a minimum worthwhile improvement and estimate sample size from a current 90-day baseline.
2. **Randomize within both groups.** Offer guided setup to half of each group. Give the other half usual care. Keep pricing and discounts unchanged.
3. **Measure cancellations at 90 days.** Include everyone assigned, even if they declined the offer. Wait until the last customer completes follow-up. Report the difference between arms with a 95% confidence interval.
4. **Decide on unit economics.** Compare the incremental contribution from customers retained with the cost of contacting and supporting everyone assigned. Expand only if evidence clears the break-even threshold and complaints and service times stay within agreed limits.

The pilot is a proposal. The dataset has no recorded offer history, experimental assignment or intervention costs.

## Reproduce the analysis

From the repository root, run the following command using Python 3 and SQLite 3.25 or newer. It uses only the Python standard library and an in-memory database.

```bash
python3 scripts/verify_analysis.py
```

The [verification script](scripts/verify_analysis.py) executes five SQL files, reads 20 result sets and checks the published totals. To rebuild the cleaned file separately, run the [preparation script](scripts/build_clean_dataset.py) on the [raw CSV](data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv).

```bash
python3 scripts/build_clean_dataset.py \
  --input data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv \
  --output rebuilt_telco.csv
```

I retained all 7,043 records and confirmed unique customer IDs. All 11 blank total charges belonged to zero-tenure accounts. The [cleaned dataset](data/processed/telco_customer_churn_clean.csv) preserves the original 21 columns and adds 12 derived fields.

| Evidence | Files |
|---|---|
| Input and cleaning | [Dictionary](docs/data_dictionary.csv) · [Cleaning decisions](docs/CLEANING_DOCUMENTATION.md) · [Dataset package](docs/DATA_PACKAGE_README.md) · [Manifest](MANIFEST.json) |
| Validation | [Reconciliation](docs/QA_RECONCILIATION.md) · [Quality checks](sql/01_data_quality_validation.sql) · [Executive KPIs](sql/02_executive_kpis.sql) |
| Analysis | [Segmentation](sql/03_churn_segmentation.sql) · [Revenue scenarios](sql/04_priority_segment_and_revenue.sql) · [Rule comparison](sql/05_retention_decision.sql) · [SQL guide](sql/README.md) |
| Visualization | [Dashboard preview](dashboard/dashboard_preview.png) · [Dashboard notes](dashboard/README.md) |

---

[Rayan Braccio](https://rayanbraccio.com/en) · [LinkedIn](https://www.linkedin.com/in/rayan-braccio-94a70a166/) · [Next case study — Platform enforcement reliability](https://github.com/rayanbraccio/platform-enforcement-reliability-audit)
