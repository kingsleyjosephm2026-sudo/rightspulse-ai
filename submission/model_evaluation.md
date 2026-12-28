# Model Evaluation

| Model | Metric | Result |
|---|---:|---|
| Linear forecasting | MAE | See `models/forecasting/metrics.json` |
| Linear forecasting | RMSE | See `models/forecasting/metrics.json` |
| Linear forecasting | MAPE | See `models/forecasting/metrics.json` |
| Isolation Forest | Detected monthly anomalies | See `models/anomaly_detection/metrics.json` |
| Artist classifier | Training accuracy | See `models/artist_performance/metrics.json` |

The forecasting model is a linear baseline with a held-out 6-month backtest. It does not include seasonality or external causal drivers. Isolation Forest is a screening tool. The artist classifier is descriptive and should receive held-out validation before operational ranking.
