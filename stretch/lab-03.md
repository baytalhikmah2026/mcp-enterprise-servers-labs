# Lab 3 Stretch Challenge: solution

Goal: a new setting `LARKSPUR_LOG_LEVEL` with the default `INFO`, which you can change in
`~/.config/larkspur/larkspur.env` without touching the code.

1. Add one field to `Settings` in `src/larkspur/settings.py`, under `notes_key`:

```python
    log_level: str = "INFO"
```

2. Document it in `.env.example` (the template in Git):

```text
# How much the servers write to their log: DEBUG, INFO, WARNING or ERROR
LARKSPUR_LOG_LEVEL=INFO
```

3. Try it: put `LARKSPUR_LOG_LEVEL=DEBUG` in `~/.config/larkspur/larkspur.env` and run

```bash
uv run python -m larkspur.settings
```

```text
dataroom_dir   PosixPath('dataroom')
notes_key      SecretStr('**********')
log_level      'DEBUG'
```

Why it works: pydantic-settings matches the field `log_level` with `LARKSPUR_` + `LOG_LEVEL`
(names are not case-sensitive), and the secrets file is read after `.env`, so its value wins.
A real environment variable (`LARKSPUR_LOG_LEVEL=ERROR uv run ...`) would win over both.
