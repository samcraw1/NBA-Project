"""Train the "scores 20+ points" model locally and write SageMaker model artifacts.

The model uses prior five-game average points and minutes to estimate whether a player scores
at least 20 points in a game. Scikit-learn fits the logistic regression; the API reads its
intercept and coefficients from the JSON file.

Run from the project root (local Postgres, or RDS after `source scripts/rds_env.sh`):
    python scripts/train_score20.py
"""
import json
import os
from datetime import date
from pathlib import Path

import numpy as np
import psycopg
import joblib
from sklearn.linear_model import LogisticRegression

import matplotlib.pyplot as plt


OUT = Path(__file__).resolve().parent.parent / "models" / "score20.json"
THRESHOLD = 20

# Same feature as the Snowflake model: average points over the 5 games BEFORE this one
# (the window ends at "1 preceding", so the current game never leaks into its own feature).
QUERY = """
    with feats as (
        select g.game_date, pgs.pts,
               avg(pgs.pts) over w as prior_5_game_avg_pts,
               avg(pgs.min) over w as prior_5_game_avg_min,
               count(*)     over w as prior_games
        from player_game_stats as pgs
        inner join games as g on g.game_id = pgs.game_id
        where pgs.zero_minutes = false and pgs.pts is not null
        window w as (partition by pgs.player_id order by g.game_date, pgs.game_id
                     rows between 5 preceding and 1 preceding)
    )
    select game_date, prior_5_game_avg_pts, prior_5_game_avg_min, pts
    from feats
    where prior_games = 5
    order by game_date
"""


def auc(y, p):
    # Probability a random 20+ game gets a higher score than a random non-20 game (ties count half).
    order = np.argsort(p)
    ranks = np.empty(len(p))
    ranks[order] = np.arange(1, len(p) + 1)
    for v in np.unique(p):               # average the ranks of tied scores
        m = p == v
        ranks[m] = ranks[m].mean()
    pos = y == 1
    return (ranks[pos].sum() - pos.sum() * (pos.sum() + 1) / 2) / (pos.sum() * (~pos).sum())


def log_loss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def model_predict(x, model):
    return float(model.predict_proba(x)[0, 1])


def main():
    url = os.environ.get("DATABASE_URL") or "dbname=nba_project"
    with psycopg.connect(url) as conn:
        rows = conn.execute(QUERY).fetchall()
    dates = [r[0] for r in rows]
    x = np.array([[float(r[1]), float(r[2])] for r in rows])
    y = np.array([1.0 if r[3] >= THRESHOLD else 0.0 for r in rows])

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(x[:, 0], [r[3] for r in rows], alpha=0.4)
    ax.set_title("Past five-game average points vs. points scored")
    ax.set_xlabel("Average points in previous 5 games")
    ax.set_ylabel("Points scored in this game")
    plt.show()

    # Chronological split: train on the oldest 80%, test on the newest 20% (no peeking at the future).
    cut = int(len(x) * 0.8)
    model = LogisticRegression(max_iter=1000)
    model.fit(x[:cut], y[:cut])
    p_test = model.predict_proba(x[cut:])[:, 1]
    base_rate = float(y[:cut].mean())
    metrics = {
        "train_rows": cut,
        "test_rows": len(x) - cut,
        "test_from": str(dates[cut]),
        "test_auc": round(float(auc(y[cut:], p_test)), 4),
        "test_log_loss": round(log_loss(y[cut:], p_test), 4),
        "baseline_log_loss": round(log_loss(y[cut:], np.full(len(p_test), base_rate)), 4),
        "test_accuracy_at_0.5": round(float(((p_test >= 0.5) == (y[cut:] == 1)).mean()), 4),
    }

    # Refit on all rows for the saved model; keep metrics from the held-out newest games.
    model.fit(x, y)
    OUT.parent.mkdir(exist_ok=True)
    joblib.dump(model, OUT.with_name("model.joblib"))
    final_model = {
        "name": "score_20",
        "version": f"logreg-{date.today().isoformat()}",
        "features": ["prior_5_game_avg_pts", "prior_5_game_avg_min"],
        "label": f"pts >= {THRESHOLD}",
        "intercept": float(model.intercept_[0]),
        "coefs": [float(value) for value in model.coef_[0]],
        "rows": len(x),
        "newest_game": str(dates[-1]),
        "metrics": metrics,
    }
    OUT.write_text(json.dumps(final_model, indent=2) + "\n")
    print(json.dumps(final_model, indent=2))
    for avg in (5, 10, 15, 20, 25, 30):
        clues = np.array([[avg, 30]])    # one row: avg points, 30 avg minutes
        probability = model_predict(clues, model)
        print(f"prior avg {avg:>2} pts, 30 min -> P(20+) = {probability:.3f}")


if __name__ == "__main__":
    main()
