"""Produce the monthly management KPI report from the warehouse views.

Usage:  python src/monthly_kpi_report.py [YYYY-MM]   (defaults to the latest month)
Output: reports/kpi_report_<YYYY-MM>.md and figures/*.png
"""
import sqlite3
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB, FIG, REP = ROOT / "warehouse" / "university_kpi.db", ROOT / "figures", ROOT / "reports"
BLUE, GREY, RED, AMBER, GREEN = "#2E75B6", "#BFBFBF", "#C0504D", "#E3A21A", "#4E9A06"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 10})

# Targets set by management (illustrative). direction: 'up' = higher is better.
TARGETS = {
    "Fee collection rate": (0.80, "up", "{:.1%}"),
    "Monthly withdrawal rate": (0.008, "down", "{:.2%}"),
    "Student–staff ratio (FTE)": (30.0, "down", "{:.1f}"),
    "Share of full-time staff with PhD": (0.45, "up", "{:.1%}"),
}


def rag(value, target, direction, tolerance=0.05):
    good = value >= target if direction == "up" else value <= target
    if good:
        return "Green"
    gap = abs(value - target) / target
    return "Amber" if gap <= tolerance else "Red"


def load():
    with sqlite3.connect(DB) as con:
        q = lambda v: pd.read_sql(f"SELECT * FROM {v}", con, parse_dates=["date"])
        return q("vw_fee_collection"), q("vw_enrolment"), q("vw_student_staff_ratio")


def main():
    FIG.mkdir(exist_ok=True)
    REP.mkdir(exist_ok=True)
    fee, enr, ssr = load()
    month = pd.Timestamp(sys.argv[1] + "-01") if len(sys.argv) > 1 else fee["date"].max()
    prev = month - pd.DateOffset(months=1)
    label = month.strftime("%B %Y")

    def kpis(m):
        f, e, s = fee[fee.date == m], enr[enr.date == m], ssr[ssr.date == m]
        return {
            "Fee collection rate": f.fees_collected_kes.sum() / f.fees_billed_kes.sum(),
            "Monthly withdrawal rate": e.withdrawals.sum() / e.active_students.sum(),
            "Student–staff ratio (FTE)": s.students.sum() / s.fte_staff.sum(),
            "Share of full-time staff with PhD": (s.phd_share * s.fte_staff).sum() / s.fte_staff.sum(),
        }

    now, before = kpis(month), kpis(prev)
    rows = []
    for k, (target, direction, fmt) in TARGETS.items():
        status = rag(now[k], target, direction)
        change = now[k] - before[k]
        arrow = "▲" if change > 0 else "▼" if change < 0 else "■"
        rows.append(f"| {k} | **{fmt.format(now[k])}** | {fmt.format(target)} | {arrow} {fmt.format(abs(change))} | {status} |")

    # Trend chart: fee collection by campus, 24 months, Thika highlighted vs rest
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for campus, g in fee.groupby("campus_name"):
        g = g.sort_values("date")
        ax.plot(g.date, g.collection_rate * 100, color=BLUE if campus == "Thika" else GREY,
                lw=2 if campus == "Thika" else 1, label=campus if campus == "Thika" else None)
    ax.axhline(TARGETS["Fee collection rate"][0] * 100, color=RED, ls="--", lw=1)
    ax.text(fee.date.max(), 80.3, "Target 80%", ha="right", color=RED, fontsize=8)
    ax.set_ylabel("Fee collection rate (%)")
    ax.set_title("Thika meets the 80% fee collection target in most months; satellite campuses (grey) rarely do", loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "fee_collection_trend.png", dpi=150)
    plt.close(fig)

    # Enrolment trend (total)
    tot = enr.groupby("date")[["active_students", "new_students"]].sum()
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.plot(tot.index, tot.active_students, color=BLUE, lw=2)
    ax.bar(tot.index, tot.new_students, width=20, color=GREY, label="New intake")
    ax.set_title("Active students (line) and new intake (bars), all campuses", loc="left")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    fig.tight_layout()
    fig.savefig(FIG / "enrolment_trend.png", dpi=150)
    plt.close(fig)

    # Campus comparison for the month
    cm = (fee[fee.date == month].set_index("campus_name")[["collection_rate"]]
          .join(enr[enr.date == month].set_index("campus_name")[["active_students", "withdrawal_rate"]])
          .join(ssr[ssr.date == month].set_index("campus_name")[["student_staff_ratio"]])
          .sort_values("collection_rate", ascending=False))
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    colors = [GREEN if v >= 0.8 else AMBER if v >= 0.76 else RED for v in cm.collection_rate]
    ax.barh(cm.index[::-1], cm.collection_rate[::-1] * 100, color=colors[::-1])
    ax.axvline(80, color="black", ls="--", lw=1)
    for i, v in enumerate(cm.collection_rate[::-1]):
        ax.text(v * 100 + 0.5, i, f"{v:.0%}", va="center", fontsize=8)
    ax.set_xlabel("Fee collection rate (%)")
    ax.set_title(f"Fee collection by campus, {label}", loc="left")
    fig.tight_layout()
    fig.savefig(FIG / "campus_fee_collection.png", dpi=150)
    plt.close(fig)

    cm_out = cm.copy()
    cm_out["collection_rate"] = cm_out.collection_rate.map("{:.1%}".format)
    cm_out["withdrawal_rate"] = cm_out.withdrawal_rate.map("{:.2%}".format)
    cm_out["active_students"] = cm_out.active_students.map("{:,}".format)
    cm_out.columns = ["Fee collection", "Active students", "Withdrawal rate", "Student–staff ratio"]

    red = [r.split("|")[1].strip() for r in rows if r.endswith("Red |")]
    lines = [
        f"# Management KPI Report — {label}", "",
        f"Source: `warehouse/university_kpi.db` (star schema). Generated by `src/monthly_kpi_report.py`.", "",
        "## Summary", "",
        (f"**{len(red)} KPI(s) need attention:** {', '.join(red)}." if red else "**All KPIs are on or near target.**"),
        "", "## Scorecard", "",
        "| KPI | This month | Target | Change vs last month (pts) | Status |",
        "| --- | ---: | ---: | ---: | --- |", *rows, "",
        "Status: Green = on target · Amber = within 5% of target · Red = more than 5% off target.", "",
        "## Campus comparison", "", cm_out.to_markdown(), "",
        "![Campus fee collection](../figures/campus_fee_collection.png)", "",
        "## Trends", "", "![Fee collection trend](../figures/fee_collection_trend.png)", "",
        "![Enrolment trend](../figures/enrolment_trend.png)", "",
    ]
    out = REP / f"kpi_report_{month:%Y-%m}.md"
    out.write_text("\n".join(lines))
    print("\n".join(lines[4:16]))
    print(f"\nwrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
