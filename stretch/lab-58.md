# Lab 58 stretch: the guard at the door of your own house

```bash
mkdir -p .githooks
cat >.githooks/pre-push <<'END'
#!/usr/bin/env bash
# Runs before every "git push". If it fails, nothing leaves this computer.
uv run pytest -q && opa test policies
END
chmod +x .githooks/*
git config core.hooksPath .githooks
```

Try it without a real address, with an empty folder as the other side:

```bash
git init --bare -q /tmp/practice.git
git push /tmp/practice.git HEAD:refs/heads/main
```

The tests run first, then the push goes through. Now break a test, commit it on a branch, and push again:

```text
error: failed to push some refs to '/tmp/practice.git'
```

The setting `core.hooksPath` isn't part of the project. Each person has to run that one `git config` line. And `git push --no-verify`
walks past the guard. That's why the pipeline still checks everything again: the hook is for your own comfort, the pipeline is the
rule.
