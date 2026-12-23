# Lab 52 stretch: ask the sealed list

```bash
cosign verify-attestation --key infra/signing/cosign.pub --rekor-threshold=0 --type spdxjson "$(cat reports/image.txt)" 2>/dev/null |
  jq -r '.payload' | base64 -d | jq -r '.predicate.packages[] | select(.name == "cryptography") | .name + " " + .versionInfo'
```

`cosign` first checks the seal, and prints the statement only if it's right. With a wrong seal, it prints nothing, so `jq` has nothing to
read, and you get no answer instead of a wrong one.

On that evening in the news, change the name in `select(...)`. To search for a part of a name, use `select(.name | test("crypt"))`.
