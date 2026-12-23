# Lab 55 stretch: nobody writes any more

`infra/k8s/base/no-new-notes.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: no-new-notes
spec:
  action: DENY
  targetRefs:
    - {group: "", kind: Service, name: dataroom}
  rules:
    - when:
        - {key: "request.headers[mcp-name]", values: [write_note]}
```

```bash
kubectl -n larkspur apply -f infra/k8s/base/no-new-notes.yaml
uv run python scripts/call_tool.py --write write_note name=late text=hello
uv run python scripts/call_tool.py list_documents | head -1
```

The first call is `stopped on the way, before the tool ran`, the second one works. No server was touched, and nothing was restarted.

Could somebody get around it with another name on the envelope? No: the data room compares the envelope with the letter, and refuses
if they don't match.

When the legal department calls again:

```bash
kubectl -n larkspur delete -f infra/k8s/base/no-new-notes.yaml
```
