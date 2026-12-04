"""Build the REAL dataset from the data engineering pipeline's output (read-only).

Input:  ../processed/games_2025-26.csv  (written by transform.py; one row per player per game)
Output: data/raw/player_games_real.csv  (about 200 rows, the same 8 columns as the synthetic set)

Run from the nba-scoring-predictor folder, after `python transform.py 2025-26` in the main project:
    python src/build_real_dataset.py
"""
import sys

import pandas as pd

SOURCE = sys.argv[1] if len(sys.argv) > 1 else "../processed/games_2025-26.csv"
MIN_PRIOR_GAMES = 5   # averages over 1-2 games are mostly noise; skip those rows
N_ROWS = 200

games = pd.read_csv(SOURCE, dtype={"game_id": str}, parse_dates=["game_date"])

# Each player's games in date order (game_id breaks ties; NBA game IDs follow the schedule).
games = games.sort_values(["player_id", "game_date", "game_id"])
by_player = games.groupby("player_id")

# The leakage guard: shift(1) moves every value down one row within a player,
# so row N only sees games 1..N-1. expanding().mean() then averages all of them.
for source_col, new_col in [("min", "avg_minutes"), ("pts", "avg_points"),
                            ("fga", "avg_field_goal_attempts"), ("fta", "avg_free_throw_attempts")]:
    games[new_col] = by_player[source_col].transform(lambda s: s.shift(1).expanding().mean())

games["prior_games"] = by_player.cumcount()   # 0 for a player's first game, 1 for the second, ...
games["over_20_points"] = (games["pts"] > 20).astype(int)   # the target: this game's points

eligible = games[games["prior_games"] >= MIN_PRIOR_GAMES]
sample = eligible.sample(n=N_ROWS, random_state=42)

# Oldest first, so a chronological train/test split is simply "first 75% of rows".
sample = sample.sort_values(["game_date", "game_id"])

out = sample[["player_id", "game_id", "avg_minutes", "avg_points", "avg_field_goal_attempts",
              "avg_free_throw_attempts", "over_20_points", "team_abbreviation"]]
out = out.rename(columns={"team_abbreviation": "team"}).round(1)

out.to_csv("data/raw/player_games_real.csv", index=False)
print(f"Wrote {len(out)} REAL rows ({sample['game_date'].min().date()} to "
      f"{sample['game_date'].max().date()}) to data/raw/player_games_real.csv")
print(out["over_20_points"].value_counts())
