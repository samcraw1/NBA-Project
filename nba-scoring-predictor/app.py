"""Minimal Streamlit app: will a player score over 20 points?

Run from the nba-scoring-predictor folder:
    streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

REAL = Path("data/raw/player_games_real.csv")
SYNTHETIC = Path("data/synthetic/player_games_synthetic.csv")
FEATURES = ["avg_points", "avg_field_goal_attempts"]


@st.cache_resource   # train once, not on every click
def train_model():
    """Same data choice and 75/25 split as notebooks/02_model_training.ipynb; fit on the training part."""
    is_synthetic = not REAL.exists()
    df = pd.read_csv(SYNTHETIC if is_synthetic else REAL, dtype={"game_id": str})
    X, y = df[FEATURES], df["over_20_points"]
    if is_synthetic:
        X_train, _, y_train, _ = train_test_split(X, y, test_size=0.25, random_state=42)
    else:
        X_train, _, y_train, _ = train_test_split(X, y, test_size=0.25, shuffle=False)
    return LogisticRegression().fit(X_train, y_train), is_synthetic, len(X_train)


st.title("NBA Player Scoring Predictor")
st.write("Will a player score **more than 20 points** in their next game? A logistic regression on two inputs.")

if not REAL.exists() and not SYNTHETIC.exists():
    st.error("No dataset found. Run `python src/generate_data.py` (synthetic) "
             "or `python src/build_real_dataset.py` (real) first.")
    st.stop()

model, is_synthetic, n_train = train_model()

if is_synthetic:
    st.warning(f"Trained on SYNTHETIC (made-up) data, {n_train} rows. "
               "These probabilities do not describe real NBA players.")
else:
    st.success(f"Trained on REAL 2025-26 NBA player-games, {n_train} rows.")

avg_points = st.number_input("Average points (earlier games)", min_value=0.0, max_value=50.0, value=15.0, step=0.5)
avg_fga = st.number_input("Average field goal attempts (earlier games)", min_value=0.0, max_value=40.0,
                          value=12.0, step=0.5)

player = pd.DataFrame([[avg_points, avg_fga]], columns=FEATURES)
p_under, p_over = model.predict_proba(player)[0]
category = "Over 20 points" if model.predict(player)[0] == 1 else "20 points or fewer"

st.subheader(f"Prediction: {category}")
col1, col2 = st.columns(2)
col1.metric("P(over 20 points)", f"{p_over:.1%}")
col2.metric("P(20 points or fewer)", f"{p_under:.1%}")
st.caption("Model-estimated probabilities. The prediction is 'over 20' when that probability is 50% or more.")
