# Lab 29 stretch: keep a whole neighbourhood out

In `infra/waf/before-crs.conf`:

```apache
# Addresses we don't want to hear from. 203.0.113.0/24 is set aside for examples; nobody real lives there.
SecRule REMOTE_ADDR "@ipMatch 203.0.113.0/24" \
    "id:1004,phase:1,deny,status:403,log,msg:'an address on our deny list'"
```

To see it work, you need an address that the rule matches, and that's yours. Ask the WAF what it sees:

```bash
docker logs c5-waf 2>&1 | grep -o '"client_ip":"[^"]*"' | sort | uniq -c
```

Put that address into the rule for a moment (`"@ipMatch 203.0.113.0/24,172.18.0.1"`, with your own number),
restart the WAF, and `scripts/check_secure.py` fails: you've locked yourself out. Take it out again and restart.

With many addresses, use `@ipMatchFromFile` and a list in a file of its own.

Two limits to know. Addresses change hands and are cheap to rent, so such a list slows visitors down and stops
nobody for good. And behind another proxy, `REMOTE_ADDR` is the proxy's address, for everybody.
