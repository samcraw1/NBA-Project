"""Train the "scores 20+ points" model locally and write models/score20.json.

One feature (prior_5_game_avg_pts), one label (pts >= 20), so a logistic regression is just
two numbers: intercept and slope. The API loads them and does the math, with no ML library.

Run from the project root (local Postgres, or RDS after `source scripts/rds_env.sh`):
    python scripts/train_score20.py
"""
import json
import os
from datetime import date
from pathlib import Path

import numpy as np
import psycopg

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


def fit_logistic(x, y, steps=50):
    """Newton's method (IRLS) for p = 1 / (1 + exp(-(b0 + b1 * x)))."""
    X = np.column_stack([np.ones(len(x)), x])
    weights = np.zeros(X.shape[1])
    for _ in range(steps):
        p = 1 / (1 + np.exp(-X @ weights))
        grad = X.T @ (y - p)
        hess = X.T @ (X * (p * (1 - p))[:, None]) + 1e-9 * np.eye(X.shape[1])
        step = np.linalg.solve(hess, grad)
        weights += step
        if np.abs(step).max() < 1e-10:
            break
    return weights


def predict(weights, x):
    intercept = weights[0]
    pts_weight = weights[1]
    min_weight = weights[2]

    avg_pts = x[:, 0]      # first column of x
    avg_min = x[:, 1]      # second column of x

    z = intercept + pts_weight * avg_pts + min_weight * avg_min
    chance = 1 / (1 + np.exp(-z))
    return chance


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


def main():
    url = os.environ.get("DATABASE_URL") or "dbname=nba_project"
    with psycopg.connect(url) as conn:
        rows = conn.execute(QUERY).fetchall()
    dates = [r[0] for r in rows]
    x = np.array([[float(r[1]), float(r[2])] for r in rows])
    y = np.array([1.0 if r[3] >= THRESHOLD else 0.0 for r in rows])

    # Chronological split: train on the oldest 80%, test on the newest 20% (no peeking at the future).
    cut = int(len(x) * 0.8)
    weights = fit_logistic(x[:cut], y[:cut])
    p_test = predict(weights, x[cut:])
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

    # Ship the final model: refit on everything. Metrics above come from the honest split.
    weights = fit_logistic(x, y)
    model = {
        "name": "score_20",
        "version": f"logreg-{date.today().isoformat()}",
        "features": ["prior_5_game_avg_pts", "prior_5_game_avg_min"],
        "label": f"pts >= {THRESHOLD}",
        "intercept": float(weights[0]),
        "coefs": [float(weights[1]), float(weights[2])],
        "rows": len(x),
        "newest_game": str(dates[-1]),
        "metrics": metrics,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(model, indent=2) + "\n")
    print(json.dumps(model, indent=2))
    for avg in (5, 10, 15, 20, 25, 30):
        clues = np.array([[avg, 30]])    # one row: avg points, 30 avg minutes
        print(f"prior avg {avg:>2} pts, 30 min -> P(20+) = {predict(weights, clues)[0]:.3f}")


if __name__ == "__main__":
    main()
