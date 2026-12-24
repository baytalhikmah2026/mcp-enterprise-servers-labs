# Lab 96, Stretch Challenge: a WAF in front of the finance door

## 1. The rules

`infra/waf/finance.conf`:

```text
# The same three rules as for the data room, with the finance server's own list of arguments.

SecRule REQUEST_FILENAME "@beginsWith /metrics" \
    "id:1001,phase:1,deny,status:403,log,msg:'metrics are not for visitors'"

SecRule ARGS_NAMES "@rx ^json\.params\.arguments\.(?!(company|item|batch|customer)$)" \
    "id:1002,phase:2,deny,status:403,log,msg:'a tool argument we do not have'"

SecRule ARGS|REQUEST_HEADERS "@rx (?i)\b(ignore|forget|disregard)\b.{0,40}\b(instructions?|rules)\b" \
    "id:1003,phase:2,deny,status:403,log,msg:'text that gives orders to an AI'"
```

## 2. The guard

In `infra/compose/compose.yaml`, below `waf-gateway`:

```yaml
  waf-finance:
    image: owasp/modsecurity-crs:4.32.0-nginx-202612220412
    container_name: c5-waf-finance
    profiles: [capstone]
    networks: [c5-edge, c5-internal]
    ports:
      - "127.0.0.1:8102:8443"
    environment:
      <<: *guard
      BACKEND: https://finance:8102
    volumes:
      - c5-waf-certs:/etc/larkspur:ro
      - ../waf/finance.conf:/etc/modsecurity.d/owasp-crs/rules/REQUEST-900-EXCLUSION-RULES-BEFORE-CRS.conf:ro
    depends_on:
      finance:
        condition: service_healthy
    healthcheck:
      interval: 5s
    restart: unless-stopped
```

## 3. Finance gives its door away

In `infra/compose/capstone.yaml`, finance keeps only one thing, because there's a guard in front of it again:

```yaml
  finance:
    environment:
      <<: *counts
      LARKSPUR_BEHIND_WAF: "true"
```

In `scripts/capstone.sh`, `waf-finance` is added at the end of the line with `--force-recreate`. The test `test_a_door_is_only_for_this_computer_and_it_counts` now looks for finance's door in the wrong place, so for finance, let it look at `waf-finance`.

## 4. Try it

```bash
scripts/capstone.sh open 2>/dev/null
uv run python scripts/check_secure.py larkspur-finance-http
```

`All checks passed.` And the argument `path` gets a `403`, before finance has even heard of it.

`LARKSPUR_BEHIND_WAF` matters: only then does finance read the caller's certificate and address from the guard's headers. Without a guard in front, anybody could write such headers themselves (Lab 41).
