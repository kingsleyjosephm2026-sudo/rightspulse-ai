import joblib
import numpy as np
from pathlib import Path

MODEL = Path(__file__).parent / "model" / "linear_forecaster.joblib"

def predict(period_indexes):
    model = joblib.load(MODEL)
    values = np.asarray(period_indexes).reshape(-1, 1)
    return model.predict(values).tolist()
