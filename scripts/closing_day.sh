#!/usr/bin/env bash
# The last day of the deal, from an empty house to the signed answer. Twelve hours in the story, a coffee or two for you.
#   scripts/closing_day.sh          start the day
#   scripts/closing_day.sh 14:00    go on from this hour, if something has stopped you
# Run from the project folder, with a fresh backup (scripts/backup.sh make).
set -euo pipefail
FROM=${1:-08:00}
DAY=(
  "08:00|the house is emptied|scripts/reset.sh --yes"
  "09:00|the furniture comes back|scripts/fill.sh"
  "11:00|three doors open|scripts/capstone.sh open"
  "12:00|somebody knocks on every door|scripts/capstone.sh check"
  "13:00|the photo is compared|uv run python scripts/baseline.py --check"
  "14:00|sixteen questions are asked|uv run larkspur-merger"
  "17:00|every number gets its proof|uv run python scripts/evidence.py"
  "18:00|the rules are applied|uv run python scripts/decide.py --write"
  "19:00|the logbooks are sealed|uv run python scripts/audit.py seal"
)
mkdir -p reports
SECONDS=0
for hour in "${DAY[@]}"; do
  IFS='|' read -r clock what command <<<"$hour"
  [[ "$clock" < "$FROM" ]] && continue
  before=$SECONDS
  printf '%s  %-32s' "$clock" "$what"
  if ! $command >"reports/closing-${clock/:/}.txt" 2>&1; then
    printf 'STOPPED\n\n'
    tail -5 "reports/closing-${clock/:/}.txt"
    printf '\nRepair it, and go on with:  scripts/closing_day.sh %s\n' "$clock"
    exit 1
  fi
  printf '%4s s\n' $((SECONDS - before))
done
printf '20:00  %-32s%4s s in all\n\n' "done" "$SECONDS"
cat reports/closing-1800.txt
