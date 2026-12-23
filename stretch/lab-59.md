# Lab 59 stretch: a canary that takes care of itself

`scripts/move.sh`:

```bash
#!/usr/bin/env bash
# Moves the visitors in steps, and turns back by itself if too many calls end badly:  scripts/move.sh green
set -euo pipefail
export KUBECONFIG="$HOME/.kube/larkspur-eu"
to=$1
[ "$to" = green ] && back=blue || back=green

bad_share() { # of 100 calls to this colour in the last minute
  local calls="larkspur_tool_calls_total{color=\"$to\""
  kubectl -n monitoring exec deploy/prometheus-server -c prometheus-server -- promtool query instant http://localhost:9090 \
    "100 * (sum(rate($calls, outcome!=\"ok\"}[1m])) or vector(0)) / sum(rate($calls}[1m]))" |
    sed -n 's/.*=> \([0-9]*\).*/\1/p'
}

for part in 10 50 100; do
  scripts/switch.sh "$to" "$part"
  sleep 75 # the meter needs a minute to see something
  bad=$(bad_share)
  echo "$part of 100 go to $to, ${bad:-no} of 100 end badly"
  if [ -z "$bad" ] || [ "$bad" -gt 5 ]; then # no calls at all is no good news either
    scripts/switch.sh "$back"
    echo "Turned back to $back."
    exit 1
  fi
done
echo "Everybody has moved to $to."
```

It needs visitors while it runs, for example `uv run python scripts/load.py shared/brief/deal-brief 260` in a second terminal.

Two decisions are hiding in here. The limit is 5 of 100. Your team should choose that number before the release, not during it. And
silence counts as bad: if the meter has no numbers, we don't know that all is well, so we go back.

Tools such as Argo Rollouts and Flagger do the same thing with more comfort. Now you know what they do inside.
