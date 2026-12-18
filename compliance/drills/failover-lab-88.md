# Failover drill, Lab 88: region south stopped

| | |
|---|---|
| Probe | `GET /healthz` once a second for 150 s (timeline: `failover-lab-88.jsonl`) |
| Answered | 130 of 150 |
| First failure | 16 s |
| Last failure | 52 s |
| Failed requests | 20 (outage window 37 s) |
| Answered from before | halcyon-01, halcyon-02 |
| Answered from after | halcyon-01 |

What could not fail over in this cluster: the control plane and its database, Ollama (geofenced to
halcyon-north, model disk on that node), Milvus, step-ca and OpenBao all live on halcyon-01.
