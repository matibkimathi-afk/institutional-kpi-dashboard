-- KPI views over the star schema. Each view returns one row per month (and campus where relevant).

-- Fee collection rate by campus and month
CREATE VIEW vw_fee_collection AS
SELECT d.date, d.academic_year, c.campus_name,
       SUM(f.fees_billed_kes)    AS fees_billed_kes,
       SUM(f.fees_collected_kes) AS fees_collected_kes,
       ROUND(1.0 * SUM(f.fees_collected_kes) / SUM(f.fees_billed_kes), 4) AS collection_rate
FROM fact_fee_collection f
JOIN dim_date d   ON d.date_key = f.date_key
JOIN dim_campus c ON c.campus_key = f.campus_key
GROUP BY d.date, d.academic_year, c.campus_name;

-- Enrolment, intake and monthly withdrawal rate by campus
CREATE VIEW vw_enrolment AS
SELECT d.date, d.academic_year, c.campus_name,
       SUM(e.active_students) AS active_students,
       SUM(e.new_students)    AS new_students,
       SUM(e.withdrawals)     AS withdrawals,
       ROUND(1.0 * SUM(e.withdrawals) / SUM(e.active_students), 4) AS withdrawal_rate
FROM fact_enrolment e
JOIN dim_date d   ON d.date_key = e.date_key
JOIN dim_campus c ON c.campus_key = e.campus_key
GROUP BY d.date, d.academic_year, c.campus_name;

-- Student–staff ratio (full-time equivalent: part-time staff count as 0.5)
CREATE VIEW vw_student_staff_ratio AS
WITH s AS (
  SELECT date_key, campus_key,
         SUM(fulltime_academic_staff + 0.5 * parttime_academic_staff) AS fte_staff,
         SUM(staff_with_phd) AS phd_staff,
         SUM(fulltime_academic_staff) AS ft_staff
  FROM fact_staffing GROUP BY date_key, campus_key),
e AS (
  SELECT date_key, campus_key, SUM(active_students) AS students
  FROM fact_enrolment GROUP BY date_key, campus_key)
SELECT d.date, c.campus_name, e.students, s.fte_staff,
       ROUND(e.students / s.fte_staff, 1) AS student_staff_ratio,
       ROUND(1.0 * s.phd_staff / s.ft_staff, 3) AS phd_share
FROM s JOIN e USING (date_key, campus_key)
JOIN dim_date d   ON d.date_key = s.date_key
JOIN dim_campus c ON c.campus_key = s.campus_key;
