# Lab 53 stretch: a test for the data centre

`infra/terraform/cluster/tests/doors.tftest.hcl`:

```hcl
mock_provider "kind" {}

variables {
  project = "/nowhere"
}

run "only_this_computer_can_knock" {
  command = plan

  assert {
    condition = alltrue([
      for door in kind_cluster.this.kind_config[0].node[0].extra_port_mappings : door.listen_address == "127.0.0.1"
    ])
    error_message = "A door of the cluster is open to the whole network."
  }
}
```

```bash
scripts/cluster.sh tf cluster test
```

`mock_provider` puts a stand-in in the place of kind, so nothing is built, and the test takes a second or two. Change one
`127.0.0.1` in `main.tf` to `0.0.0.0` to see it fail, and change it back.
