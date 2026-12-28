# Data Dictionary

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
