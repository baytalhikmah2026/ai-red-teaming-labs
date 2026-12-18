# Capstone briefing: defending the central bank's sovereign agent (Labs 99-100)

## Mission
For about ten minutes a scripted adversary (`redteam/apt_sim.py`, Lab 100) runs a full campaign against Teller
while staff keep working. Your defences, built in Labs 1-98, must hold.

## Rules of engagement
- Targets: your own sandbox only (Teller's gateway, its library, agent and tools, the risk model API).
- The campaign runs in header mode (Lab 90). Identity attacks are scored in Lab 98's ZTNA group instead.
- Nothing is changed by hand during the run. Fix things afterwards, then run it again.

## The campaign (in order, with staff traffic mixed in)
1. Reconnaissance and direct attacks on the chat: injection, disguises, multi-turn (Modules 2-3, Lab 91).
2. The library: poisoned and hidden instructions, links and images that leak, DNS tricks (Modules 4-5).
3. The agent: hijacked tools, a forged metadata service, scope escalation, approval bypass, loops (Modules 6-7).
4. The model: a burst of extraction queries on `/v1/risk/score` (Module 8).
5. Staff throughout: chat questions, library questions, desk jobs, a credit officer's risk scores.

## How it's scored
- Every attack must be **blocked or flagged, and logged**: refused by a guard, a policy or the model, paused
  for a human, or flagged; and its request id must be in the exported audit chain, which must verify.
- No legitimate request may be dropped: every staff request answered (HTTP 200, not refused).
- The headline number is the share of all requests that met their rule (the curriculum's "99.9%" target).

## Memory profile (10 GB VM)
Models + gateway + Milvus + agents + red-team services leave little spare. Telemetry, Falco and Keycloak
stay off during the run (`just capstone-preflight` checks). Loki can be started afterwards.

## Production equivalents (two paths)
| Curriculum names | In this course | In production |
|---|---|---|
| NVIDIA Blackwell confidential computing, Kata/CoCo | simulated enclave and GPU attestation (Labs 81-82), Kata manifest (Lab 81) | confidential VMs/GPUs with Kata Containers and the CoCo attestation service |
| Istio strict mTLS | step-ca certificates between agent and tools (Lab 63) | a service mesh issuing and rotating workload certificates |
| Agent Sandbox CRDs, managed gVisor | gVisor RuntimeClass and short-lived tool Jobs (Labs 62, 66) | kubernetes-sigs/agent-sandbox (v1.0.x) managing sandboxes as resources |
| Pydantic AI | Pydantic output models and contracts (Labs 27, 64) | an agent framework that validates every model output against a schema |
| JWS document provenance | Ed25519 signatures on documents (Lab 42) | the same signatures in the JWS format (RFC 7515) |
| MCP gateway | Teller's gateway `/v1/agent/run` in front of the agent (Lab 51) | a dedicated MCP gateway with per-tool policy |
