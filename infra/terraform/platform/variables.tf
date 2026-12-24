variable "region" {
  description = "Which site this is: eu or us"
  type        = string
}

locals {
  headquarters = var.region == "eu" # only here: the meter, the hand on the dial, and the vault
}
