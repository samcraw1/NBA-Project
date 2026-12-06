"""SageMaker inference handlers for the score-20 logistic regression model.

Requests are JSON objects with prior five-game average points and minutes, for example:
{"prior_5_game_avg_pts": 18.2, "prior_5_game_avg_min": 31.5}
"""
import json
from pathlib import Path

import numpy as np
import joblib


def model_fn(model_dir):
    """Load the scikit-learn model artifact placed in SageMaker's model directory."""
    return joblib.load(Path(model_dir) / "model.joblib")


def input_fn(request_body, content_type):
    """Convert an application/json request into the model's two-column input array."""
    if content_type != "application/json":
        raise ValueError(f"Unsupported content type: {content_type}")

    payload = json.loads(request_body)
    features = [
        float(payload["prior_5_game_avg_pts"]),
        float(payload["prior_5_game_avg_min"]),
    ]
    return np.array([features])


def predict_fn(input_data, model):
    """Return the estimated probability that the player scores 20 or more."""
    probability = float(model.predict_proba(input_data)[0, 1])
    return {"probability": probability, "label": "pts >= 20"}


def output_fn(prediction, accept):
    """Serialize the prediction response as JSON."""
    if accept != "application/json":
        raise ValueError(f"Unsupported accept type: {accept}")
    return json.dumps(prediction), "application/json"
