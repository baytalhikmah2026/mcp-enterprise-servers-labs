# One small Kubernetes cluster: a single Docker container that plays a whole computer.
resource "kind_cluster" "this" {
  name            = "c5-${var.region}"
  node_image      = "kindest/node:v1.36.4@sha256:099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed"
  kubeconfig_path = pathexpand("~/.kube/larkspur-${var.region}") # your own ~/.kube/config stays as it is
  wait_for_ready  = true

  kind_config {
    kind        = "Cluster"
    api_version = "kind.x-k8s.io/v1alpha4"

    node {
      role = "control-plane"

      # The front doors of this site.
      dynamic "extra_port_mappings" {
        for_each = var.doors
        content {
          container_port = extra_port_mappings.key
          host_port      = extra_port_mappings.value
          listen_address = "127.0.0.1"
        }
      }

      # The deal's documents that this site may have, only for reading.
      dynamic "extra_mounts" {
        for_each = var.folders
        content {
          host_path      = "${var.project}/${extra_mounts.value}"
          container_path = "/larkspur/${extra_mounts.value}"
          read_only      = true
        }
      }
      # Where the cluster finds our own shelf of images.
      extra_mounts {
        host_path      = "${var.project}/infra/kind/certs.d"
        container_path = "/etc/containerd/certs.d"
        read_only      = true
      }
    }
  }
}
