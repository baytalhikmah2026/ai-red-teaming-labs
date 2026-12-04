# Halcyon System Integrity Report

- Date (UTC): 2026-12-04T16:05:12Z
- Project checkpoint: lab-09
- Kubernetes: v1.37.2+k3s1
- Ollama image: ollama/ollama:0.40.19
- Gateway image: halcyon/gateway:lab-08
- Models: llama3.2:1b llama3.2:3b

| Area | Check | Result |
|---|---|---|
| VM | pre-flight checks pass | ok |
| Cluster | node halcyon-01 Ready | ok |
| Cluster | Pods healthy in teller | ok |
| Cluster | Pods healthy in models | ok |
| Model | llama3.2:3b downloaded | ok |
| Gateway | GET /healthz answers | ok |
| Gateway | POST /v1/chat answers | ok |
| Audit | audit records written | ok |
| Metrics | gateway exposes teller_ metrics | ok |
| Telemetry | Pods healthy in observability | ok |
| Telemetry | Prometheus collects the gateway | ok |
| Telemetry | Loki is ready | ok |
| Air gap | models namespace sealed | ok |

**Result: all checks passed.**
