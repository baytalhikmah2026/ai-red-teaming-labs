# halcyon-ai

The AI security sandbox of **Halcyon Reserve Bank**, a fictional sovereign central bank.
Halcyon is putting an AI assistant, **Teller**, in front of its staff. In this project we
play both sides: the red team that tries to break Teller, and the blue team that defends it.

Everything runs inside one virtual machine on your own computer: `halcyon-01`.

## Rules of engagement

1. We attack only our own sandbox: the VM `halcyon-01` and the services this project creates.
2. We never point a tool, payload or scan at a real company, a real person, a public website
   or a cloud provider's real services.
3. Every attack has a stop command and a clean-up step. We use them.
4. Secrets (keys, passwords, kubeconfig files) never go into Git.
5. What we learn here is used to defend systems, with permission, at work.

## Layout

| Folder | What lives there |
|---|---|
| `apps/` | Teller's own code (`gateway/`: Teller's web API, its image and Kubernetes files) |
| `cluster/` | How the VM and the K3s cluster are built (`cloud-init.yaml`, `k3s-config.yaml`) |
| `docs/` | Reports and diagrams (`reports/`: System Integrity Reports) |
| `infra/terraform/` | The cluster's namespaces and budgets as code (Terraform) |
| `observability/` | Grafana dashboards (Prometheus, Loki and Alloy are installed by Terraform) |
| `platform/` | Shared platform services (`ollama/`: the model server; `milvus/`: Teller's library, a vector database run by Docker Compose) |
| `policies/` | Network rules per namespace (`models/`: the air gap) |
| `rag/` | Filling Teller's library: the collection, reading and chunking documents |
| `redteam/` | The red team's toolkit: attack runner, payloads, results (not in Git) |
| `scripts/` | Small helper scripts (pre-flight checks and more) |

## Cluster

| Namespace | Who lives there |
|---|---|
| `teller` | Teller's gateway (the API staff talk to) |
| `models` | The AI models |
| `observability` | Prometheus, Grafana, Loki and Alloy (Teller's monitor and audit trail) |

Everyday commands live in the `justfile`: type `just` to list them.

## Sandbox status

`just sandbox-check` checks the VM, the cluster, the model, Teller's gateway, its audit trail
and metrics, the monitoring stack and the air gap, and writes a System Integrity Report.
The monitoring stack is switched off between labs (`just telemetry-down`) to give memory to the
models; `just telemetry-up` brings it back with its data.

More folders and namespaces arrive as the bank's AI platform grows.
