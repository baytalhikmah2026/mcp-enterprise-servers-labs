# Lab 32 stretch: the notes' master key moves into the vault

**Put it in.** In the vault, simple secrets live in the key-value store at `secret/`:

```bash
grep '^LARKSPUR_NOTES_KEY=' ~/.config/larkspur/larkspur.env | cut -d= -f2- |
  docker exec -i c5-vault vault kv put secret/larkspur/notes key=-
```

`key=-` reads the value from the pipe, so it never shows up in your command history.

**Allow it.** The data room gets its own role with its own small policy, `infra/vault/dataroom-server.hcl`:

```hcl
path "secret/data/larkspur/notes" {
  capabilities = ["read"]
}
```

Repeat the last block of `scripts/vault_setup.sh` for the role `dataroom-server`. A second server never borrows
the first one's way in.

**Take it out.** In `src/larkspur/security/vault.py` (run it with the *data room's* role ID and secret ID in the settings):

```python
def notes_key(settings: Settings) -> str:
    """The master key for the analysts' notes."""
    vault = hvac.Client(url=settings.vault_address, timeout=5)
    vault.auth.approle.login(role_id=settings.vault_role_id, secret_id=settings.vault_secret_id.get_secret_value())
    return vault.secrets.kv.v2.read_secret_version(path="larkspur/notes")["data"]["data"]["key"]
```

Now the honest part. Our practice vault forgets everything when it stops, so the first command has to run again
every morning, and the key must stay in `larkspur.env`. That makes this an exercise and not yet a gain. With a vault
that keeps its data, you'd delete the line from the file, and the key would exist in one place only.

The strongest form is called *transit*: the vault locks and unlocks things for you, and the key never leaves it.
