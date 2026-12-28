import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
import joblib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def test_database_has_expected_rows():
    con = sqlite3.connect(ROOT / "data" / "rightspulse.db")
    count = con.execute("SELECT COUNT(*) FROM streaming_transactions").fetchone()[0]
    tables = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    con.close()
    assert count == 100000
    assert tables >= 12


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.parametrize("path", [
    "/api/kpis", "/api/monthly", "/api/artists", "/api/territories",
    "/api/platforms", "/api/albums", "/api/tracks", "/api/licensing",
    "/api/reconciliation", "/api/quality", "/api/forecast",
])
def test_api_endpoints(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.json()


def test_analyst_read_only_fallback(client):
    response = client.post("/api/analyst", json={"question": "Which artists have the highest revenue?"})
    assert response.status_code == 200
    body = response.json()
    assert len(body["data"]) == 10
    assert body["chart"] == "bar"


def test_analyst_requires_question(client):
    response = client.post("/api/analyst", json={"question": ""})
    assert response.status_code == 422


def test_sql_catalogue_has_50_queries():
    text = (ROOT / "sql" / "analytics.sql").read_text(encoding="utf-8")
    assert len([line for line in text.splitlines() if line.startswith("-- ") and
                any(char.isdigit() for char in line[3:6])]) >= 50


def test_model_artefacts_load():
    forecasting = joblib.load(ROOT / "models" / "forecasting" / "model" / "linear_forecaster.joblib")
    anomaly = joblib.load(ROOT / "models" / "anomaly_detection" / "model" / "isolation_forest.joblib")
    artist = joblib.load(ROOT / "models" / "artist_performance" / "model" / "artist_classifier.joblib")
    assert forecasting is not None
    assert anomaly is not None
    assert artist is not None
