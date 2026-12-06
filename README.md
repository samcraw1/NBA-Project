# Ball is Life: NBA analytics and data engineering platform

An NBA stats dashboard that I am growing into an end-to-end data platform: extract from the NBA API, transform and
validate with Python, store in PostgreSQL and S3, query with SQL and Athena, serve through FastAPI, and predict with a
small ML model. Built to learn data engineering, not just to ship a UI.

<!-- TODO: add a screenshot of the dashboard and of the Predictions page -->

## What it does
- **Live dashboard** (React + TypeScript + Vite): today's games and players, refreshed automatically (30 s during live games, 5 min otherwise).
- **Player search and season stats**: season averages and last 5 games, read from PostgreSQL.
- **Analytics pages**: scoring leaders and team scoring averages from SQL.
- **Prediction**: probability that a player scores 20+ points, from their last 5 games.

## Architecture
```
Live path:        React -> FastAPI -> NBA.com
Historical path:  nba_api -> extract.py -> transform.py -> load.py -> PostgreSQL -> FastAPI -> React
Cloud (AWS):      S3 (CSV) -> Glue/Athena;  RDS PostgreSQL;  Terraform for the infrastructure
ML:               PostgreSQL -> sklearn -> model.joblib -> Snowflake Model Registry
```
See `architecture.html` for the diagram.

## Stack
| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI (`server.py`) |
| Pipeline | Python, `nba_api`, pandas (`extract.py`, `transform.py`, `load.py`, `refresh.py`) |
| Database | PostgreSQL 14 locally; AWS RDS PostgreSQL |
| Cloud | AWS S3, Glue, Athena, Lambda, Secrets Manager; Terraform in `infrastructure/` |
| ML | scikit-learn; Snowflake Model Registry |

## The prediction model
**Question:** will a player score 20 or more points in their next game?
**Features:** average points and average minutes over their previous 5 games. The window ends one game before the
current one (`rows between 5 preceding and 1 preceding`), so a game never sees its own result.
**Model:** logistic regression (`scripts/train_score20.py`).
**Evaluation:** chronological split, trained on the oldest 80% and tested on the newest 20%, to avoid leaking the future into training.

| Metric (held-out newest games) | Value |
| --- | --- |
| AUC | 0.8645 |
| Log loss | 0.3011 |
| Baseline log loss (always predict the base rate) | 0.4313 |
| Accuracy at 0.5 | 0.8726 |

For comparison, a Snowflake-native classifier (`SNOWFLAKE.ML.CLASSIFICATION`, one feature) reported AUC 0.873.
These numbers are **not directly comparable**: different data (Snowflake holds 2022 onward), different features, and
I have not verified how Snowflake splits its evaluation data.

The trained model is logged to Snowflake with `scripts/log_to_snowflake.py` and callable from SQL:
```sql
select NBA_PROJECT.RAW.SCORE_20_SKLEARN!PREDICT_PROBA(PRIOR_5_GAME_AVG_PTS, PRIOR_5_GAME_AVG_MIN):output_feature_1::float;
```
Snowflake's predictions matched the local model exactly on the rows I checked.

## Data pipeline
1. `extract.py` pulls player game logs, teams and players from the NBA API into `season_exports/` (raw, unchanged).
2. `transform.py` merges names, derives columns, validates with asserts, and writes `processed/`.
3. `load.py` upserts into PostgreSQL (`ON CONFLICT`), so reruns do not duplicate rows.
4. `python refresh.py` runs all three. Set `DATABASE_URL` to load into RDS instead of local Postgres.

Schema: `players`, `teams`, `games`, `player_game_stats` (grain: `game_id` + `player_id`), `team_game_stats`, with
primary keys, foreign keys and `CHECK` constraints (`sql/migrations/`). Hand-written practice queries are in `sql/queries/`.

## Run it locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python extract.py && python transform.py     # needs network access to stats.nba.com
uvicorn server:app --reload                  # API
npm install && npm run dev                   # frontend
```
Needs a local PostgreSQL database named `nba_project` (migrations in `sql/migrations/`).

## Status and honest limitations
- **Works:** the FastAPI routes, the database-backed pages, the manual pipeline, the local model, the Snowflake model logging.
- **AWS:** S3, RDS, Athena, a Lambda and Terraform are deployed. The Lambda cannot reach `stats.nba.com` from AWS IPs, so extraction runs from a home machine and the scheduled rule is disabled.
- **Not done yet:** automated daily refresh, tests with saved fixtures, a SageMaker endpoint, private RDS (it is public but locked to one IP as a learning shortcut), and a hosted API for the model.
- **Model:** one feature family only; no calibration check; the app currently serves the local model, not Snowflake.

## What I learned
<!-- TODO: add 3-4 sentences in your own words: leakage and time splits, upserts, why zero-attempt percentages stay null, tradeoffs between Snowflake, SageMaker and a plain JSON model. -->

Notes from the Snowflake work are in `docs/snowflake-learning.md`.
