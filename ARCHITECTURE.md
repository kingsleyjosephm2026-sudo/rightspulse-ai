# Architecture

```text
Synthetic CSV Sources
        |
        v
Bronze (immutable raw files)
        |
        v
Silver (cleaned, typed, referentially validated)
        |
        v
Gold (monthly, artist, territory, platform, executive tables)
        |
        v
SQLite + FastAPI read-only analytics
        |
        v
Interactive dashboard + AI analyst + trained model inference
```

The pipeline uses reproducible Python, Pandas and SQLite. PostgreSQL, Airflow and dbt configuration is documented for production extension, but SQLite is the complete local implementation to ensure reproducibility.
