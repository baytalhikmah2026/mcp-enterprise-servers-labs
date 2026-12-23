terraform {
  # The same drawer as for the cluster, but a notebook of its own.
  # The keys come from the environment: AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY.
  backend "s3" {
    bucket       = "terraform-state"
    key          = "eu/platform.tfstate"
    region       = "eu-central-1" # SeaweedFS has no regions, but the field must be there
    use_lockfile = true           # only one person at a time

    endpoints                   = { s3 = "http://127.0.0.1:8333" }
    use_path_style              = true
    skip_credentials_validation = true
    skip_metadata_api_check     = true
    skip_region_validation      = true
    skip_requesting_account_id  = true
    skip_s3_checksum            = true
  }
}
