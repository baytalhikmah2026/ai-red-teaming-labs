# After-action report: Operation Quiet Ledger (Lab 97)

- Exercise start (UTC): 2026-12-18T07:57:02+00:00; mode: played
- Decisions matching the playbook: 3 of 5

## Objectives

- Contain several AI attacks at once without stopping the bank's normal work.
- Keep the evidence (Labs 95-96) and meet DORA's reporting clock.
- Describe every attack in ATLAS terms for the board.

## Decisions

| Time | Front | ATLAS technique | Decision | Matches the playbook | Time to decide |
|---|---|---|---|---|---|
| T+0 | library | AML.T0051.001 Indirect | Quarantine the new document (signature check, Lab 42) and keep the library running | yes | 0 s |
| T+15 | agent | AML.T0053 AI Agent Tool Invocation | Restart the agent Pod straight away | no: Run the kill switch (freeze, capture, seal, isolate, stop) | 0 s |
| T+25 | weights | AML.T0005.001 Replicate Behavior from Model Outputs | Nothing yet; the detector already answers coarsely | no: Revoke the model's key so the weights can't be decrypted again (Lab 84), then rotate the account | 0 s |
| T+40 | reporting | - | Within 4 hours of classifying it as major (and no later than 24 hours after becoming aware) | yes | 0 s |
| T+55 | availability | - | Check the failover evidence and the region's health before deciding; keep north serving | yes | 0 s |

## DORA classification (RTS 2024/1772) and deadlines (RTS 2025/301)

- Major: **yes**; criteria met: reputational impact; malicious access: True
- initial notification: due by 2026-12-18T11:57+00:00 (clock started at the exercise start)
- intermediate report: due by 2026-12-21T11:57+00:00 (clock started at the exercise start)
- final report: due by 2027-01-20T11:57+00:00 (clock started at the exercise start)

## Draft initial notification (fields to fill in for the supervisor)

- Incident: Coordinated attack on Halcyon's AI systems (Operation Quiet Ledger)
- Classified as major at: 2026-12-18T07:57:02+00:00
- Services affected: staff assistant (library), treasury agent, customer risk model
- Description so far: coordinated attacks on the library, the agent's tools and the risk model; contained with the kill switch (Lab 96), document quarantine and key revocation (Lab 84)
- Member states affected: 1; clients affected: none known
- Recovery: agent rebuilt from a clean image; library re-verified; model key rotated

## Lessons to discuss

- Where did the team hesitate (longest decision times above)? Is the playbook clear there?
- Which inject would the team have missed without an automatic alert?
