import joblib
import numpy as np
from pathlib import Path

MODEL = Path(__file__).parent / "model" / "artist_classifier.joblib"

def predict(revenue_stream_rows):
    model = joblib.load(MODEL)
    values = np.asarray(revenue_stream_rows)
    return model.predict(values).tolist()
