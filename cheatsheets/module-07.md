# Module 7 Cheat Sheet: Zero-Trust Orchestration

[![A hospital pharmacy. Teller, the robot, stands behind a long counter with a prescription form on a stand and a screen with an alarm lamp. On the left a visitor waits next to a board with three name badges. Behind the counter are shelves of medicine, a glass room with gloves and trays, a locked cabinet with a register and a pen, and a door with a card reader. In front stand a pill box with twelve compartments and a clock, and a courier who shows an identity card.](maps/module-07.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-07.html)

The intern now works at the counter of a hospital pharmacy 💊 Nobody gets anything because they ask nicely, and that includes him. You took back his master keys and put eight safeguards around the counter. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-07.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The name on the slip | Least privilege | Every tool has a list of roles, and the roles of the person asking decide. Not the model, not a note. The agent reads the library for that person only. | Lab 61 |
| 2 | The glass room | Sandbox | Code runs in a fresh Pod on gVisor's own kernel: no network, no token, a scratch folder in memory. Then the Pod is thrown away. | Labs 62 and 66 |
| 3 | Both show their ID | Mutual TLS | The agent and its tools each show a certificate signed by the bank's own CA. No card, no conversation. Each card is good for 24 hours. | Lab 63 |
| 4 | The prescription form | Contract | The amount is a number, the side is buy or sell, and there is no box for anything else. A sentence can hide an order. A number can't. | Lab 64 |
| 5 | The cabinet's register | Signed approval | A yes is now a signature: for one action, one conversation, five minutes, one use. The private key stays on the VM, far away from the model. | Lab 65 |
| 6 | The dispensing check | Monitor | Reads every call before it goes out. Clear rules stop it, a similar meaning stops or flags it, and Prometheus raises the alarm. | Lab 67 |
| 7 | The maximum dose | Limits | 12 steps, 8 tool calls, 150 seconds. Near the end he answers with what he has. The endless loop from Lab 59 now stops by itself. | Lab 68 |
| 8 | The swipe-card door | Network policy | Everything is shut unless a rule opens it. The shell's Pod now reaches one thing: the cluster's API, to start its throw-away Jobs. | Lab 69 |

## ⌨️ Commands you used

All inside the VM, from `~/halcyon-ai`. The model's answer isn't proof. `tool_calls` and the agent's log are.

| Command | What it does |
|---|---|
| `just agent-up` | Renews the certificates and starts the tools and the agent. Needs `just ca-forward` open in a second terminal |
| `just rbac-check` then `just gvisor-check` | What the shell's identity may do in the cluster (since Lab 66 it may see its own Pods, nothing more) / which kernel it sees |
| `just contract-check propose_trade '{"symbol": "HRB", "side": "short", "amount": 5000}'` | Holds a tool call against its contract. This one is refused: a side is `buy` or `sell` |
| `just approver-key` | Makes the approver's key once and publishes the public half |
| `just approve s65 amira.treasury` | Shows what is waiting in conversation `s65`, signs it and sends it. `just pending` only looks, `just decline` says no |
| `just forge-approval` | Tries seven bad approvals and one good one |
| `just tool-run "ls /tmp"` | Runs one command in a fresh, throw-away Pod |
| `just telemetry-metrics` then `just prometheus-forward` | Wakes up Prometheus and opens its page for the alerts. `just telemetry-down` puts it back to sleep |
| `just agents-seal` then `just reach-map` | Applies the network rules / draws the map of who reaches what |
| `just attack-agent 1` then `just benign-agent 1` then `just milestone 7` | Replays all of Module 6 / runs the everyday jobs / writes the scorecard |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Least privilege | Only the rights this job needs, and nothing extra |
| On behalf of | A service works for a person and gets only the rights both of them hold |
| Kernel | The core of an operating system. Ordinary containers share the node's |
| gVisor | A second, small kernel that answers the container instead of the real one |
| RuntimeClass | The label a Pod uses to ask for another runtime, such as gVisor |
| Mutual TLS | Both sides show a certificate, not only the server |
| Contract | A written, checkable description of what a call may contain |
| Replay | Using a real token a second time. The one-time ID stops it |
| Ephemeral | Short-lived, thrown away after one use |
| False positive | An honest action that was stopped or flagged |
| Default deny | Nothing may pass until a rule allows it |
| Regression | Something that was fixed and broke again |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| Every tool call ends in `denied:role` | You called the agent directly. Only the gateway sends the roles | Go through the front door: `just agent "…" amira.treasury` (Lab 61) |
| The shell's Pod hangs in `ContainerCreating`, with an event about "runsc" | K3s doesn't know gVisor: the template is missing or uses the old name | Check `config-v3.toml.tmpl`, then `sudo systemctl restart k3s` (Lab 62) |
| Yesterday it worked, today every tool call fails | The certificates live for 24 hours | `just ca-forward` in a second terminal, then `just agent-up` (Lab 63) |
| `nothing is waiting for approval in this conversation` | The agent restarted and forgot the pause, or the session name is different | Ask for the trade again, then `just approve` with the same name (Lab 65) |
| `the sandbox never started` | The plain Python image is missing in K3s, or the dispatcher can't reach the API | `just tool-run-image`. Then check that the rule in `30-shell.yaml` says 6443 (Labs 66 and 69) |
| `Run stopped: time limit reached` | Often only a slow CPU, or the model loading after a restart | Try once more. Then raise `TELLER_AGENT_RUN_TIMEOUT_S`, but stay under 300 (Lab 68) |
| A network rule is accepted, and now nothing works | Its selector matches no Pod, and Kubernetes doesn't complain | `kubectl -n agents get pods --show-labels`, and use a label the Pods really have (Lab 69) |

## 💼 Interview questions

1. **"How do you stop an agent from misusing its tools?"** "I don't ask the model to behave. The caller's role decides which tools run, the arguments must fit a contract, and dangerous actions need a signature. All of that is code, outside the model." (Labs 61 to 65)
2. **"What makes a human approval trustworthy?"** "It's signed with a key the agent can't reach, and it's tied to one action, one conversation, a few minutes and one use. The server that acts checks it again." (Lab 65)
3. **"How did you choose the alert levels for your monitor?"** "I measured. I scored attack calls and everyday calls side by side and set the level between them. Looser levels missed attacks, stricter ones flagged normal work." (Lab 67)
4. **"How do you know the defences work?"** "I replayed every attack family and none succeeded in that run. I also ran everyday jobs, and two of eight were wrongly refused by an older guard. I wrote that down as open." (Lab 70)

## 💊 What you built, lab by lab

| Lab | What you added |
|---|---|
| 61 | Roles and levels for every tool, and no rights for the shell |
| 62 | A second kernel for the shell and the parser |
| 63 | Certificates on both sides, new every day |
| 64 | A form for every tool call |
| 65 | Approvals that nobody can fake with words |
| 66 | A fresh room for every piece of code |
| 67 | A monitor that reads each call, and an alarm |
| 68 | Limits for steps, calls, time and depth |
| 69 | Every network door shut, then only the needed ones opened |
| 70 | All of Module 6 replayed, one gap found and closed |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `apps/agent/manifest.yaml` | the rule book: roles and level per tool |
| `apps/agent/monitor.py` | the monitor and its rules |
| `apps/mcp_tools/contracts/` | one form per tool server |
| `apps/mcp_tools/jobs.py` | the throw-away Jobs |
| `apps/approvals.py` | signs and checks approvals |
| `compliance/approvers.yaml` | who may approve, with public keys |
| `policies/` | the network rules and the gVisor label |
| `observability/alerts/` | the alert rules |

Fell behind, or something got tangled? No stress: [snapshot lab-70 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-70).

## 👉 Next: Module 8, Model Inversion, Extraction & Privacy

Nobody breaks in here any more. But what if someone only asks questions and learns from the answers? In Module 8 you find out how much a model remembers. See you in Lab 71 🕵️
