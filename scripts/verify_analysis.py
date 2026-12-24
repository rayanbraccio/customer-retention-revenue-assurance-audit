"""Verify the published retention metrics with SQLite and the packaged CSV data."""

import csv
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(db, name):
    """Use numeric affinity for counts and rates, preserving missing fields as NULL."""
    path = ROOT / "data" / "processed" / (name + ".csv")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        fields = next(reader, [])
        if not fields or not all(field.isidentifier() for field in fields):
            raise ValueError(f"{path.name} has an invalid or missing header")
        schema = ", ".join(f'"{field}" NUMERIC' for field in fields)
        db.execute(f'CREATE TABLE "{name}" ({schema})')
        marks = ", ".join("?" for _ in fields)
        rows = ([v.strip() or None for v in row] for row in reader)
        db.executemany(f'INSERT INTO "{name}" VALUES ({marks})', rows)


def run_queries(db):
    """Execute every statement, including multi-query files, without writing data."""
    db.execute("PRAGMA query_only = ON")
    files = sorted((ROOT / "sql").glob("*.sql"))
    for number in range(1, 6):
        if not any(path.name.startswith(f"{number:02}_") for path in files):
            raise ValueError(f"Missing SQL file {number:02}")
    queries = {}
    for path in files:
        results, sql = [], ""
        try:
            for line in path.read_text(encoding="utf-8-sig").splitlines(True):
                sql += line
                if sqlite3.complete_statement(sql):
                    results.append(db.execute(sql).fetchall())
                    sql = ""
            # A trailing comment is fine, an unfinished statement is not.
            if db.execute(sql).description:
                raise ValueError(f"{path.name} needs a final semicolon")
        except sqlite3.Error as exc:
            raise ValueError(f"{path.name} failed ({exc})") from exc
        if not results or not all(results):
            raise ValueError(f"{path.name} returned no rows")
        queries[path.name] = results
    count = sum(map(len, queries.values()))
    print(f"Ran {len(files)} SQL files and read {count} result sets.")
    return queries


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label} expected {expected}, got {actual}")


def verify(db):
    load(db, "telco_customer_churn_clean")
    q = run_queries(db)
    controls = q["01_data_quality_validation.sql"]
    check("Customer IDs", controls[0], [(7043, 7043, 0)])
    check("Blank source charges", controls[1], [(11, 0, 11)])
    check("Missing fields", controls[2], [(0, 0, 0, 0)])
    check("Churn flags", controls[3], [(0,)])

    # Rebuild the targeting rule from source fields, independently of saved flags.
    invalid = db.execute("""
        SELECT COUNT(*) FROM telco_customer_churn_clean
        WHERE customerID IS NULL OR Churn IS NULL OR Churn NOT IN ('Yes','No')
           OR typeof(MonthlyCharges) NOT IN ('integer','real')
           OR typeof(TotalCharges_clean) NOT IN ('integer','real')
           OR flag_month_to_month IS NOT (Contract = 'Month-to-month')
           OR flag_fiber_optic IS NOT (InternetService = 'Fiber optic')
           OR flag_first_12m_mtm_fiber IS NOT (
               tenure BETWEEN 0 AND 12 AND Contract = 'Month-to-month'
               AND InternetService = 'Fiber optic'
           )
           OR flag_priority_segment IS NOT (
               Contract = 'Month-to-month' AND InternetService = 'Fiber optic'
               AND PaymentMethod = 'Electronic check' AND TechSupport = 'No'
           )
    """).fetchone()[0]
    check("Invalid customer records", invalid, 0)

    kpis = q["02_executive_kpis.sql"]
    check("Customer and revenue totals", kpis[0],
          [(7043, 1869, 26.54, 456116.60, 139130.85, 1669570.20)])
    check("Median tenure", dict(kpis[2]), {"Yes": 10, "No": 38})
    contracts = q["03_churn_segmentation.sql"][0]
    check("Contract totals", sum(row[1] for row in contracts), 7043)
    check("Month-to-month departures", contracts[0][:3], ("Month-to-month", 3875, 1655))
    segment = q["04_priority_segment_and_revenue.sql"]
    check("Priority group", segment[0], [(1138, 716, 62.92, 16.16, 38.31, 61358.05)])
    check("First-year group", segment[1], [(916, 643, 70.20, 53178.30)])
    check("10% scenario", segment[3][-1], ("10.00%", 13913.08, 166957.02))

    pools, coverage = q["05_retention_decision.sql"]
    check("Churn gaps in percentage points", [r[9] for r in pools],
          [43.39, 17.87, 5.97, 18.28])
    check("Early fiber outside priority", pools[2][5:9], (327, 217, 66.36, 18094.00))
    check("Share of early exits outside priority", pools[2][-1], 33.75)
    check("Either rule, counted once", coverage[-1][1:],
          (1465, 933, 532, 63.69, 20.80, 49.92, 79452.05, 57.11))

    n, lost, rate, _, mrr, _ = kpis[0][0]
    size, departures, _, share, loss_share, _ = segment[0][0]
    print(f"Verified {lost:,} departures among {n:,} customers ({rate:.2f}%).")
    print(f"Monthly charges on closed accounts total ${mrr:,.2f}.")
    print(f"Priority group contains {size:,} customers ({share:.2f}%) "
          f"and {departures} departures ({loss_share:.2f}%).")
    print(f"Either rule covers {coverage[-1][2]} departures ({coverage[-1][6]:.2f}%).")


if __name__ == "__main__":
    try:
        with closing(sqlite3.connect(":memory:")) as connection:
            verify(connection)
    except (OSError, sqlite3.Error, csv.Error, ValueError, KeyError, IndexError) as error:
        raise SystemExit(f"Verification failed — {error}") from None

