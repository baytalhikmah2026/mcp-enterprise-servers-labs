variable "vault_root" {
  description = "The administrator's token for our practice vault"
  type        = string
  sensitive   = true
}

# The vault, in dev mode: it keeps everything in memory, and forgets it when it stops. Good for learning, never for real secrets.
resource "helm_release" "vault" {
  count            = local.headquarters ? 1 : 0
  name             = "vault"
  chart            = "vault"
  repository       = "https://helm.releases.hashicorp.com"
  version          = "0.35.0"
  namespace        = "vault"
  create_namespace = true
  depends_on       = [helm_release.ztunnel]

  values = [yamlencode({
    server = {
      dev         = { enabled = true, devRootToken = var.vault_root }
      extraLabels = { "istio.io/dataplane-mode" = "ambient" } # keys travel through the encrypted tunnel, too
      resources   = { requests = { cpu = "10m", memory = "80Mi" } }
    }
    # The messenger: sees new pods with a note for it, and gives them a helper that fetches their keys.
    injector = {
      resources     = { requests = { cpu = "10m", memory = "32Mi" } }
      agentDefaults = { cpuRequest = "10m", memRequest = "32Mi" }
      webhook = {
        failurePolicy     = "Fail" # no messenger, no new pod: better than a pod without its keys
        namespaceSelector = { matchLabels = { "kubernetes.io/metadata.name" = "larkspur" } }
      }
    }
  })]
}
