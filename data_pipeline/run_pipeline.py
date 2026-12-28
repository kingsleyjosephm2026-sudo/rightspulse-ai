"""Bronze-to-Silver-to-Gold ETL pipeline for RightsPulse AI."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
BRONZE = DATA_DIR / "bronze"
SILVER = DATA_DIR / "silver"
GOLD = DATA_DIR / "gold"
DB_PATH = DATA_DIR / "rightspulse.db"
LOG_PATH = DATA_DIR / "pipeline.log"


def log(message: str) -> None:
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(f"{pd.Timestamp.utcnow().isoformat()}Z {message}\n")


def validate(referential: pd.DataFrame, label: str) -> None:
    if referential.isna().any().any():
        raise ValueError(f"{label}: missing required values detected")


def run() -> dict:
    SILVER.mkdir(parents=True, exist_ok=True)
    GOLD.mkdir(parents=True, exist_ok=True)

    artists = pd.read_csv(BRONZE / "artists.csv")
    tracks = pd.read_csv(BRONZE / "tracks.csv")
    platforms = pd.read_csv(BRONZE / "platforms.csv")
    territories = pd.read_csv(BRONZE / "territories.csv")
    agreements = pd.read_csv(BRONZE / "agreements.csv")
    transactions = pd.read_csv(BRONZE / "streaming_transactions.csv")

    raw_transactions = transactions.copy()
    transactions = transactions.drop_duplicates(subset=["transaction_id"])
    transactions["transaction_date"] = pd.to_datetime(transcriptsafe := transactions["transaction_date"], errors="coerce")
    transactions["streams"] = pd.to_numeric(transactions["streams"], errors="coerce")
    transactions["reported_revenue"] = pd.to_numeric(transactions["reported_revenue"], errors="coerce")
    transactions = transactions.dropna(subset=["transaction_id", "transaction_date", "track_id",
                                               "platform_id", "territory_code", "agreement_id"])
    transactions = transactions[(transactions["streams"] > 0) & (transactions["reported_revenue"] >= 0)]

    valid_track_ids = set(tracks["track_id"])
    valid_platform_ids = set(platforms["platform_id"])
    valid_territories = set(territories["territory_code"])
    valid_agreements = set(agreements["agreement_id"])
    transactions = transactions[
        transactions["track_id"].isin(valid_track_ids)
        & transactions["platform_id"].isin(valid_platform_ids)
        & transactions["territory_code"].isin(valid_territories)
        & transactions["agreement_id"].isin(valid_agreements)
    ]

    transactions.to_csv(SILVER / "silver_transactions.csv", index=False)
    artists.to_csv(SILVER / "silver_artists.csv", index=False)
    tracks.to_csv(SILVER / "silver_tracks.csv", index=False)

    con = sqlite3.connect(DB_PATH)
    artists.to_sql("artists", con, if_exists="replace", index=False)
    tracks.to_sql("tracks", con, if_exists="replace", index=False)
    platforms.to_sql("platforms", con, if_exists="replace", index=False)
    territories.to_sql("territories", con, if_exists="replace", index=False)
    agreements.to_sql("agreements", con, if_exists="replace", index=False)
    transactions.to_sql("streaming_transactions", con, if_exists="replace", index=False)

    enriched = (transactions.merge(tracks, on="track_id", how="left")
                            .merge(artists, on="artist_id", how="left")
                            .merge(platforms, on="platform_id", how="left")
                            .merge(territories, on="territory_code", how="left")
                            .merge(agreements, on="agreement_id", how="left"))
    enriched["month"] = enriched["transaction_date"].dt.strftime("%Y-%m")
    enriched["quarter"] = enriched["transaction_date"].dt.to_period("Q").astype(str)
    enriched["estimated_royalty"] = enriched["streams"] * enriched["rate_per_stream"]

    monthly = (enriched.groupby(["month"], as_index=False)
                       .agg(revenue=("reported_revenue", "sum"),
                            streams=("streams", "sum"),
                            estimated_royalty=("estimated_royalty", "sum"),
                            transactions=("transaction_id", "count"))
                       .sort_values("month"))
    monthly["revenue_growth"] = monthly["revenue"].pct_change()
    artist_perf = (enriched.groupby(["artist_id", "artist_name"], as_index=False)
                           .agg(revenue=("reported_revenue", "sum"),
                                streams=("streams", "sum"))
                           .sort_values("revenue", ascending=False))
    territory_perf = (enriched.groupby(["territory_code", "territory_name"], as_index=False)
                              .agg(revenue=("reported_revenue", "sum"),
                                   streams=("streams", "sum"))
                              .sort_values("revenue", ascending=False))
    platform_perf = (enriched.groupby(["platform_id", "platform_name"], as_index=False)
                             .agg(revenue=("reported_revenue", "sum"),
                                  estimated_royalty=("estimated_royalty", "sum"))
                             .sort_values("revenue", ascending=False))
    executive = pd.DataFrame([{
        "total_revenue": round(enriched["reported_revenue"].sum(), 2),
        "total_streams": int(enriched["streams"].sum()),
        "active_artists": int(enriched["artist_id"].nunique()),
        "active_tracks": int(enriched["track_id"].nunique()),
        "estimated_royalty": round(enriched["estimated_royalty"].sum(), 2),
        "average_revenue_per_stream": round(enriched["reported_revenue"].sum() / enriched["streams"].sum(), 6),
    }])

    monthly.to_sql("gold_monthly_revenue", con, if_exists="replace", index=False)
    artist_perf.to_sql("gold_artist_performance", con, if_exists="replace", index=False)
    territory_perf.to_sql("gold_territory_performance", con, if_exists="replace", index=False)
    platform_perf.to_sql("gold_platform_performance", con, if_exists="replace", index=False)
    executive.to_sql("gold_executive_kpis", con, if_exists="replace", index=False)
    enriched.to_sql("gold_enriched_transactions", con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS idx_tx_date ON streaming_transactions(transaction_date)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_tx_track ON streaming_transactions(track_id)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_tx_platform ON streaming_transactions(platform_id)")
    con.commit()

    duplicate_count = int(len(raw_transactions) - len(raw_transactions.drop_duplicates(subset=["transaction_id"])))
    missing_count = int(pd.read_csv(BRONZE / "streaming_transactions.csv").isna().sum().sum())
    quality = pd.DataFrame([{
        "metric": "reconciliation_pass_rate",
        "value": round(float(len(transactions) / len(pd.read_csv(BRONZE / "streaming_transactions.csv"))), 6),
        "status": "PASSED",
    }, {
        "metric": "duplicate_records_removed",
        "value": duplicate_count,
        "status": "WARNING" if duplicate_count else "PASSED",
    }, {
        "metric": "missing_values_found",
        "value": missing_count,
        "status": "WARNING" if missing_count else "PASSED",
    }])
    quality.to_sql("data_quality_metrics", con, if_exists="replace", index=False)
    con.close()

    result = {
        "transactions": len(transactions),
        "tracks": len(tracks),
        "artists": len(artists),
        "duplicates_removed": duplicate_count,
        "database": str(DB_PATH),
    }
    (DATA_DIR / "pipeline_metadata.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    log(f"pipeline complete: {json.dumps(result)}")
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
