# The meter: collects the numbers that our programs count, every 15 seconds.
resource "helm_release" "prometheus" {
  count            = local.headquarters ? 1 : 0
  name             = "prometheus"
  chart            = "prometheus"
  repository       = "https://prometheus-community.github.io/helm-charts"
  version          = "31.3.1"
  namespace        = "monitoring"
  create_namespace = true
  depends_on       = [helm_release.ztunnel]

  values = [yamlencode({
    server = {
      global           = { scrape_interval = "15s", evaluation_interval = "15s" }
      retention        = "2h"                                      # today's numbers are enough for us
      persistentVolume = { enabled = false }                       # and they may go with the pod
      podLabels        = { "istio.io/dataplane-mode" = "ambient" } # our floor only talks to pods with an ID
      resources        = { requests = { cpu = "10m", memory = "150Mi" } }
    }
    configmapReload = { prometheus = { resources = { requests = { memory = "10Mi" } } } }

    serverFiles = { "alerting_rules.yml" = yamldecode(file("${path.module}/../../prometheus/alerts.yaml")) }

    # We only want to read pods that ask for it, with a note on the pod. The chart would read the whole cluster.
    scrapeConfigs = { for job in [
      "kubernetes-api-servers", "kubernetes-nodes", "kubernetes-nodes-cadvisor", "kubernetes-service-endpoints",
      "kubernetes-service-endpoints-slow", "prometheus-pushgateway", "kubernetes-services", "kubernetes-pods-slow",
    ] : job => { enabled = false } }
    alertmanager             = { enabled = false }
    kube-state-metrics       = { enabled = false }
    prometheus-node-exporter = { enabled = false }
    prometheus-pushgateway   = { enabled = false }
  })]
}

# The hand on the dial: asks the meter, and tells Kubernetes how many copies we need.
resource "helm_release" "keda" {
  count            = local.headquarters ? 1 : 0
  name             = "keda"
  chart            = "keda"
  repository       = "https://kedacore.github.io/charts"
  version          = "2.21.2"
  namespace        = "keda"
  create_namespace = true
  depends_on       = [helm_release.prometheus]

  values = [yamlencode({
    webhooks = { enabled = false } # checks our files while we save them; nice to have, but another program
    resources = {
      operator     = { requests = { cpu = "10m", memory = "60Mi" } }
      metricServer = { requests = { cpu = "10m", memory = "60Mi" } }
    }
  })]
}
