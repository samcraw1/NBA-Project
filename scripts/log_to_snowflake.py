"""Log the locally trained sklearn model into the Snowflake Model Registry.

Why: the model in models/model.joblib is trained on your machine. Logging it to the registry
stores it in Snowflake so SQL can call it:
    select NBA_PROJECT.RAW.SCORE_20_SKLEARN!PREDICT_PROBA(avg_pts, avg_min)

Needs snowflake-ml-python (separate venv, not in requirements.txt yet) and the saved
Snowflake connection profile in ~/.snowflake/connections.toml.

    SNOWFLAKE_CONNECTION_NAME=<profile name> python scripts/log_to_snowflake.py
"""
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from snowflake.ml.registry import Registry
from snowflake.snowpark import Session

ROOT = Path(__file__).resolve().parent.parent
CONNECTION = os.environ["SNOWFLAKE_CONNECTION_NAME"]   # profile name in ~/.snowflake/connections.toml (not stored in the repo)
DATABASE, SCHEMA, WAREHOUSE = "NBA_PROJECT", "RAW", "COMPUTE_WH"
MODEL_NAME, VERSION = "SCORE_20_SKLEARN", "V1"
# Column names Snowflake will use for the model's inputs (same order as training).
FEATURES = ["PRIOR_5_GAME_AVG_PTS", "PRIOR_5_GAME_AVG_MIN"]


def main():
    model = joblib.load(ROOT / "models" / "model.joblib")
    info = json.loads((ROOT / "models" / "score20.json").read_text())

    # A few example rows: the registry reads this to learn the input columns and their types.
    # We also reuse them to check that Snowflake gives the same answers as your machine.
    sample = pd.DataFrame(
        {"PRIOR_5_GAME_AVG_PTS": [5.0, 10.0, 15.0, 20.0, 25.0, 30.0],
         "PRIOR_5_GAME_AVG_MIN": [30.0] * 6}
    )
    local_p = model.predict_proba(sample.to_numpy())[:, 1]

    session = Session.builder.configs({
        "connection_name": CONNECTION,
        "database": DATABASE,
        "schema": SCHEMA,
        "warehouse": WAREHOUSE,
    }).create()
    try:
        registry = Registry(session=session, database_name=DATABASE, schema_name=SCHEMA)
        # A version name can only be logged once, so reuse it if it is already there (safe to rerun).
        try:
            mv = registry.get_model(MODEL_NAME).version(VERSION)
            print("already logged, reusing:", mv.fully_qualified_model_name, mv.version_name)
        except Exception:
            # Not there yet: log it.
            mv = registry.log_model(
                model,
                model_name=MODEL_NAME,
                version_name=VERSION,
                sample_input_data=sample,
                conda_dependencies=["scikit-learn==1.9.1"],
                # The warehouse runs its own Python; ask for one it supports (we are on 3.14 locally).
                python_version="3.12",
                target_platforms=["WAREHOUSE"],
                options={"relax_version": False},   # keep scikit-learn pinned to exactly 1.9.1
                comment=f"{info['version']} | label {info['label']} | metrics {json.dumps(info['metrics'])}",
            )
            print("logged:", mv.fully_qualified_model_name, mv.version_name)

        # Ask Snowflake to score the same rows, then compare with the local answers.
        out = mv.run(sample, function_name="predict_proba")
        print(out.to_string(index=False))
        # predict_proba returns one column per class: output_feature_0 = P(no 20+), output_feature_1 = P(20+).
        snowflake_p = out["output_feature_1"].to_numpy(dtype=float)
        diff = float(np.abs(snowflake_p - local_p).max())
        print(f"max |snowflake - local| = {diff:.2e}")
        assert diff < 1e-6, "Snowflake and local predictions disagree"
    finally:
        session.close()


if __name__ == "__main__":
    main()
