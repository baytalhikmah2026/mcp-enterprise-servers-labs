# Lab 57 stretch: a new key, without a new image

Change the key in one place, the vault, and restart the pods. No file, no image and no Git is involved.

`scripts/new_key.sh`:

```bash
#!/usr/bin/env bash
# Give the data room another value for one of its keys:  scripts/new_key.sh LARKSPUR_SERVER_SECRET <<<"the new value"
set -euo pipefail
read -r value
kubectl -n vault exec -i vault-0 -- vault kv patch secret/larkspur/dataroom "$1=-" <<<"$value" >/dev/null
kubectl -n larkspur rollout restart deployment/dataroom-blue deployment/dataroom-jobs
kubectl -n larkspur rollout status deployment/dataroom-blue
```

`kv patch` changes one key and leaves the others alone (`kv put` would replace all three). The `-` means: read the value from the
pipe, so it never stands in the list of running commands.

See the history:

```bash
kubectl -n vault exec vault-0 -- vault kv metadata get secret/larkspur/dataroom
```

There are two versions now. And with `vault kv rollback -version=1 secret/larkspur/dataroom`, you're back at the first one.

One thing to remember: `scripts/cluster.sh up` writes the values from your `larkspur.env` into the vault again.
