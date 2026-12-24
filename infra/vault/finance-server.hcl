# What the finance server may do in the vault: fetch a login for the database, and one for its copy. Nothing else.
path "database/creds/finance-reader" {
  capabilities = ["read"]
}
path "database/creds/finance-reader-us" {
  capabilities = ["read"]
}
