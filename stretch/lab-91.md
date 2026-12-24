# Lab 91, Stretch Challenge: a token that opens only one door

At the moment, one token opens both rooms, because `dataroom:read` names both addresses. If somebody in the US loses their token, it works in the EU, too. So the second door gets a right of its own.

## 1. The sign-in office learns a new right

In `infra/keycloak/orrinmoor-realm.json`, copy the whole block of the scope `dataroom:read`, paste it below, and change the copy:

```json
{
  "name": "dataroom-us:read",
  "description": "Read the documents at the site in the US",
  "protocol": "openid-connect",
  "attributes": {
    "include.in.token.scope": "true",
    "display.on.consent.screen": "true",
    "consent.screen.text": "Read the documents at the site in the US"
  },
  "protocolMappers": [
    {
      "name": "for localhost:8117",
      "protocol": "openid-connect",
      "protocolMapper": "oidc-audience-mapper",
      "config": { "included.custom.audience": "https://localhost:8117/mcp", "access.token.claim": "true" }
    }
  ]
}
```

Take the mapper `for localhost:8117` out of `dataroom:read`, and add `"dataroom-us:read"` to the `optionalClientScopes` of `larkspur-agent`. Then `docker compose -f infra/compose/compose.yaml --profile auth up -d --force-recreate --wait keycloak`.

## 2. The server asks for it

In `src/larkspur/settings.py`:

```python
    dataroom_scope: str = "dataroom:read"
```

In `src/larkspur/servers/dataroom.py`, `token_rules(settings)` becomes:

```python
token_rules(settings, settings.dataroom_scope, "dataroom:write")
```

and the overlay of the US gets one more line under `env`:

```yaml
- {name: LARKSPUR_DATAROOM_SCOPE, value: "dataroom-us:read"}
```

## 3. The agent knows which right belongs to which door

In `src/larkspur/network.py`, at the top of `scopes_for`:

```python
    if urlsplit(address).port == 8117:
        return ["dataroom-us:read"]
```

Build and bring it over: `scripts/image.sh ship`, then `REGION=us scripts/deploy.sh "$(cat reports/image.txt)"`.

**Why is that better?** A token is like a key card. If one card opens every office of the company, the most careless office decides how safe all the others are.
