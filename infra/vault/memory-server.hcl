# What the memory server may do in the vault: fetch a login for the memories. Nothing else.
path "database/creds/memory-writer" {
  capabilities = ["read"]
}
