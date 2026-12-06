#!/bin/bash
# Runs one step of the nightly prediction job and appends everything it prints to logs/nightly.log.
#
#   scripts/nightly_cron.sh predict   # LOCK run: store tonight's predictions before the games
#   scripts/nightly_cron.sh grade     # CONFIRM run: grade them once the games are Final
#
# Why a wrapper: cron starts with a nearly empty environment (no venv, no working directory), so we
# set both explicitly here instead of trusting cron to.
set -u
cd "$(dirname "$0")/.." || exit 1
mkdir -p logs

step="${1:-}"
case "$step" in
  predict) script="scripts/predict_tonight.py" ;;
  grade)   script="scripts/grade_predictions.py" ;;
  *) echo "usage: $0 predict|grade" >&2; exit 2 ;;
esac

{
  echo "=== $(date '+%Y-%m-%d %H:%M:%S %Z') $step ==="
  .venv/bin/python "$script"
  echo "exit code: $?"
} >> logs/nightly.log 2>&1
