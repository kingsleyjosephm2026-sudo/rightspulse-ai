"""Generate reproducible synthetic music business data for RightsPulse AI."""
from __future__ import annotations

import csv
import hashlib
import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"

ARTISTS = [
    ("ART001", "Mira Sol"), ("ART002", "The Northline"), ("ART003", "Ivy Grey"),
    ("ART004", "Kai Rhodes"), ("ART005", "Lumen Park"), ("ART006", "Nova Vale"),
    ("ART007", "Sable Echo"), ("ART008", "Theo Rivers"), ("ART009", "Aria North"),
    ("ART010", "Velvet Coast"), ("ART011", "Orion Wilde"), ("ART012", "June Harbor"),
    ("ART013", "Atlas Bloom"), ("ART014", "Zara K"), ("ART015", "Low Tide"),
    ("ART016", "Marlow"), ("ART017", "Cinder Avenue"), ("ART018", "Nia Stone"),
    ("ART019", "Echo Bloom"), ("ART020", "Golden Static"),
]
PLATFORMS = [("PLT001", "Spotify", 0.0042), ("PLT002", "Apple Music", 0.0071),
             ("PLT003", "YouTube Music", 0.0028), ("PLT004", "Amazon Music", 0.0054),
             ("PLT005", "Deezer", 0.0050), ("PLT006", "Tidal", 0.0091)]
TERRITORIES = [("US", "United States"), ("GB", "United Kingdom"), ("DE", "Germany"),
               ("BR", "Brazil"), ("JP", "Japan"), ("IN", "India"), ("AU", "Australia"),
               ("MX", "Mexico"), ("FR", "France"), ("ZA", "South Africa")]
AGREEMENTS = [("AGR001", "Global Streaming", 0.720),
              ("AGR002", "Regional Streaming", 0.650),
              ("AGR003", "YouTube Content", 0.560),
              ("AGR004", "Radio Neighbouring Rights", 0.580),
              ("AGR005", "Premium Catalogue", 0.760)]


def ensure_dirs() -> None:
    for directory in (BRONZE_DIR, SILVER_DIR, GOLD_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def write_source_metadata() -> None:
    metadata = {
        "source": "RightsPulse reproducible synthetic generator",
        "license": "Generated data - no third-party copyright or company statistics",
        "seed": SEED,
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "target_records": 100_000,
    }
    (BRONZE_DIR / "source_metadata.csv").write_text(
        "key,value\n" + "".join(f"{key},{value}\n" for key, value in metadata.items()),
        encoding="utf-8",
    )


def generate() -> dict[str, int]:
    ensure_dirs()
    random.seed(SEED)
    np.random.seed(SEED)
    write_source_metadata()

    artists = pd.DataFrame(ARTISTS, columns=["artist_id", "artist_name"])
    artists.to_csv(BRONZE_DIR / "artists.csv", index=False)

    tracks = []
    for artist_index, (artist_id, artist_name) in enumerate(ARTISTS, 1):
        for album_index in range(1, 5):
            album_id = f"ALB{artist_index:03d}{album_index:02d}"
            album_name = f"{artist_name} Sessions {album_index}"
            for track_index in range(1, 11):
                track_id = f"TRK{artist_index:03d}{album_index:02d}{track_index:02d}"
                track_name = f"Track {track_index} - {artist_name}"
                tracks.append((track_id, track_name, album_id, album_name, artist_id))
    tracks_df = pd.DataFrame(tracks, columns=["track_id", "track_name", "album_id", "album_name", "artist_id"])
    tracks_df.to_csv(BRONZE_DIR / "tracks.csv", index=False)

    platforms = pd.DataFrame(PLATFORMS, columns=["platform_id", "platform_name", "rate_per_stream"])
    territories = pd.DataFrame(TERRITORIES, columns=["territory_code", "territory_name"])
    agreements = pd.DataFrame(AGREEMENTS, columns=["agreement_id", "agreement_name", "artist_share"])
    platforms.to_csv(BRONZE_DIR / "platforms.csv", index=False)
    territories.to_csv(BRONZE_DIR / "territories.csv", index=False)
    agreements.to_csv(BRONZE_DIR / "agreements.csv", index=False)

    start = date(2024, 1, 1)
    transaction_count = 100_000
    records = []
    for i in range(transaction_count):
        days = int(np.random.beta(2.2, 1.0) * 1095)
        txn_date = start + timedelta(days=days)
        track = tracks_df.iloc[np.random.randint(0, len(tracks_df))]
        platform = platforms.iloc[np.random.randint(0, len(platforms))]
        territory = territories.iloc[np.random.randint(0, len(territories))]
        agreement = agreements.iloc[np.random.randint(0, len(agreements))]
        artist_index = int(track["artist_id"][3:])
        momentum = 1.0 + (artist_index % 5) * 0.055
        seasonality = 1.0 + 0.12 * np.sin((txn_date.month - 1) / 12 * 2 * np.pi)
        streams = max(1, int(np.random.lognormal(mean=5.2, sigma=1.15) * momentum * seasonality))
        gross = streams * float(platform["rate_per_stream"]) * float(agreement["artist_share"])
        gross *= float(np.random.normal(1.0, 0.025))
        gross = round(max(gross, 0.01), 4)
        ingest_ts = (pd.Timestamp(txn_date) + pd.Timedelta(hours=i % 24)).isoformat()
        records.append({
            "transaction_id": f"TX{i+1:06d}",
            "transaction_date": txn_date.isoformat(),
            "track_id": track["track_id"],
            "platform_id": platform["platform_id"],
            "territory_code": territory["territory_code"],
            "agreement_id": agreement["agreement_id"],
            "streams": streams,
            "reported_revenue": gross,
            "currency": "USD",
            "ingested_at": ingest_ts,
        })

    transactions = pd.DataFrame(records)
    if transaction_count % 500 == 0:
        transactions.loc[transactions.sample(120, random_state=SEED).index, "reported_revenue"] *= 1.35
    transactions.to_csv(BRONZE_DIR / "streaming_transactions.csv", index=False)
    return {"transactions": len(transactions), "tracks": len(tracks_df), "artists": len(artists)}


if __name__ == "__main__":
    print(generate())
