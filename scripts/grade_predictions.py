"""CONFIRM RUN: compare the locked predictions with what actually happened.

What this is called: live (forward) evaluation / outcome reconciliation. The model never saw these games,
so this is an honest test, unlike scoring old games it was trained on.

    python scripts/grade_predictions.py              # grade every date whose games are all Final
    python scripts/grade_predictions.py --no-refresh # skip the data refresh (testing)

Rules:
  - A date is graded only when EVERY game on it is Final. Otherwise this exits quietly (cron tries again later).
  - correct = (predicted 20+) == (actually scored 20+).  True / False.
  - Players with no box-score line, or 0 minutes, are DNP (did not play): correct stays NULL, not False.
  - Safe to rerun: only rows with graded_at IS NULL are touched.
"""
import argparse
from datetime import date

import numpy as np

from nightly_lib import FINAL, connect, games_on, refresh_database


def log_loss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-refresh", action="store_true")
    args = parser.parse_args()

    with connect() as conn:
        days = [r[0] for r in conn.execute(
            "select distinct game_date from predictions where graded_at is null order by 1").fetchall()]
    if not days:
        print("Nothing to grade.")
        return

    ready = []
    for day in days:
        games = games_on(day.isoformat())
        not_final = [g["game_id"] for g in games if g["status"] != FINAL]
        if not games or not_final:
            print(f"{day}: not all games are Final yet ({len(not_final)} left). Will try again later.")
        else:
            ready.append(day)
    if not ready:
        return

    if not args.no_refresh:
        print("Pulling the finished box scores (refresh.py)...")
        if not refresh_database():
            print("Refresh failed. Nothing graded this time; run again later.")
            return

    with connect() as conn:
        with conn.cursor() as cur:
            # 1) Players who have a box-score line: fill in points and True/False (null if 0 minutes).
            cur.execute(
                """
                update predictions as p
                set actual_pts = s.pts,
                    played = (s.zero_minutes = false),
                    correct = case when s.zero_minutes = false then p.predicted_20_plus = (s.pts >= 20) end,
                    graded_at = now()
                from player_game_stats as s
                where s.game_id = p.game_id and s.player_id = p.player_id
                  and p.graded_at is null and p.game_date = any(%s)
                """,
                (ready,),
            )
            with_line = cur.rowcount
            # 2) No line at all = DNP, but only for games whose box score is actually loaded.
            #    (If the game's box score isn't in the database yet, leave the row for the next run.)
            cur.execute(
                """
                update predictions as p
                set played = false, graded_at = now()
                where p.graded_at is null and p.game_date = any(%s)
                  and exists (select 1 from player_game_stats s where s.game_id = p.game_id)
                """,
                (ready,),
            )
            dnp = cur.rowcount
        print(f"Graded {with_line} players with a box-score line, {dnp} DNP.")

        for day in ready:
            rows = conn.execute(
                """
                select pl.full_name, t.abbreviation, p.p20, p.predicted_20_plus, p.actual_pts, p.played, p.correct,
                       p.locked_before_tipoff
                from predictions as p
                inner join players as pl on pl.player_id = p.player_id
                inner join teams as t on t.team_id = p.team_id
                where p.game_date = %s and p.graded_at is not null
                order by p.p20 desc
                """,
                (day,),
            ).fetchall()
            if not rows:
                continue
            print(f"\n=== {day} ===")
            for name, team, p, pick, pts, played, correct, early in rows[:25]:
                result = "DNP" if not played else ("True" if correct else "False")
                late = "" if early else "  (locked after tip-off)"
                print(f"  {name:<26} {team}  P(20+) {float(p):.3f}  pick {'20+' if pick else 'under'}  "
                      f"actual {'-' if pts is None else pts:>3}  {result}{late}")
            graded = [r for r in rows if r[5]]
            if graded:
                y = np.array([1.0 if r[4] >= 20 else 0.0 for r in graded])
                p = np.array([float(r[2]) for r in graded])
                hits = sum(1 for r in graded if r[6])
                base = log_loss(y, np.full(len(y), y.mean()))
                print(f"\n{day}: {hits}/{len(graded)} correct ({hits / len(graded):.1%}), "
                      f"{len(rows) - len(graded)} DNP, log loss {log_loss(y, p):.3f} "
                      f"(always guessing the night's base rate: {base:.3f})")


if __name__ == "__main__":
    main()
