# Snowflake learning log

## 2026-12-05: sklearn model logged to the Snowflake Model Registry

**Goal:** get the locally trained model (`models/model.joblib`, written by `scripts/train_score20.py`) into Snowflake so SQL can call it.

**What exists in Snowflake now** (account `<account>`, database `NBA_PROJECT`, schema `RAW`):
- `SCORE_20_SKLEARN` (version `V1`): my sklearn logistic regression. Inputs: `PRIOR_5_GAME_AVG_PTS`, `PRIOR_5_GAME_AVG_MIN`.
- `SCORE_20_MODEL`: the earlier Snowflake-native classifier (one feature, AUC 0.873). Untouched.

**How:** `scripts/log_to_snowflake.py` (run with a venv that has `snowflake-ml-python`). It calls `Registry.log_model(...)`
with `scikit-learn==1.9.1` pinned (same version as local) and a Python version the warehouse supports (3.12; local is 3.14).
It is safe to rerun: if `V1` exists it reuses it.

**Call it from SQL:**
```sql
select NBA_PROJECT.RAW.SCORE_20_SKLEARN!PREDICT_PROBA(PRIOR_5_GAME_AVG_PTS, PRIOR_5_GAME_AVG_MIN):output_feature_1::float as p20
from my_table;
```
`output_feature_0` is P(not 20+), `output_feature_1` is P(20+).

**Verified (real output):** with 30 average minutes, 5/10/15/20/25/30 average points gave 0.0395 / 0.0962 / 0.2159 / 0.4158 / 0.6480 / 0.8264.
Local `predict_proba` on the same rows matched exactly (max difference 0.00e+00).

**Things I learned**
- `SHOW MODELS` lists registry models (`USER_MODEL`); the Snowflake-native classifier shows up under `SHOW SNOWFLAKE.ML.CLASSIFICATION` instead.
- A model version name can be logged only once, so scripts should check first.
- The warehouse has its own Python and package set, so pin the sklearn version to match what trained the model.

**Not done yet:** credits used were not measured (check Snowsight > Admin > Cost Management); `server.py` is not wired to Snowflake.
