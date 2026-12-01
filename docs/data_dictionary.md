# Data Dictionary

## Dimensions

**dim_date** — one row per month, Jan 2024 – Dec 2025

| Field | Type | Description |
| --- | --- | --- |
| date_key | int | YYYYMMDD of the first day of the month (primary key) |
| date | date | First day of the month |
| year, quarter, month, month_name | | Calendar attributes |
| academic_year | text | September–August academic year, e.g. `2024/2025` |
| semester | text | `Sep–Dec`, `Jan–Apr` or `May–Aug` |

**dim_campus**

| Field | Type | Description |
| --- | --- | --- |
| campus_key | text | Campus code, e.g. `THK` (primary key) |
| campus_name | text | Campus name |
| campus_type | text | `Main` or `Satellite` |

**dim_school**

| Field | Type | Description |
| --- | --- | --- |
| school_key | text | School code (primary key) |
| school_name | text | School name |

**dim_programme**

| Field | Type | Description |
| --- | --- | --- |
| programme_key | text | Programme code (primary key) |
| programme_name | text | Programme name |
| school_key | text | Owning school (foreign key → dim_school) |
| level | text | `Diploma`, `Degree` or `Masters` |
| annual_fee_kes | int | Annual tuition fee in KES |

## Facts

**fact_enrolment** — grain: month × campus × programme

| Field | Type | Description |
| --- | --- | --- |
| date_key, campus_key, programme_key | | Foreign keys |
| active_students | int | Students registered and active in the month |
| new_students | int | New intake (January, May and September only) |
| withdrawals | int | Students who withdrew in the month |

**fact_fee_collection** — grain: month × campus × programme

| Field | Type | Description |
| --- | --- | --- |
| date_key, campus_key, programme_key | | Foreign keys |
| fees_billed_kes | int | Fees invoiced in the month |
| fees_collected_kes | int | Fees received in the month (≤ billed) |

**fact_staffing** — grain: month × campus × school

| Field | Type | Description |
| --- | --- | --- |
| date_key, campus_key, school_key | | Foreign keys |
| fulltime_academic_staff | int | Full-time teaching staff |
| parttime_academic_staff | int | Part-time teaching staff (counted as 0.5 FTE) |
| staff_with_phd | int | Full-time staff holding a PhD |
