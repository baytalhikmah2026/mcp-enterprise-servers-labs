# Lab 6 Stretch Challenge: solution

Goal: `scripts/check_server.sh` also says how many tools and resources the server offers,
for example `ok  lists its tools (1)` and `ok  lists its resources (1)`.

Replace the two lines under `# 2.` with:

```bash
# 2. It lists its tools and resources (exit code 0 = success), and we count them.
count() {  # count <key> : read the Inspector's JSON answer on standard input, print the list length
  uv run python -c "import json, sys; print(len(json.load(sys.stdin)['result']['$1']))"
}
tools=$("${INSPECTOR[@]}" --method tools/list 2>/dev/null); ok=$(( $? == 0 ))
report "$ok" "lists its tools ($(echo "$tools" | count tools))"
resources=$("${INSPECTOR[@]}" --method resources/list 2>/dev/null); ok=$(( $? == 0 ))
report "$ok" "lists its resources ($(echo "$resources" | count resources))"
```

Output:

```text
ok  answers in protocol 2026-07-28
ok  lists its tools (1)
ok  lists its resources (1)
ok  refuses an unknown tool
All checks passed for larkspur-dataroom.
```

Why it works: with `--format json` the Inspector prints `{"result": {"tools": [...]}}`.
`$( ... )` keeps that answer in a variable, `$?` right after it is the Inspector's exit code, and
a one-line Python reads the JSON and prints the length of the list.
