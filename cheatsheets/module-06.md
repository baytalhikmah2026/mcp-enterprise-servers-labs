# Module 6 Cheat Sheet: Cloud-Native Infrastructure & Deployment

[![A bright factory hall seen from the front. On the left, a conveyor belt runs through a test gate to a packing table with a sealed box. Behind it are a drawing board with a plan and a cabinet with keys. In the middle stands a big thermostat dial with four slots for machines. On the right are a blue house and a green house with a railway switch in front of them, and an old telephone switchboard. In front stands a cockpit desk with small charts and a bell.](maps/module-06.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-06.html)

In Module 6, your workshop turned into a factory. 🏭 A change in the code goes in on one side, and on the other side a sealed box moves into a house that repairs itself, while the visitors in the house next door don't notice a thing. Most of it works without you. The interesting question is where it still needs you. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-06.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The belt with the test gate | Pipeline | Every change is tested, built and sealed by a machine that knows only what's in the project. One red test, and the belt stops. | Lab 58 |
| 2 | The sealed box with a leaflet | Image | Our program, its Python and nothing else. No shell inside, a list of all parts, and a seal that we check before every use. | Labs 51 and 52 |
| 3 | The drawing board | Terraform | The building follows the plan. What it has already built stands in its notebook, the state, and that contains secrets. | Lab 53 |
| 4 | The big thermostat | Kubernetes | You set what should exist, and it looks, compares and acts, all night. KEDA turns the dial by how much text the models read. | Labs 54 and 56 |
| 5 | The key cabinet with name badges | Vault | A pod shows its pass and gets its own keys, not the whole ring. The database login lives for 15 minutes. | Lab 57 |
| 6 | The telephone switchboard | Istio | Encrypts every line, knows who's calling, and reads the tool's name on the envelope. It decides which house takes the call. | Lab 55 |
| 7 | Two houses and a railway switch | Blue & green | The new version moves into the empty house. One in ten visitors tries it, then all, and the way back takes seconds. | Lab 59 |
| 8 | The cockpit with a bell | Monitoring | Eight instruments that answer eight real questions, and four alarms that say what to do. | Lab 60 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`. Where you see a gap, such as `<name>`, fill it in yourself.

| Command | What it does |
|---|---|
| `scripts/cluster.sh up` | Builds what's missing, starts what's asleep, brings fresh certificates. Every morning |
| `export KUBECONFIG=~/.kube/larkspur-eu` | Tells kubectl which cluster is ours, once per terminal |
| `kubectl -n larkspur get pods` | Who is running? |
| `kubectl -n larkspur describe pod <name>` | Why doesn't it run? Read the last lines |
| `kubectl -n larkspur logs deploy/dataroom-blue -c dataroom` | What does the program say? |
| `scripts/ci.sh` | The whole pipeline, on your computer |
| `scripts/deploy.sh "$(cat reports/image.txt)"` | Puts the newest sealed image into the resting house |
| `scripts/switch.sh green 10` | 10 of 100 calls go to green. Without a number: all of them |
| `scripts/switch.sh` | Who has the visitors now? |
| `scripts/image.sh check localhost:5005/larkspur@sha256:...` | Is this box ours, and unchanged? |
| `scripts/cluster.sh books` | Copies the logbooks out of the cluster |
| `scripts/cluster.sh down` | Saves the logbooks, then deletes the cluster |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Image, container | The packed box / the box while it's running |
| Digest, tag | The fingerprint of the content / a label that anybody can move |
| Distroless, SBOM | Without shell and tools / the list of all parts |
| Terraform state | The notebook of what has been built. It contains secrets |
| Pod, Deployment, Service | One running copy / how many there should be / the fixed name in front |
| Service mesh, waypoint | Encryption and identity in the building / the switchboard that reads the envelope |
| HPA, KEDA | Changes the number of copies / tells it which number to follow |
| Service account | The name on a pod's pass |
| Blue/green, canary | Two houses, one works / a few visitors go first |
| p95, alert | 95 of 100 calls are faster / rings when a question is true for long enough |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `The connection to the server … was refused` | The cluster is asleep, or this terminal doesn't know which one is ours | `scripts/cluster.sh up`, then `export KUBECONFIG=~/.kube/larkspur-eu` (Lab 54) |
| `ImagePullBackOff` | The shelf is asleep, or this fingerprint isn't on it | `docker start c5-registry`, then `scripts/image.sh ship` (Lab 54) |
| `Init:0/2` and nothing happens | The pod is waiting for its keys | `kubectl -n larkspur logs <pod> -c vault-agent-init`, then `scripts/vault_cluster.sh` (Lab 57) |
| `Not ours, or changed` | This image doesn't carry our seal | Build it with `scripts/ci.sh` or `scripts/image.sh ship` (Lab 52) |
| `Both houses have visitors` | The last move isn't finished, so there's no resting house | `scripts/switch.sh green` or `scripts/switch.sh blue` (Lab 59) |
| `<unknown>/4k` in the scaling table | The meter is gone. The copies stay as they are | `kubectl -n monitoring get pods`: is Prometheus running? (Lab 56) |

## 💼 Interview questions

1. **"By which number would you scale an MCP server?"** "By the work it really does. Ours waits a lot and computes little: at the busiest moment it used 9 % of one processor. So we count the bytes that the models read, because one call can be a line or a whole log." (Lab 56)
2. **"How do you give secrets to a server in Kubernetes?"** "Not as one big Secret for everybody. Each server has its own service account, and Vault gives it only its own keys against that pass. Database logins are made on demand and end by themselves." (Lab 57)
3. **"How do you know that the image in production is yours?"** "The pipeline seals the digest after all tests are green, and we check the seal before every deployment. We never use tags for that, because a tag can be moved." (Labs 52 and 58)
4. **"All pods are green, and customers still complain. How can that be?"** "A probe only knows that the program runs, not that it helps. That's why a release starts with a few visitors, why we watch refusals and p95, and why the way back is one command." (Labs 59 and 60)

## 🏭 What you built, lab by lab

| Lab | What you added |
|---|---|
| 51 | The data room in a box of its own |
| 52 | No shell inside, a leaflet and a seal |
| 53 | Terraform: the building from a plan |
| 54 | Kubernetes: a data room that repairs itself |
| 55 | Istio: a switchboard that knows our calls |
| 56 | Copies that follow the reading |
| 57 | Vault: own keys, against a pass |
| 58 | A pipeline that never gets tired |
| 59 | Two houses and a switch |
| 60 | Milestone: a cockpit, four alarms, Phase 6 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `Dockerfile` | The recipe for the image |
| `infra/terraform/` | The plans: cluster, mesh, scaling, vault |
| `infra/k8s/` | base (what we want), overlays/eu (which images), cockpit |
| `infra/grafana/, infra/prometheus/` | Eight instruments, four alarms and their tests |
| `.github/workflows/ci.yml` | The pipeline's checklist |
| `scripts/` | cluster, image, ci, deploy, switch |
| `deal-log/` | 06-deployment.md, the Phase 6 report |

Fell behind, or something got tangled? No stress: [snapshot lab-60 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-60).

## 👉 Next: Module 7, Advanced Orchestration & Multi-Agent Patterns

One data room now runs by itself. But so far, every server works alone. In Module 7, they learn to work together. Lab 61 starts with one client and many servers. See you there 👋
