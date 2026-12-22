# What the finance server may do in the vault: fetch a database login. Nothing else.
path "database/creds/finance-reader" {
  capabilities = ["read"]
}
