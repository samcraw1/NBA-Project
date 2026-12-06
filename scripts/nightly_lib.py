"""Small helpers shared by predict_tonight.py and grade_predictions.py."""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import joblib
import psycopg
from nba_api.stats.endpoints import scoreboardv3

ROOT = Path(__file__).resolve().parent.parent
FINAL = 3          # NBA gameStatus: 1 = not started, 2 = live, 3 = final


def connect():
    # Same rule as load.py: DATABASE_URL if set, otherwise the local database.
    return psycopg.connect(os.environ.get("DATABASE_URL", "dbname=nba_project"))


def load_model():
    model = joblib.load(ROOT / "models" / "model.joblib")
    version = json.loads((ROOT / "models" / "score20.json").read_text())["version"]
    return model, version


def normalize(game):
    # Keep only the fields we use. gameTimeUTC looks like "2026-12-06T00:30:00Z".
    return {
        "game_id": game["gameId"],               # string, leading zeros kept
        "status": game["gameStatus"],
        "tipoff": datetime.fromisoformat(game["gameTimeUTC"].replace("Z", "+00:00")),
        "home_id": game["homeTeam"]["teamId"],
        "away_id": game["awayTeam"]["teamId"],
    }


def todays_games():
    """Return today's Eastern date and its explicitly dated NBA slate."""
    # The undated live scoreboard can still be on yesterday's slate at run time.
    day = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    return day, games_on(day)


def games_on(day):
    """Games for one date (used when grading, because the live scoreboard moves on after midnight)."""
    board = scoreboardv3.ScoreboardV3(game_date=day, timeout=15).get_dict()["scoreboard"]
    return [normalize(g) for g in board["games"]]


def refresh_database():
    """Run refresh.py (extract -> transform -> load). Returns True if it worked."""
    result = subprocess.run([sys.executable, str(ROOT / "refresh.py")], cwd=ROOT)
    return result.returncode == 0
