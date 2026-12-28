# RightsPulse AI Model Card

## Purpose
Train models for monthly revenue forecasting, monthly anomaly screening and synthetic artist performance classification.

## Data
All models use generated project data. Data is synthetic and is not licensed or sourced from a real music company.

## Models
- Linear Regression monthly forecaster
- Isolation Forest monthly anomaly detector
- Random Forest artist performance classifier

## Evaluation
See `submission/model_evaluation.md` and `models/model_evaluation.json`.

## Limitations
- No causal inference
- No external macroeconomic or marketing features
- Synthetic contract assumptions
- Limited backtest months
- Human review is required for anomaly and reconciliation findings
