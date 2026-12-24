terraform {
  required_version = "~> 1.17"

  required_providers {
    helm = {
      source  = "hashicorp/helm"
      version = "3.3.0"
    }
  }
}

# Helm installs ready-made packages ("charts") into the cluster that the other folder has built.
provider "helm" {
  kubernetes = {
    config_path = pathexpand("~/.kube/larkspur-${var.region}")
  }
}
