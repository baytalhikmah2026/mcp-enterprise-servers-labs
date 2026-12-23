# The mesh, in four parts. We ask for little memory: the usual values are meant for big clusters.
locals {
  istio = {
    repository = "https://blob.istio.io/istio-release/charts"
    version    = "1.32.2"
    namespace  = "istio-system"
  }
  little = {
    requests = { cpu = "10m", memory = "40Mi" }
  }
}

# 1. The vocabulary: new kinds of things that Kubernetes should understand
resource "helm_release" "istio_base" {
  name             = "istio-base"
  chart            = "base"
  repository       = local.istio.repository
  version          = local.istio.version
  namespace        = local.istio.namespace
  create_namespace = true
}

# 2. The office: hands out an ID to every pod, and tells all the others the rules
resource "helm_release" "istiod" {
  name       = "istiod"
  chart      = "istiod"
  repository = local.istio.repository
  version    = local.istio.version
  namespace  = local.istio.namespace
  depends_on = [helm_release.istio_base]

  values = [yamlencode({
    profile          = "ambient"
    autoscaleEnabled = false
    resources        = { requests = { cpu = "10m", memory = "100Mi" } }
  })]
}

# 3. The electrician: leads every pod's line into the mesh
resource "helm_release" "istio_cni" {
  name       = "istio-cni"
  chart      = "cni"
  repository = local.istio.repository
  version    = local.istio.version
  namespace  = local.istio.namespace
  depends_on = [helm_release.istiod]

  values = [yamlencode({ profile = "ambient", resources = local.little })]
}

# 4. The tunnel: one small program per node that encrypts everything between pods
resource "helm_release" "ztunnel" {
  name       = "ztunnel"
  chart      = "ztunnel"
  repository = local.istio.repository
  version    = local.istio.version
  namespace  = local.istio.namespace
  depends_on = [helm_release.istio_cni]

  values = [yamlencode({ resources = local.little })]
}
