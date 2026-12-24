# Lab 88, Stretch Challenge: a small suitcase with new rules

In `scripts/suitcase.sh`, a second pair of functions goes above `case "${1:-}" in`:

```bash
pack_rules() {
  CASE=var/update
  rm -rf "$CASE" && mkdir -p "$CASE"
  cp -r policies "$CASE"
  date -u +%Y%m%d%H%M%S >"$CASE/number" # goes up with every suitcase, and it's on the sealed list, too
  contents | (cd "$CASE" && while read -r file; do sha256sum "$file"; done) >"$CASE/SHA256SUMS"
  COSIGN_PASSWORD=${COSIGN_PASSWORD:-$(cat "$KEY.password")} cosign sign-blob --yes --key "$KEY" \
    --signing-config infra/signing/offline.json --bundle "$CASE/SHA256SUMS.seal" "$CASE/SHA256SUMS" >/dev/null 2>&1
  echo "Packed and sealed: $(du -sh "$CASE" | cut -f1)"
}

open_rules() {
  local room=var/suitcase last=0
  CASE=var/update
  check
  [ ! -f "$room/last-update" ] || last=$(cat "$room/last-update")
  [ "$(cat "$CASE/number")" -gt "$last" ] || { echo "Stop: these rules aren't newer than ours."; return 1; }
  cp -r "$CASE/policies/." "$room/policies/"
  docker restart c5-room-opa >/dev/null
  cp "$CASE/number" "$room/last-update"
  echo "The judge has the new rules."
}
```

and in the list at the end, above `pack | check | open`:

```bash
pack-rules) pack_rules ;;
open-rules) open_rules ;;
```

So the two commands are `scripts/suitcase.sh pack-rules` and `scripts/suitcase.sh open-rules`. If you've built it as `pack rules`, that's just as good.

**Why does `check` work without any change?** It only looks at the folder in `CASE`: a list, a seal, and the files on the list.
**What about the old suitcase with a real seal?** It has a smaller number, and the number stands on the sealed list. Nobody can
raise it without breaking the seal. The room remembers the last one and only takes newer ones.
**One more thing:** after this, `check` on the big suitcase complains, because its rules aren't the packed ones any more. That's correct.
In a real room, the running system and the suitcase would lie in two different places.
