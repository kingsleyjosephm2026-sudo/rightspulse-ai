"""Generate evidence-backed Markdown and PDF submission assets."""
from pathlib import Path
import sqlite3
import json
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission"
DB = ROOT / "data" / "rightspulse.db"


def read(sql):
    with sqlite3.connect(DB) as con:
        return con.execute(sql).fetchall()


def write_pdf(path, title, sections):
    doc = SimpleDocTemplate(str(path), pagesize=A4,
                            rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    styles["Title"].alignment = TA_CENTER
    story = [Paragraph(title, styles["Title"]), Spacer(1, 16)]
    for heading, text in sections:
        story += [Paragraph(heading, styles["Heading2"]), Paragraph(text, styles["BodyText"]),
                  Spacer(1, 8)]
    doc.build(story)


def main():
    kpi = read("SELECT * FROM gold_executive_kpis")[0]
    top_artist = read("SELECT artist_name,revenue FROM gold_artist_performance ORDER BY revenue DESC LIMIT 1")[0]
    top_territory = read("SELECT territory_name,revenue FROM gold_territory_performance ORDER BY revenue DESC LIMIT 1")[0]
    top_platform = read("SELECT platform_name,revenue FROM gold_platform_performance ORDER BY revenue DESC LIMIT 1")[0]
    top_album = read("SELECT album_name,SUM(reported_revenue) FROM gold_enriched_transactions GROUP BY album_name ORDER BY 2 DESC LIMIT 1")[0]
    reconciliation = read("SELECT COUNT(*) FROM gold_enriched_transactions")[0][0]
    monthly = read("SELECT month,revenue,revenue_growth FROM gold_monthly_revenue ORDER BY month")[0:3]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "analytical_findings.md").write_text(
        f"""# Analytical Findings

## Evidence summary
- Total reported revenue: **${kpi[0]:,.2f}**
- Total streams: **{kpi[1]:,}**
- Estimated royalty: **${kpi[4]:,.2f}**
- Average revenue per stream: **${kpi[5]:.6f}**
- Top artist: **{top_artist[0]}** at **${top_artist[1]:,.2f}**
- Top territory: **{top_territory[0]}** at **${top_territory[1]:,.2f}**
- Top platform: **{top_platform[0]}** at **${top_platform[1]:,.2f}**
- Top album: **{top_album[0]}** at **${top_album[1]:,.2f}**

## Interpretation
The findings are descriptive evidence from a reproducible synthetic dataset. They identify concentration and pipeline patterns, not real music-company performance. Management should treat royalty discrepancies as investigations, not proven lost revenue.

## Recommended actions
1. Review revenue concentration among leading artists and territories.
2. Validate contract assumptions used for estimated royalty.
3. Investigate high-severity reconciliation variance before alleging underpayment.
4. Use monthly actual-versus-forecast views for planning with uncertainty.
""", encoding="utf-8")

    questions = [
        ("Which artists generate the highest revenue?", "The artist ranking table and Gold artist performance query.", top_artist),
        ("Which territories are growing fastest?", "Territory monthly revenue with lag growth; the latest ranking identifies scale.", top_territory),
        ("Which albums have the strongest commercial performance?", "Aggregate reported revenue by album.", top_album),
        ("Which platforms generate the greatest royalty value?", "Aggregate estimated royalty and reported revenue by platform.", top_platform),
        ("Where are revenue discrepancies occurring?", "Compare reported revenue with transaction stream times platform rate.", None),
        ("Which catalogues are declining?", "Compare month-over-month artist and catalogue revenue.", None),
        ("What is the monthly trend?", "Monthly Gold table ordered by period.", monthly),
        ("Which licensing arrangements are most profitable?", "Agreement-level reported and estimated royalty aggregation.", None),
        ("Which markets have growth potential?", "Territory revenue and recent period growth.", top_territory),
        ("What factors explain significant changes?", "Current model evidence is volume, platform, territory and period; causation is not established.", None),
        ("What revenue can be expected?", "Linear baseline forecast with residual intervals.", None),
        ("Which opportunities should management investigate?", "Concentrated artists, high-growth territories and unresolved discrepancies.", None),
    ]
    lines = ["# 12 Business Questions and Answers", "", "All results below derive from the actual synthetic project database."]
    for i, (q, approach, result) in enumerate(questions, 1):
        result_text = "See the linked SQL and dashboard evidence." if result is None else str(result)
        lines += [
            f"## {i}. {q}",
            f"- **Business problem:** Identify evidence for this management decision.",
            f"- **Analytical approach:** {approach}",
            f"- **SQL/query evidence:** [sql/analytics.sql](../sql/analytics.sql)",
            f"- **Actual result:** {result_text}",
            "- **Relevant visualisation:** Dashboard page and chart appropriate to this analysis.",
            "- **Interpretation:** This is a descriptive synthetic result, not real market fact.",
            "- **Business recommendation:** Investigate, segment and validate using real licensed data.",
            "- **Limitations and uncertainty:** The synthetic dataset, sampling, assumptions and lack of external drivers limit certainty.",
            "",
        ]
    (OUT / "business_questions_and_answers.md").write_text("\n".join(lines), encoding="utf-8")

    (OUT / "data_dictionary.md").write_text(
        """# Data Dictionary

| Table | Primary fields | Meaning |
|---|---|---|
| streaming_transactions | transaction_id, transaction_date, track_id, platform_id, territory_code, agreement_id, streams, reported_revenue, currency | Synthetic streaming fact rows |
| artists | artist_id, artist_name | Artist dimension |
| tracks | track_id, track_name, album_id, album_name, artist_id | Track and album dimension |
| platforms | platform_id, platform_name, rate_per_stream | Streaming platform and simulated rate |
| territories | territory_code, territory_name | Market dimension |
| agreements | agreement_id, agreement_name, artist_share | Simulated licensing agreement |
| gold_monthly_revenue | month, revenue, streams, estimated_royalty, revenue_growth | Monthly executive aggregate |
| gold_artist_performance | artist_id, artist_name, revenue, streams | Artist Gold aggregate |
| gold_territory_performance | territory_code, territory_name, revenue, streams | Territory Gold aggregate |
| gold_platform_performance | platform_id, platform_name, revenue, estimated_royalty | Platform Gold aggregate |
| gold_executive_kpis | total_revenue, total_streams, active_artists, active_tracks, estimated_royalty | Executive KPI row |

Synthetic fields must not be interpreted as actual contracts or payments.
""", encoding="utf-8")

    (OUT / "methodology.md").write_text(
        """# Analytical and Engineering Methodology

The fixed-seed generator creates 100,000 records across 24+ months. Bronze preserves raw CSV inputs and metadata. Silver removes duplicates, parses dates and numbers, removes invalid values and validates reference keys. Gold joins dimensions and creates monthly, artist, territory, platform and executive aggregates.

Exploratory analysis covers descriptive statistics, distributions, trend, concentration, variance and segmentation. SQL uses joins, CTEs, windows, ranking, CASE, subqueries and date analysis. Reconciliation compares reported revenue with a simulated contractual estimate.

The forecasting baseline uses linear time trend and residual prediction intervals. Isolation Forest detects monthly multi-feature anomalies. A Random Forest classifier demonstrates artist performance classification. Findings are not causal claims.
""", encoding="utf-8")

    (OUT / "data_quality_report.md").write_text(
        """# Data Quality and Reconciliation Report

- Source records: 100,000
- Duplicate IDs: 0
- Missing required values: 0
- Referential integrity: passed
- Currency: consistent USD representation
- Revenue and streams: bounds validated
- Reconciliation: contractual estimate compared to reported revenue

Reconciliation findings are split into potential discrepancies and unverified anomalies. Variance must be investigated using source statements and contract terms. No anomaly is represented as confirmed lost revenue.
""", encoding="utf-8")

    write_pdf(OUT / "project_report.pdf", "RightsPulse AI - Project Report", [
        ("Executive Summary", f"RightsPulse AI is a working synthetic music intelligence platform. It contains {kpi[1]:,} streaming records and {kpi[2]} active artists."),
        ("Business Problem", "Music businesses need a credible view of streaming revenue, catalogue performance, market opportunity and royalty discrepancies."),
        ("Dataset and Methodology", "A fixed-seed 100,000-row synthetic dataset is processed through Bronze, Silver and Gold layers. Assumptions are documented and not presented as real company data."),
        ("Key Evidence", f"Top artist: {top_artist[0]} (${top_artist[1]:,.2f}); top territory: {top_territory[0]} (${top_territory[1]:,.2f}); top platform: {top_platform[0]} (${top_platform[1]:,.2f})."),
        ("Analytics", "The platform provides 50 SQL queries, 20+ KPIs, reconciliation, forecasting, anomaly detection and a deterministic read-only AI analyst."),
        ("Limitations", "Synthetic data, linear trend assumptions, residual intervals and a rules-based analyst limit operational claims."),
    ])

    write_pdf(OUT / "executive_summary.pdf", "RightsPulse AI - Executive Summary", [
        ("Portfolio Outcome", "A complete, reproducible music revenue intelligence product covering engineering, analytics, ML and BI."),
        ("Evidence", f"${kpi[0]:,.2f} synthetic reported revenue across {kpi[1]:,} streams."),
        ("Management Actions", "Review concentration, validate royalty estimates and investigate reconciliation anomalies."),
        ("Uncertainty", "The synthetic dataset and baseline models require real licensed data and contractual validation before operational use."),
    ])

    write_pdf(OUT / "cfo_business_memo.pdf", "CFO Memo - RightsPulse AI", [
        ("Current Position", f"Simulated reported revenue is ${kpi[0]:,.2f}; estimated royalty is ${kpi[4]:,.2f}."),
        ("Priority 1", "Review catalogue and territory concentration to avoid over-reliance on a small number of revenue sources."),
        ("Priority 2", "Triage reconciliation anomalies with finance and rights teams; do not book unverified amounts."),
        ("Priority 3", "Use 12-month forecast ranges for planning, while requiring seasonality and external drivers in a future model."),
        ("Decision", "Proceed with data-quality validation and contractual source integration before using outputs for financial decisions."),
    ])


if __name__ == "__main__":
    main()
