# DAX Measures

Create these in a dedicated `_Measures` table (Home → Enter data → name it `_Measures`, then delete the default column).

```dax
Active Students =
SUM ( fact_enrolment[active_students] )

New Students =
SUM ( fact_enrolment[new_students] )

Withdrawals =
SUM ( fact_enrolment[withdrawals] )

Withdrawal Rate =
DIVIDE ( [Withdrawals], [Active Students] )

Fees Billed (KES) =
SUM ( fact_fee_collection[fees_billed_kes] )

Fees Collected (KES) =
SUM ( fact_fee_collection[fees_collected_kes] )

Fee Collection Rate =
DIVIDE ( [Fees Collected (KES)], [Fees Billed (KES)] )

Fee Collection Target = 0.80

Fee Collection Status =
VAR r = [Fee Collection Rate]
RETURN
    SWITCH (
        TRUE (),
        r >= [Fee Collection Target], "Green",
        r >= [Fee Collection Target] * 0.95, "Amber",
        "Red"
    )

FTE Academic Staff =
SUM ( fact_staffing[fulltime_academic_staff] )
    + 0.5 * SUM ( fact_staffing[parttime_academic_staff] )

Student Staff Ratio =
DIVIDE ( [Active Students], [FTE Academic Staff] )

PhD Share =
DIVIDE (
    SUM ( fact_staffing[staff_with_phd] ),
    SUM ( fact_staffing[fulltime_academic_staff] )
)

Fee Collection Rate (Prev Month) =
CALCULATE ( [Fee Collection Rate], DATEADD ( dim_date[date], -1, MONTH ) )

Fee Collection Change (pts) =
[Fee Collection Rate] - [Fee Collection Rate (Prev Month)]

Active Students YoY % =
VAR prev = CALCULATE ( [Active Students], SAMEPERIODLASTYEAR ( dim_date[date] ) )
RETURN DIVIDE ( [Active Students] - prev, prev )
```

Format the rate measures as **Percentage, 1 decimal**, and the KES measures as **Whole number with thousands separator**.
