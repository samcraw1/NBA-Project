"""LOCK RUN: predict who scores 20+ in tonight's games and store the predictions before they can change.

What this is called: batch inference (score many players at once, from stored history) plus prediction
logging (save each prediction before the result is known, so it can't be edited after the fact).

    python scripts/predict_tonight.py              # refresh data, then predict
    python scripts/predict_tonight.py --no-refresh # skip the refresh (testing)

Safe to rerun: a prediction that is already stored is never overwritten (ON CONFLICT DO NOTHING).
"""
import argparse
from datetime import date, datetime, timedelta, timezone

import numpy as np

from nightly_lib import connect, load_model, refresh_database, todays_games

MIN_GAMES = 5          # the model needs a full window of 5 previous games
MAX_GAP_DAYS = 21      # skip players whose last game was longer ago than this (injured, waived, retired)

# For every player: the team of their most recent game, and the average of their last 5 games
# played BEFORE today. Same idea as the training query (the current game never feeds its own feature).
CANDIDATES = """
    with played as (
        select pgs.player_id, pgs.team_id, pgs.pts, pgs.min, g.game_date,
               row_number() over (partition by pgs.player_id
                                  order by g.game_date desc, pgs.game_id desc) as rn
        from player_game_stats as pgs
        inner join games as g on g.game_id = pgs.game_id
        where pgs.zero_minutes = false and pgs.pts is not null and pgs.min is not null
          and g.game_date < %(today)s
    )
    select player_id,
           max(team_id) filter (where rn = 1) as team_id,
           avg(pts)::float as avg_pts,
           avg(min)::float as avg_min,
           count(*) as n,
           max(game_date) as last_game
    from played
    where rn <= 5
    group by player_id
    having count(*) = %(min_games)s and max(game_date) >= %(oldest)s
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-refresh", action="store_true")
    args = parser.parse_args()

    if not args.no_refresh:
        print("Refreshing the database first (this takes a few minutes)...")
        if not refresh_database():
            print("WARNING: refresh failed. Predicting from whatever is already in the database.")

    game_day, games = todays_games()
    if not games:
        print(f"No games on {game_day}. Nothing to predict.")
        return
    now = datetime.now(timezone.utc)
    print(f"{game_day}: {len(games)} game(s)")
    for g in games:
        flag = "before tip-off" if now < g["tipoff"] else "ALREADY STARTED (will be flagged as not locked in time)"
        print(f"  {g['game_id']}  tip-off {g['tipoff']:%Y-%m-%d %H:%M} UTC  {flag}")

    team_to_game = {}
    for g in games:
        team_to_game[g["home_id"]] = (g, g["away_id"])
        team_to_game[g["away_id"]] = (g, g["home_id"])

    model, version = load_model()
    today = date.fromisoformat(game_day)
    with connect() as conn:
        newest = conn.execute("select max(game_date) from games").fetchone()[0]
        print(f"Database has games through {newest}.")
        if newest is not None and newest < today - timedelta(days=2):
            print("WARNING: the database is more than 2 days behind; the last-5 averages are stale.")

        rows = conn.execute(
            CANDIDATES,
            {"today": today, "min_games": MIN_GAMES, "oldest": today - timedelta(days=MAX_GAP_DAYS)},
        ).fetchall()
        rows = [r for r in rows if r[1] in team_to_game]       # only players on tonight's teams
        if not rows:
            print("No eligible players found.")
            return

        # Same two features, same order as training: [prior 5 avg points, prior 5 avg minutes].
        x = np.array([[r[2], r[3]] for r in rows])
        p20 = model.predict_proba(x)[:, 1]

        before = conn.execute("select count(*) from predictions where game_date = %s", (today,)).fetchone()[0]
        with conn.cursor() as cur:
            for r, p in zip(rows, p20):
                game, opponent = team_to_game[r[1]]
                cur.execute(
                    """
                    insert into predictions (game_id, player_id, team_id, opponent_team_id, game_date, tipoff,
                                             prior_5_avg_pts, prior_5_avg_min, p20, predicted_20_plus,
                                             model_version, locked_before_tipoff)
                    values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    on conflict (game_id, player_id, model_version) do nothing
                    """,
                    (game["game_id"], r[0], r[1], opponent, today, game["tipoff"],
                     round(r[2], 3), round(r[3], 3), round(float(p), 4), bool(p >= 0.5),
                     version, now < game["tipoff"]),
                )
        after = conn.execute("select count(*) from predictions where game_date = %s", (today,)).fetchone()[0]

        top = conn.execute(
            """
            select pl.full_name, t.abbreviation, p.prior_5_avg_pts, p.p20, p.locked_before_tipoff
            from predictions as p
            inner join players as pl on pl.player_id = p.player_id
            inner join teams as t on t.team_id = p.team_id
            where p.game_date = %s and p.model_version = %s
            order by p.p20 desc limit 10
            """,
            (today, version),
        ).fetchall()

    print(f"\nEligible players: {len(rows)} | newly stored: {after - before} | already stored: {len(rows) - (after - before)}")
    print(f"Model version: {version}")
    print("\nTop 10 by chance of 20+:")
    for name, team, avg, p, early in top:
        print(f"  {name:<26} {team}  last-5 avg {float(avg):5.1f}  P(20+) {float(p):.3f}  {'locked' if early else 'LATE'}")


if __name__ == "__main__":
    main()
