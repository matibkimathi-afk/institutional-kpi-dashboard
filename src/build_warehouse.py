"""Build a star-schema data model for university management KPIs.

1. Generates synthetic monthly operational data for 2024–2025 (no real data).
2. Shapes it into dimension and fact tables.
3. Writes them to a SQLite warehouse (warehouse/university_kpi.db) and to
   model/*.csv for loading into Power BI.
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL, WH = ROOT / "model", ROOT / "warehouse"
RNG = np.random.default_rng(7)

CAMPUSES = [("THK", "Thika", "Main"), ("NRB", "Nairobi", "Satellite"), ("MSA", "Mombasa", "Satellite"),
            ("NKR", "Nakuru", "Satellite"), ("ELD", "Eldoret", "Satellite"), ("MRU", "Meru", "Satellite")]
SCHOOLS = [("COMP", "Computing & Informatics"), ("BUS", "Business & Economics"),
           ("HSC", "Health Sciences"), ("EDU", "Education"), ("PAS", "Pure & Applied Sciences")]
PROGRAMMES = [("P01", "BSc Computer Science", "COMP", "Degree", 120000), ("P02", "BSc Information Technology", "COMP", "Degree", 115000),
              ("P03", "Diploma in IT", "COMP", "Diploma", 70000), ("P04", "BCom", "BUS", "Degree", 110000),
              ("P05", "BBA", "BUS", "Degree", 110000), ("P06", "MBA", "BUS", "Masters", 160000),
              ("P07", "BSc Nursing", "HSC", "Degree", 180000), ("P08", "BPharm", "HSC", "Degree", 190000),
              ("P09", "BEd Arts", "EDU", "Degree", 95000), ("P10", "BSc Statistics", "PAS", "Degree", 105000)]
CAMPUS_SIZE = {"THK": 1.0, "NRB": 0.8, "MSA": 0.4, "NKR": 0.4, "ELD": 0.35, "MRU": 0.3}


def dim_date():
    d = pd.DataFrame({"date": pd.date_range("2024-01-01", "2025-12-01", freq="MS")})
    d["date_key"] = d["date"].dt.strftime("%Y%m%d").astype(int)
    d["year"], d["month"] = d["date"].dt.year, d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["quarter"] = "Q" + d["date"].dt.quarter.astype(str)
    # Academic year runs September–August
    d["academic_year"] = np.where(d["month"] >= 9, d["year"].astype(str) + "/" + (d["year"] + 1).astype(str),
                                  (d["year"] - 1).astype(str) + "/" + d["year"].astype(str))
    d["semester"] = np.select([d["month"].between(9, 12), d["month"].between(1, 4)], ["Sep–Dec", "Jan–Apr"], "May–Aug")
    return d[["date_key", "date", "year", "quarter", "month", "month_name", "academic_year", "semester"]]


def facts(dates):
    enrol, fees, staff = [], [], []
    for _, d in dates.iterrows():
        growth = 1 + 0.004 * ((d["year"] - 2024) * 12 + d["month"])
        intake_month = d["month"] in (1, 5, 9)
        for c, *_ in CAMPUSES:
            for p, _, school, level, fee in PROGRAMMES:
                base = 220 * CAMPUS_SIZE[c] * (0.5 if level == "Masters" else 1) * growth
                active = int(base * RNG.uniform(0.85, 1.15))
                new = int(active * RNG.uniform(0.18, 0.26)) if intake_month else 0
                withdrawn = int(RNG.binomial(active, 0.008 * (1.5 if c in ("ELD", "MRU") else 1)))
                enrol.append((d["date_key"], c, p, active, new, withdrawn))
                billed = active * fee / 4 if intake_month else active * fee * 0.02
                rate = RNG.normal(0.83 if c == "THK" else 0.76, 0.05)
                fees.append((d["date_key"], c, p, round(billed, -2), round(billed * np.clip(rate, 0.4, 1), -2)))
        for c, *_ in CAMPUSES:
            for s, _ in SCHOOLS:
                ft = int(14 * CAMPUS_SIZE[c] * RNG.uniform(0.9, 1.1)) + 2
                pt = int(9 * CAMPUS_SIZE[c] * RNG.uniform(0.8, 1.2)) + 1
                phd = int(ft * RNG.uniform(0.35, 0.55))
                staff.append((d["date_key"], c, s, ft, pt, phd))
    fe = pd.DataFrame(enrol, columns=["date_key", "campus_key", "programme_key", "active_students", "new_students", "withdrawals"])
    ff = pd.DataFrame(fees, columns=["date_key", "campus_key", "programme_key", "fees_billed_kes", "fees_collected_kes"])
    fs = pd.DataFrame(staff, columns=["date_key", "campus_key", "school_key", "fulltime_academic_staff",
                                      "parttime_academic_staff", "staff_with_phd"])
    return fe, ff, fs


def main():
    MODEL.mkdir(exist_ok=True)
    WH.mkdir(exist_ok=True)
    dates = dim_date()
    tables = {
        "dim_date": dates,
        "dim_campus": pd.DataFrame(CAMPUSES, columns=["campus_key", "campus_name", "campus_type"]),
        "dim_school": pd.DataFrame(SCHOOLS, columns=["school_key", "school_name"]),
        "dim_programme": pd.DataFrame(PROGRAMMES, columns=["programme_key", "programme_name", "school_key", "level", "annual_fee_kes"]),
    }
    tables["fact_enrolment"], tables["fact_fee_collection"], tables["fact_staffing"] = facts(dates)

    # Validation before load: keys must resolve to a dimension row
    checks = [("fact_enrolment", "campus_key", "dim_campus"), ("fact_enrolment", "programme_key", "dim_programme"),
              ("fact_fee_collection", "date_key", "dim_date"), ("fact_staffing", "school_key", "dim_school")]
    for fact, key, dim in checks:
        missing = ~tables[fact][key].isin(tables[dim][key])
        assert not missing.any(), f"{fact}.{key}: {missing.sum()} orphan keys"
    assert (tables["fact_fee_collection"]["fees_collected_kes"] <= tables["fact_fee_collection"]["fees_billed_kes"]).all()

    db = WH / "university_kpi.db"
    db.unlink(missing_ok=True)
    with sqlite3.connect(db) as con:
        for name, df in tables.items():
            df.to_sql(name, con, index=False)
            df.to_csv(MODEL / f"{name}.csv", index=False)
        con.executescript((ROOT / "sql" / "kpi_views.sql").read_text())
    for name, df in tables.items():
        print(f"{name:22s} {len(df):>6,} rows")


if __name__ == "__main__":
    main()
