# Power BI Build Guide

How to build the **University Management KPI Dashboard** from the CSVs in `model/`. Takes about an hour in Power BI Desktop.

## 1. Load the data

1. Run `python src/build_warehouse.py` to (re)generate `model/*.csv`.
2. Power BI Desktop → **Get data → Folder** → select the `model/` folder → **Combine & Transform**, or load each CSV with **Get data → Text/CSV**.
3. In Power Query, check types: `date` = Date, all `*_key` = Text (except `date_key` = Whole number), all counts and KES = Whole number.
4. **Close & Apply.**

## 2. Build the relationships (Model view)

Star schema — every relationship is **one-to-many, single direction**, dimension → fact:

| From (one) | To (many) | Key |
| --- | --- | --- |
| dim_date | fact_enrolment, fact_fee_collection, fact_staffing | `date_key` |
| dim_campus | fact_enrolment, fact_fee_collection, fact_staffing | `campus_key` |
| dim_programme | fact_enrolment, fact_fee_collection | `programme_key` |
| dim_school | dim_programme, fact_staffing | `school_key` |

Then mark `dim_date` as a date table: right-click → **Mark as date table** → column `date`.

## 3. Add the measures

Copy the measures from [`DAX_measures.md`](DAX_measures.md).

## 4. Build the report pages

**Page 1 — Executive overview**
- 4 KPI cards: Active Students, Fee Collection Rate, Withdrawal Rate, Student Staff Ratio.
- Line chart: Fee Collection Rate by `dim_date[date]`, legend `dim_campus[campus_name]`; add a constant line at 0.80.
- Clustered bar: Fee Collection Rate by campus, with conditional formatting on `Fee Collection Status` (Green / Amber / Red).
- Slicers: `dim_date[academic_year]`, `dim_campus[campus_name]`.

**Page 2 — Enrolment & retention**
- Line + column chart: Active Students (line) and New Students (columns) by month.
- Matrix: rows = `dim_school[school_name]` → `dim_programme[programme_name]`, values = Active Students, Withdrawals, Withdrawal Rate, Active Students YoY %.

**Page 3 — Staffing**
- Bar: Student Staff Ratio by campus.
- Bar: PhD Share by school, with a constant line at 0.45 (target).

## 5. Finish

- Theme: View → Themes → choose a clean theme; use one accent colour.
- Add a text box on each page with the data refresh date.
- Save as `powerbi/University_KPI_Dashboard.pbix`, take screenshots of each page into `powerbi/screenshots/`, and add them to the main README.
