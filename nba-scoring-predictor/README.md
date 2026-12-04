# NBA Player Scoring Predictor

A beginner machine learning project: predict whether an NBA player will score **more than 20 points** in their next game,
using logistic regression on the player's averages from earlier games.

It is a learning project. The goal is to understand each step (data, leakage, features, training, evaluation),
not to beat the betting markets.

## Problem

Binary classification. For one player before one game:

| Target `over_20_points` | Meaning |
|---|---|
| 1 | scored **more than** 20 points |
| 0 | scored 20 points or fewer |

## Dataset

Eight columns, one row per player per game:

| Column | Description |
|---|---|
| `player_id` | NBA player ID (synthetic IDs start at 900001) |
| `game_id` | NBA game ID, kept as text to preserve leading zeros (synthetic: `SYN00001`...) |
| `avg_minutes` | average minutes in the player's **earlier** games |
| `avg_points` | average points in earlier games |
| `avg_field_goal_attempts` | average field goal attempts in earlier games |
| `avg_free_throw_attempts` | average free throw attempts in earlier games |
| `over_20_points` | target (see above) |
| `team` | team abbreviation (synthetic: `SYN_T01`...) |

There are two datasets, kept in separate folders and never mixed:

- **Real**: `data/raw/player_games_real.csv`, built by `src/build_real_dataset.py` from the parent project's
  `processed/games_2025-26.csv` (the 2025-26 regular season, produced by its `extract.py` -> `transform.py` pipeline).
  The script only reads that file. It samples 200 player-games from players with at least 5 earlier games and sorts them by date.
- **Synthetic**: `data/synthetic/player_games_synthetic.csv`, 200 made-up rows from `src/generate_data.py` (seed 42).
  Next-game points are drawn around the player's average with a spread of 6 points.

**No leakage:** in the real data every average uses only games *before* the predicted game
(`groupby("player_id")` then `shift(1).expanding().mean()`), so the model never sees the result it is predicting.

The notebooks and the app use the real file when it exists and fall back to synthetic, and they always print which one ran.
Generated CSVs are gitignored; the scripts rebuild them.

## Methodology

1. **Exploration** (`notebooks/01_dataset.ipynb`): `read_csv`, `head`, `shape`, `describe`, `isnull().sum()`,
   `value_counts`, `groupby`; a histogram of average points, a scatter of points vs attempts and a bar chart of the target;
   and the two classes compared side by side.
2. **Feature engineering**: `points_per_minute = avg_points / avg_minutes` (scoring speed) and
   `points_per_attempt = avg_points / avg_field_goal_attempts` (scoring efficiency). A zero denominator gives `NaN`
   (via `np.where`), and those values are filled with the column median. Saved to `data/processed/`.
3. **Model** (`notebooks/02_model_training.ipynb`): `LogisticRegression()` on two inputs, `avg_points` and
   `avg_field_goal_attempts`. Split 75/25: random with `random_state=42` for synthetic data, **chronological**
   (`shuffle=False`, oldest 75% trains) for real data. The notebook checks one prediction by hand
   (intercept + weights -> sigmoid) against `predict_proba`.
4. **Evaluation**: accuracy, precision, recall, F1 and a confusion matrix, compared with
   `DummyClassifier(strategy="most_frequent")`.
5. **App** (`app.py`): Streamlit form. Enter average points and attempts to see the predicted class and both probabilities,
   with a banner saying whether the model was trained on real or synthetic data.

## Results

### Synthetic data (actual run, 50 test rows, 9 of them over 20)

| Metric | Logistic regression | Dummy (always "20 or fewer") |
|---|---|---|
| Accuracy | 0.900 | 0.820 |
| Precision | 1.000 | 0.000 |
| Recall | 0.444 | 0.000 |
| F1 | 0.615 | 0.000 |

Confusion matrix (rows = actual, columns = predicted): `[[41, 0], [5, 4]]`.
Coefficients: `avg_points` +0.339, `avg_field_goal_attempts` −0.115, intercept −5.06.

How to read it: the model beats always guessing the majority class and never raised a false alarm,
but it caught only 4 of the 9 big scoring nights. With so few test rows, one game moves the metrics by several points.
The negative weight on attempts does not mean shooting more hurts. Points and attempts are nearly the same signal,
so the model splits the credit between them, and one weight can flip sign.

**These numbers describe made-up data generated so that averages predict points. They say nothing about real NBA performance.**

### Real data

Not run yet. The 2025-26 game logs live on the machine that runs the data pipeline. After running the real-data steps below,
re-run both notebooks and record the results here.

## Limitations

- Small sample (200 rows, about 50 for testing). The metrics are noisy.
- Only two inputs, which mostly carry the same information. Opponent, home/away, rest, injuries and minutes changes are ignored.
- Season-to-date averages react slowly to role changes. A recent-games average might do better.
- The 0.5 threshold favours precision over recall when "over 20" is rare. No tuning was done, by design.
- The real sample covers one season, and the synthetic data is a simplified simulation.

## How to run

```bash
cd nba-scoring-predictor
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Data: synthetic (works anywhere)
python src/generate_data.py

# Data: real (needs ../processed/games_2025-26.csv from the parent pipeline:
#   cd .. && python extract.py 2025-26 && python transform.py 2025-26 && cd nba-scoring-predictor)
python src/build_real_dataset.py

# Notebooks: run 01 then 02
jupyter notebook notebooks/

# App
streamlit run app.py
```

## Project structure

```text
nba-scoring-predictor/
    data/raw/            real dataset (generated, gitignored)
    data/processed/      dataset + engineered features (generated, gitignored)
    data/synthetic/      synthetic dataset (generated, gitignored)
    notebooks/01_dataset.ipynb         EDA + feature engineering
    notebooks/02_model_training.ipynb  logistic regression + evaluation
    src/generate_data.py               synthetic data
    src/build_real_dataset.py          real data, read-only from the parent pipeline
    app.py                             Streamlit interface
    requirements.txt
```
