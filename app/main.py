from __future__ import annotations

import sqlite3
import json
import math
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "rightspulse.db"

app = FastAPI(
    title="RightsPulse AI",
    description="AI-powered music revenue, royalty analytics and business intelligence",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def db() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise HTTPException(status_code=503, detail="Database not initialized. Run the data pipeline.")
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def read_table(table: str) -> list[dict]:
    allowed = {
        "artists", "tracks", "platforms", "territories", "agreements",
        "streaming_transactions", "gold_monthly_revenue",
        "gold_artist_performance", "gold_territory_performance",
        "gold_platform_performance", "gold_executive_kpis",
        "gold_enriched_transactions", "data_quality_metrics",
    }
    if table not in allowed:
        raise HTTPException(status_code=400, detail="Table is not approved")
    with db() as con:
        return [dict(row) for row in con.execute(f'SELECT * FROM "{table}"')]


@app.get("/api/health")
def health():
    if not DB_PATH.exists():
        return {"status": "not_initialized", "database": False}
    with db() as con:
        tables = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    return {"status": "healthy", "database": True, "tables": tables}


@app.get("/api/kpis")
def kpis():
    with db() as con:
        kpis = dict(con.execute("SELECT * FROM gold_executive_kpis").fetchone())
        latest = dict(con.execute(
            "SELECT month,revenue,revenue_growth,streams FROM gold_monthly_revenue "
            "ORDER BY month DESC LIMIT 1"
        ).fetchone())
    kpis["latest_month"] = latest["month"]
    kpis["latest_month_revenue"] = latest["revenue"]
    kpis["latest_month_growth"] = latest["revenue_growth"]
    return kpis


@app.get("/api/monthly")
def monthly():
    return read_table("gold_monthly_revenue")


@app.get("/api/artists")
def artists(limit: int = Query(default=20, ge=1, le=100)):
    with db() as con:
        rows = con.execute(
            "SELECT * FROM gold_artist_performance ORDER BY revenue DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/territories")
def territories():
    return read_table("gold_territory_performance")


@app.get("/api/platforms")
def platforms():
    return read_table("gold_platform_performance")


@app.get("/api/albums")
def albums(limit: int = Query(default=20, ge=1, le=100)):
    with db() as con:
        rows = con.execute(
            "SELECT album_id, album_name, artist_name, "
            "SUM(reported_revenue) AS revenue, SUM(streams) AS streams "
            "FROM gold_enriched_transactions "
            "GROUP BY album_id, album_name, artist_name "
            "ORDER BY revenue DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/tracks")
def tracks(limit: int = Query(default=20, ge=1, le=100)):
    with db() as con:
        rows = con.execute(
            "SELECT track_id, track_name, artist_name, "
            "SUM(reported_revenue) AS revenue, SUM(streams) AS streams "
            "FROM gold_enriched_transactions "
            "GROUP BY track_id, track_name, artist_name "
            "ORDER BY revenue DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/licensing")
def licensing():
    with db() as con:
        rows = con.execute(
            "SELECT agreement_id, agreement_name, artist_share, "
            "SUM(reported_revenue) AS reported_revenue, "
            "SUM(estimated_royalty) AS estimated_royalty "
            "FROM gold_enriched_transactions "
            "GROUP BY agreement_id, agreement_name, artist_share "
            "ORDER BY estimated_royalty DESC"
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/filters")
def filters():
    with db() as con:
        return {
            "artists": [dict(r) for r in con.execute("SELECT artist_id,artist_name FROM artists ORDER BY artist_name")],
            "albums": [dict(r) for r in con.execute(
                "SELECT DISTINCT album_id,album_name FROM tracks ORDER BY album_name"
            )],
            "tracks": [dict(r) for r in con.execute(
                "SELECT track_id,track_name FROM tracks ORDER BY track_name"
            )],
            "platforms": [dict(r) for r in con.execute("SELECT platform_id,platform_name FROM platforms")],
            "territories": [dict(r) for r in con.execute("SELECT territory_code,territory_name FROM territories")],
            "agreements": [dict(r) for r in con.execute("SELECT agreement_id,agreement_name FROM agreements")],
            "date_range": dict(con.execute(
                "SELECT MIN(transaction_date) AS start_date, MAX(transaction_date) AS end_date "
                "FROM streaming_transactions"
            ).fetchone()),
        }


@app.get("/api/reconciliation")
def reconciliation():
    with db() as con:
        rows = con.execute(
            "SELECT transaction_id, reported_revenue, estimated_royalty, "
            "reported_revenue-estimated_royalty AS contract_variance "
            "FROM gold_enriched_transactions "
            "WHERE ABS((reported_revenue-estimated_royalty) / "
            "MAX(estimated_royalty,0.01)) > 0.20 "
            "ORDER BY (reported_revenue-estimated_royalty) / "
            "MAX(estimated_royalty,0.01) DESC LIMIT 100"
        ).fetchall()
        total = con.execute("SELECT COUNT(*) FROM gold_enriched_transactions").fetchone()[0]
    anomalies = []
    for row in rows:
        item = dict(row)
        item["variance_ratio"] = item["contract_variance"] / max(item["estimated_royalty"], 0.01)
        absolute_ratio = abs(item["variance_ratio"])
        item["severity"] = "high" if absolute_ratio > 0.50 else "medium" if absolute_ratio > 0.35 else "low"
        item["classification"] = (
            "Potential discrepancy" if absolute_ratio > 0.35 else "Unverified anomaly"
        )
        anomalies.append(item)
    records = anomalies[:50]
    return {
        "summary": {
            "transactions_reviewed": total,
            "potential_anomalies": len(anomalies),
            "high_severity": sum(item["severity"] == "high" for item in anomalies),
            "medium_severity": sum(item["severity"] == "medium" for item in anomalies),
            "low_severity": sum(item["severity"] == "low" for item in anomalies),
        },
        "items": records,
    }


@app.get("/api/quality")
def quality():
    return read_table("data_quality_metrics")


@app.get("/api/forecast")
def forecast(horizon: int = Query(default=12, ge=3, le=24)):
    rows = read_table("gold_monthly_revenue")
    values = [float(row["revenue"]) for row in rows]
    count = len(values)
    mean_x = (count - 1) / 2
    mean_y = sum(values) / count
    denominator = sum((index - mean_x) ** 2 for index in range(count))
    coefficient = sum((index - mean_x) * (value - mean_y)
                      for index, value in enumerate(values)) / denominator
    intercept = mean_y - coefficient * mean_x
    model_path = ROOT / "models" / "forecasting" / "model_metadata.json"
    if model_path.exists():
        model_metadata = json.loads(model_path.read_text(encoding="utf-8"))
        coefficient = float(model_metadata["coefficient"])
        intercept = float(model_metadata["intercept"])
    fitted = [intercept + coefficient * index for index in range(count)]
    residuals = [value - prediction for value, prediction in zip(values, fitted)]
    mae = sum(abs(value) for value in residuals) / count
    rmse = math.sqrt(sum(value ** 2 for value in residuals) / count)
    mape = sum(abs(residual / max(value, 1))
               for value, residual in zip(values, residuals)) / count * 100
    residual_std = math.sqrt(sum(value ** 2 for value in residuals) / max(count - 1, 1))

    last_year, last_month_num = map(int, rows[-1]["month"].split("-"))
    forecast_rows = []
    for i in range(1, horizon + 1):
        month_num = last_month_num + i
        year = last_year + (month_num - 1) // 12
        month_num = (month_num - 1) % 12 + 1
        month = f"{year:04d}-{month_num:02d}"
        point = max(intercept + coefficient * (count - 1 + i), 0)
        forecast_rows.append({
            "month": month,
            "predicted_revenue": round(point, 2),
            "lower_bound": round(max(point - 1.96 * residual_std, 0), 2),
            "upper_bound": round(point + 1.96 * residual_std, 2),
        })

    actual_rows = [
        {"month": row["month"], "actual_revenue": round(float(row["revenue"]), 2),
         "fitted_revenue": round(fitted[i], 2)}
        for i, row in enumerate(rows)
    ]
    return {
        "model": "Linear trend baseline",
        "metrics": {"mae": round(mae, 2), "rmse": rmse, "mape_percent": round(mape, 2)},
        "actual": actual_rows,
        "forecast": forecast_rows,
        "limitations": [
            "Baseline model assumes a linear trend and does not model seasonality.",
            "Prediction intervals use residual standard deviation and are not causal forecasts.",
            "Synthetic data: results must not be interpreted as actual company performance.",
        ],
    }


@app.get("/api/anomalies")
def anomalies():
    rows = read_table("gold_monthly_revenue")
    revenues = [float(row["revenue"]) for row in rows]
    mean = sum(revenues) / len(revenues)
    std = math.sqrt(sum((value - mean) ** 2 for value in revenues) / len(revenues))
    if std == 0:
        return []
    return [
        {**row, "revenue_z": (float(row["revenue"]) - mean) / std}
        for row in rows
        if abs((float(row["revenue"]) - mean) / std) > 1.5
    ]


@app.post("/api/analyst")
def analyst(payload: dict):
    question = str(payload.get("question", "")).strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question is required")
    q = question.lower()
    with db() as con:
        if "artist" in q and ("top" in q or "highest" in q or "growth" in q):
            rows = con.execute(
                "SELECT artist_name,revenue,streams FROM gold_artist_performance "
                "ORDER BY revenue DESC LIMIT 10"
            ).fetchall()
            data = [dict(r) for r in rows]
            answer = "The highest-revenue artists are ranked below from the actual synthetic catalogue."
            chart = "bar"
        elif "album" in q:
            rows = con.execute(
                "SELECT album_name, SUM(reported_revenue) revenue "
                "FROM gold_enriched_transactions GROUP BY album_name "
                "ORDER BY revenue DESC LIMIT 10"
            ).fetchall()
            data = [dict(r) for r in rows]
            answer = "These albums have the highest reported revenue in the generated dataset."
            chart = "bar"
        elif "territory" in q or "market" in q:
            rows = con.execute(
                "SELECT territory_name,revenue,streams FROM gold_territory_performance "
                "ORDER BY revenue DESC LIMIT 10"
            ).fetchall()
            data = [dict(r) for r in rows]
            answer = "Territory revenue and streaming volume are shown from the actual transaction aggregate."
            chart = "bar"
        elif "platform" in q:
            rows = con.execute(
                "SELECT platform_name,revenue,estimated_royalty "
                "FROM gold_platform_performance ORDER BY revenue DESC"
            ).fetchall()
            data = [dict(r) for r in rows]
            answer = "Platform revenue and estimated royalty are compared using project aggregates."
            chart = "bar"
        elif "discrep" in q or "royalty" in q or "payment" in q:
            result = reconciliation()
            data = result["items"][:10]
            answer = (
                f"The reconciliation reviewed {result['summary']['transactions_reviewed']:,} transactions "
                f"and identified {result['summary']['potential_anomalies']} anomalies for investigation."
            )
            chart = "table"
        else:
            rows = con.execute(
                "SELECT month,revenue,streams FROM gold_monthly_revenue ORDER BY month"
            ).fetchall()
            data = [dict(r) for r in rows]
            answer = "Monthly revenue and streaming trends are shown. Ask about artists, albums, territories, platforms or discrepancies."
            chart = "line"
    return {
        "answer": answer,
        "data": data,
        "chart": chart,
        "limitations": ["Deterministic fallback; no external LLM credentials are required.",
                         "Results are evidence-backed by read-only SQLite queries.",
                         "Synthetic data and estimated royalty values are not real payments."],
        "suggested_questions": [
            "Which artists have the highest revenue?",
            "Show me the top 10 albums",
            "Which territory has the best opportunity?",
            "Compare platform revenue",
            "Explain the largest royalty discrepancies",
        ],
    }


app.mount("/static", StaticFiles(directory=str(ROOT / "app" / "static")), name="static")


@app.get("/")
def dashboard():
    return FileResponse(ROOT / "app" / "templates" / "index.html")
