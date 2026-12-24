# Module 3 Cheat Sheet: Transport & Authentication

[![An office building seen from the front. On the left a gate with a barrier and a guard. Behind it an office that prints badges, then a reception desk with a large key card. In front a turnstile with a jar of gold coins. On the right a robot reading a contract under a board of tools, and a safe with a key cabinet. In the front corner a figure in a dark hood holds a checklist.](maps/module-03.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-03.html)

Module 3 moved your data room into a proper office building. 🏢 There's a gate with a guard, an office that prints badges, a reception for key cards, and a turnstile with a jar of coins. The notes lie in a safe. And one friendly burglar tries all the doors. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-03.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The guard at the gate | WAF and mutual TLS | The only way in, port 8101. Every caller shows a certificate, and `c5-waf` reads each message before the data room does. | Labs 22 and 29 |
| 2 | The badge office | Certificates | `c5-step-ca` signs certificates for one working day. A lost one goes on the revocation list. | Lab 23 |
| 3 | The key cards | Tokens | Keycloak signs a token: who is calling, for which server, with which rights. It's valid for five minutes. | Labs 24 and 25 |
| 4 | The turnstile | Rate limit | Each caller has a bucket of 20 coins, and 5 new ones a second. When it's empty: 429, and wait a moment. | Lab 26 |
| 5 | The reader without a pen | Guards for the AI | The task decides which tools the agent has. A document can ask for anything. What isn't on the board can't be used. | Lab 27 |
| 6 | The safe and the key cabinet | Locked notes | Each note has a data key of its own, and the master key locks the data keys. A new master key changes no note. | Lab 28 |
| 7 | The friendly burglar | Red team | 17 attacks and one honest call, on your own data room only. Run it after every change to a lock. | Lab 30 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `scripts/open_up.sh` | First, each morning: services, new certificates, the data room behind its gate, and a check |
| `uv run python scripts/check_secure.py` | Is everything locked, and does the front door still work? |
| `uv run python scripts/call_tool.py list_documents` | Calls one tool the honest way |
| `uv run python scripts/partner_filing.py --login halvenwick` | Signs you in through the browser, and asks the partner |
| `uv run python scripts/waf_log.py 10m` | What the guard has refused in the last ten minutes |
| `docker logs --since 10m c5-dataroom` | The data room's own log lines |
| `LARKSPUR_LOG_LEVEL=error uv run python scripts/injection_trial.py --notes` | Lets the planted contract try its luck |
| `scripts/redteam.sh` | All 17 attacks; the result goes to `reports/redteam.txt` |
| `uv run pytest -q` | The 58 everyday tests, no services needed |
| `docker compose -f infra/compose/compose.yaml --profile '*' stop` | Closing time: stops every service and keeps the data |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Mutual TLS, CA | Both sides show a certificate / the office that signs them |
| Revocation list | The certificates that no longer count, although they haven't expired |
| Issuer, audience, scope | Who signed the token / which server it's for / what it allows |
| PKCE, token exchange | A fresh secret for each sign-in / a small token in return for a big one |
| Token bucket, 429 | Coins for a burst, refilled slowly / "one moment, please" |
| Prompt injection | Text in a document that gives orders to an AI |
| Envelope encryption | A data key for each file, and a master key that locks the data keys |
| WAF, false positive | A guard that reads web requests / an honest one that looks like an attack |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| Yesterday it worked, and today nobody gets in | The certificates were good for one working day | Run `scripts/open_up.sh` (Labs 23 and 29) |
| 401, `Invalid issuer` in the log | The address of Keycloak differs, or it isn't running | Use `localhost`, not `127.0.0.1`, and look at `docker ps` (Lab 24) |
| `'unauthorized_client'` | The agent's secret and Keycloak's don't match | Look for a second line in `larkspur.env`, then create Keycloak again (Lab 24) |
| 403, although your call is honest | One of the guard's rules took it for an attack | Find the rule with `scripts/waf_log.py`, and make a narrow exception (Lab 29) |
| 502 from the gate | The gate can't reach the data room, or doesn't trust it | Run `scripts/open_up.sh`, it starts both in the right order (Lab 29) |

## 💼 Interview questions

1. **"What does mutual TLS give you, and what does it leave open?"** "It encrypts the line and proves which machine is calling. It says nothing about the person or their rights, so I check a token for this server on top." (Labs 22 and 24)
2. **"How do you protect an agent from prompt injection?"** "I assume that the model can be fooled. The task gets only the tools it needs, and everything that changes something is checked again, outside the model." (Lab 27)
3. **"Why not pass the user's token on to a partner?"** "The partner could use it everywhere the user can. I exchange it for one that's made for the partner and has a single right." (Lab 25)

## 🏢 What you built, lab by lab

| Lab | What you added |
|---|---|
| 21 | The data room gets an address: Streamable HTTP |
| 22 | Encrypted lines, and a certificate on both sides |
| 23 | A CA of your own, one-day certificates, a revocation list |
| 24 | Keycloak, signed tokens, rights for reading and writing |
| 25 | Sign-in through the browser, a token swap for the partner |
| 26 | Coins per caller, and a client that waits |
| 27 | A planted contract, and four guards |
| 28 | Every note in a safe, with a master key you can change |
| 29 | A guard at the gate, and no other way in |
| 30 | Milestone: red team, ZAP scan, Phase 3 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `src/larkspur/security/` | tls, auth, exchange, ratelimit, guards, crypto |
| `src/larkspur/client/` | agent, login, patient |
| `infra/` | certs, keycloak, waf, compose, mcp |
| `scripts/` | open_up, certs, check_secure, call_tool, waf_log, redteam, scan |
| `tests/redteam/` | 17 attacks and one honest call |
| `deal-log/` | 03-security.md, the Phase 3 report |

Fell behind, or something got tangled? No stress: [snapshot lab-30 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-30).

## 👉 Next: Module 4, Enterprise Data Integration

The building is safe, so the valuable things may move in: databases, search, files and streams. Lab 31 starts with SQL. See you there 👋
