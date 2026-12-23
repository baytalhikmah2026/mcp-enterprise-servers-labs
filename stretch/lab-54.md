# Lab 54 stretch: look before you leap

`kubectl diff` compares what you're about to apply with what's running. In `scripts/deploy.sh`, right after the line with `PLACE=`:

```bash
if [ "${1:-}" = --preview ]; then
  kubectl kustomize --load-restrictor LoadRestrictionsNone "$PLACE" | kubectl diff -f - || true # "different" counts as an error
  exit
fi
```

Try it: change `memory: 256Mi` to `memory: 200Mi` in `infra/k8s/base/dataroom.yaml`, and run `scripts/deploy.sh --preview`:

```text
-            memory: 256Mi
+            memory: 200Mi
```

The line with `generation` changes, too. That's Kubernetes' own counter. Put the value back afterwards.

A change in `policies/data.json` looks different: a new ConfigMap appears, with another fingerprint in its name, and the Deployment
points to it. That's how a new rule reaches every copy, without anyone having to remember a restart.
