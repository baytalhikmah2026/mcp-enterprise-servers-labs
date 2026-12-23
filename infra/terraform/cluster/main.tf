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

      # The two front doors, at the same addresses as always: the data room and the gateway.
      extra_port_mappings {
        container_port = 30101
        host_port      = 8101
        listen_address = "127.0.0.1"
      }
      extra_port_mappings {
        container_port = 30107
        host_port      = 8107
        listen_address = "127.0.0.1"
      }

      # The deal's documents, only for reading.
      extra_mounts {
        host_path      = "${var.project}/dataroom"
        container_path = "/larkspur/dataroom"
        read_only      = true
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
