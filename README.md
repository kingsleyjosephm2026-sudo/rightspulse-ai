# RightsPulse AI

**AI-Powered Music Revenue, Royalty Analytics and Business Intelligence Platform**

> Turning Music Data into Business Intelligence.

RightsPulse AI is a reproducible full-stack analytics product for music streaming revenue, catalogue performance, market opportunity, royalty reconciliation and revenue forecasting. It uses a 100,000-row documented synthetic dataset and does not represent these records as real music-company financial data.

## Key Features
- Executive, revenue, artist, market, royalty, forecast, AI analyst and data-quality dashboards
- Bronze/Silver/Gold pipeline with 100,000 transaction records
- SQLite operational database, FastAPI read-only analytics API
- 50 documented SQL analytical queries
- 12-question evidence-backed business analysis
- Linear forecasting, Isolation Forest anomalies and artist performance classifier
- Saved, loadable model `.joblib` artefacts
- Deterministic AI analyst with approved-table query execution and no credential requirement
- Royalty reconciliation with severity and investigation classification
- Docker and Render deployment configuration

## Architecture
`Synthetic sources -> Bronze -> Silver cleaning -> Gold SQLite tables -> FastAPI -> Interactive dashboard`

| Area | Technology |
|---|---|
| Backend | Python, FastAPI |
| Data | Pandas, NumPy, SQLite |
| ML | Scikit-learn, Joblib |
| Frontend | HTML, CSS, JavaScript |
| Packaging | Docker, Docker Compose |
| Deployment | Render or any Docker/Python host |

## Quick Start
```powershell
cd "C:\project\RIGHT PULSE AI"
py -m pip install -r requirements.txt
py data_pipeline/generate_data.py
py data_pipeline/run_pipeline.py
py models/train_all.py
py -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

API documentation: `http://127.0.0.1:8000/docs`.

## Data and Reproducibility
The generator uses a fixed seed (`2026`) and creates:
- 100,000 streaming transactions
- 20 artists
- 800 tracks
- 6 platforms
- 10 territories
- 5 licensing agreements
- 36 monthly periods

See [submission/data_dictionary.md](submission/data_dictionary.md) and [submission/methodology.md](submission/methodology.md).

## SQL and Analysis
- [SQL catalogue](sql/analytics.sql)
- [Business questions](submission/business_questions_and_answers.md)
- [Analytical findings](submission/analytical_findings.md)
- [Data-quality report](submission/data_quality_report.md)
- [KPI catalogue](submission/kpi_catalogue.md)
- [EDA notebook](notebooks/rights_pulse_eda.ipynb)

## Models
Actual trained artefacts are committed under [models/](models/):
- `forecasting/model/linear_forecaster.joblib`
- `anomaly_detection/model/isolation_forest.joblib`
- `artist_performance/model/artist_classifier.joblib`

Train again:
```powershell
py models/train_all.py
```

Inference:
```python
from models.forecasting.predict import predict
print(predict([36, 37, 38]))
```

## Tests
```powershell
py -m pytest -q
```

## Docker
```powershell
docker compose up --build
```

## Deployment
Render configuration is included in `render.yaml`. No live deployment is claimed until the URL is verified.

## Demo
See [submission/demo_script.md](submission/demo_script.md), [submission/demo_storyboard.md](submission/demo_storyboard.md), and the public video URL placeholder in [submission/IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md).

## Known Limitations
- Data is synthetic and contract estimates are simulations.
- The forecast is a linear baseline, not a production causal model.
- No external LLM is used unless credentials are configured.
- The frontend is framework-light by design for one-command local deployment.
- No public GitHub or live URL should be considered published until authentication and verification complete.
