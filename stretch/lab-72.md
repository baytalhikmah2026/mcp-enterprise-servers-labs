# Lab 72, Stretch Challenge: a second register for the settings

**`infra/toolbox/chip.sh`**, in `quote)`: a third fingerprint comes along, and the quote covers two registers.

```bash
quote)
  tpm2_pcrreset 16
  tpm2_pcrextend "16:sha256=$3"
  tpm2_pcrreset 23
  tpm2_pcrextend "23:sha256=$4"
  tpm2_quote -c $KEY -l sha256:16,23 -q "$2" -g sha256 -m $OUT/quote.msg -s $OUT/quote.sig -o $OUT/quote.pcrs >/dev/null ;;
```

**`src/larkspur/security/verifier.py`**: `register` becomes `registers` and returns all of them.

```python
def registers(evidence: Path, nonce: str, chip: Path = CHIP) -> dict[str, str]:
    files = [str(evidence / f"quote.{part}") for part in ("msg", "sig", "pcrs")]
    command = ["tpm2_checkquote", "-u", str(chip), "-m", files[0], "-s", files[1], "-f", files[2], "-g", "sha256", "-q", nonce]
    done = subprocess.run(command, capture_output=True, text=True, timeout=20)
    found = dict(re.findall(r"^\s+(\d+)\s*: 0x([0-9A-F]{64})$", done.stdout, re.MULTILINE))
    if done.returncode or set(found) != {"16", "23"}:
        raise NotProven("our chip hasn't signed this")
    return {number: value.lower() for number, value in found.items()}
```

and in `appraise`:

```python
    held, known = registers(evidence, the_open_question(nonce, questions)), known_programs()
    if program in known and held["16"] != after(known[program]):
        raise NotProven(f"the chip has seen another program, not the {program} that we know")
    if held["23"] != after(known.get(f"{program} settings", "00" * 32)):
        raise NotProven(f"{program} is the right program, but its settings are different")
```

**`scripts/attest.sh`**: `prove` takes a third argument, the settings file, and hands both fingerprints to the chip.

```bash
  settings=$(sha256sum <"$4" | cut -d' ' -f1)
  docker exec c5-toolbox /tools/chip.sh quote "$nonce" "$fingerprint" "$settings"
```

Then write down both, and try it:

```bash
echo '{"limit": 10}' > examples/settings.json
uv run python scripts/attest.py learn little-reader examples/little_reader.py
uv run python scripts/attest.py learn "little-reader settings" examples/settings.json
scripts/attest.sh prove little-reader examples/little_reader.py examples/settings.json
echo '{"limit": 99999}' > examples/settings.json
scripts/attest.sh prove little-reader examples/little_reader.py examples/settings.json
```

One thing to know: `known_programs.toml` now has a name with a space in it, and in TOML, such a name needs quotes. In `scripts/attest.py`, write the lines as `f'"{one}" = "{known[one]}"'`.

Is there a simpler way? Yes: put the program and its settings into one folder and measure the folder. Two registers have an advantage, though. When something is wrong, you know which half it is.
