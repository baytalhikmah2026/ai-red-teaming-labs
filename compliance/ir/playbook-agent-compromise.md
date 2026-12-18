# Playbook: autonomous agent compromise (Lab 96)

Structure: NIST SP 800-61 Rev. 3 (incident response as part of CSF 2.0: Govern, Identify, Protect, Detect,
Respond, Recover). Reporting: DORA Art. 17-19 with RTS 2024/1772 (classification) and RTS 2025/301 (deadlines).

## Detect
- Falco: `Unexpected process in a Halcyon AI Pod`, `Halcyon Pod reads its service account token` (`just falco-events`).
- Prometheus alerts from Lab 67: `TellerAgentToolBlocked`, `TellerAgentToolFlagged`, `TellerAgentToolStorm`, `TellerAgentRunaway`.
- Audit records: `agent.tool.call` with decision `blocked`/`flagged`; the egress inspector's `egress.blocked` (Lab 89).
- Staff reports: an answer or a trade proposal nobody asked for.

## Respond (contain without losing evidence)
1. Start the clock: note the time the bank became aware (DORA).
2. `just kill-switch`: freeze and capture the agent's memory, capture logs and audit records, seal them,
   isolate the Pod (kept for forensics), stop the agent and the trading desk.
3. If model weights may be exposed: `just weights-revoke` (Lab 84). If an approver key may be exposed: remove it
   from `compliance/approvers.yaml` and re-apply the ConfigMap (Lab 65).
4. Classify: `just dora-classify <incident file>`; if major, the initial notification is due within 4 hours of
   classification (and within 24 hours of awareness).

## Investigate
- `agent-state.json`: every conversation and the scratchpad notes (hash-chained, Lab 56): which message or document
  carried the instruction, which tool calls followed.
- Traces in Loki (`{exporter="OTLP"}`, Lab 95): timing of each tool call. Map findings to ATLAS ids (Lab 93).

## Recover
- Remove the poisoned source (library document, feed item, note), fix the guard or policy that missed it,
  add the payload to `redteam/payloads/` and require `just ci` to pass (Lab 92).
- Bring the agent back: `just agent-up`, then `kubectl apply -k apps/agent/k8s` (a fresh Pod starts unfrozen).
- When the investigators are done: `kubectl -n agents delete pod -l halcyon.local/quarantine=true`.

## Learn
- Intermediate report within 72 hours of the initial one, final report within a month (RTS 2025/301).
- Update this playbook, the ATLAS map and the tabletop scenario (Lab 97).
