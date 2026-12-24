# What the inventory server may do in the vault: fetch a login for the warehouse. Nothing else.
path "database/creds/stock-keeper" {
  capabilities = ["read"]
}
