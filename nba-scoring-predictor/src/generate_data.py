"""Generate a SYNTHETIC player-game dataset (fake numbers, for practice only).

Every row is one player before one game:
  - avg_* columns are the player's averages from earlier games (what we know beforehand)
  - over_20_points is what happened in the game (1 = scored more than 20)

Run from the nba-scoring-predictor folder:
    python src/generate_data.py
"""
import numpy as np
import pandas as pd

N_ROWS = 200
rng = np.random.default_rng(42)  # fixed seed -> the same "random" data every run

# How much a player plays, and how efficiently they score per minute.
avg_minutes = rng.uniform(12, 38, N_ROWS)
points_per_minute = np.clip(rng.normal(0.50, 0.12, N_ROWS), 0.15, 0.95)
avg_points = avg_minutes * points_per_minute

# Shot volume follows from points: about 1.15 points per field goal attempt.
avg_field_goal_attempts = avg_points / np.clip(rng.normal(1.15, 0.12, N_ROWS), 0.8, 1.6)
avg_free_throw_attempts = np.clip(avg_points * 0.22 + rng.normal(0, 0.8, N_ROWS), 0, None)

# The game itself: the player's average plus noise (a good scorer can still have a bad night).
next_game_points = np.clip(np.round(rng.normal(avg_points, 6.0)), 0, None)

df = pd.DataFrame({
    # Synthetic IDs start with 9 / "SYN" so they can never be confused with real NBA IDs.
    "player_id": rng.integers(900001, 900061, N_ROWS),      # 60 fake players
    "game_id": [f"SYN{i:05d}" for i in range(1, N_ROWS + 1)],
    "avg_minutes": avg_minutes.round(1),
    "avg_points": avg_points.round(1),
    "avg_field_goal_attempts": avg_field_goal_attempts.round(1),
    "avg_free_throw_attempts": avg_free_throw_attempts.round(1),
    "over_20_points": (next_game_points > 20).astype(int),   # 1 if MORE than 20, else 0
    "team": rng.choice([f"SYN_T{i:02d}" for i in range(1, 11)], N_ROWS),
})

df.to_csv("data/synthetic/player_games_synthetic.csv", index=False)
print(f"Wrote {len(df)} SYNTHETIC rows to data/synthetic/player_games_synthetic.csv")
print(df["over_20_points"].value_counts())
