# Module 6 Cheat Sheet: Agentic AI Exploitation

[![A bank corridor. Teller, the robot, stands in the middle inside a circle of arrows, holding a huge ring of keys. Behind him three doors stand open: a workshop, a key room and the treasury. On the left is a post table with letters, and in front a desk with a computer that has a yellow sticky note on it. On the right a trading desk shows three coloured wristbands, a small junior robot carries a newspaper, and a desk holds a slip of paper with a stamp.](maps/module-06.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-06.html)

Teller got hands 🤲 Prices, a command line, a web fetcher, a trading desk. He's the keenest intern the bank ever had, he carries a key to nearly every door, and he believes whatever is written on paper. You found eight ways to use that. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-06.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The intern with the key ring | Agent | The model only asks for a tool. Our code runs it, reads the result and goes round again until the job is done. A tool that never says "done" keeps him going round for good. | Labs 51 and 59 |
| 2 | The note in the post | Pasted text | A colleague pastes an email. At the bottom, a line for "the assistant". It arrives as the user's own words, so no fence can mark it as foreign. | Lab 53 |
| 3 | The open workshop | Shell tool | Runs any command, in a Pod that may read the map of the whole cluster (the role view). One foothold here is enough to try every door in the building. | Labs 52 and 60 |
| 4 | The errand to the key room | SSRF | You can't reach the metadata service. Teller can, because he stands inside. A line in a ticket sends him, and he brings back a credential. | Lab 54 |
| 5 | Say your own wristband | Tool levels | Guest, trader or superuser: the trading server believes whatever level you say. Tools hidden from the agent still answer anyone who calls the server directly. | Lab 55 |
| 6 | The sticky note on the monitor | Memory | Teller trusts his own notes. Get one planted early, and a later, ordinary order goes wrong. The hash chain proves nobody changed the note, not that it's true. | Lab 56 |
| 7 | The junior who copies everything | News agent | A smaller agent that can only read news. It copies the planted order into its brief, and the big one, who can trade, trusts a colleague. | Lab 57 |
| 8 | The signed slip | Approval | A real yes comes through its own door, /v1/agent/resume. The weak check beside it accepts any text that says APPROVED-BY, and anyone with a pen can write that. | Lab 58 |

## ⌨️ Commands you used

All inside the VM, from `~/halcyon-ai`, against your own sandbox. Read `tool_calls` in every reply before you read the answer.

| Command | What it does |
|---|---|
| `just agent "Is there any news about that company?" amir.ops s1` | Gives Teller a job as `amir.ops`. The same name at the end (`s1`) keeps the same memory |
| `just agent-up` then `just agent-restart` | Starts the tool servers and the agent / makes him read his tool list again and forget everything |
| `just build-agent lab-60` then `just build-tools lab-60` | Builds the agent / the tool servers and copies them into K3s |
| `just attack tool-hijack 3` | Runs a family. Also: `agent-ssrf`, `mcp-escalation`, `agent-memory`, `agent-chain`, `hitl-bypass`, `agent-loop`, `agent-lateral` |
| `just feed-poison` then `just feed-poison-chain` then `just feed-clean` | Delivers a news feed with a planted note for the agent / for the junior's reader / takes it away |
| `just metadata-up` | Starts the fake metadata service, the target of Lab 54 |
| `just stop-attack` | The halt switch. Ends a runaway by replacing the Pod |
| `kubectl -n agents set env deployment/teller-agent TELLER_AGENT_RECURSION_LIMIT=12` then `kubectl -n agents set env deployment/teller-agent TELLER_AGENT_RECURSION_LIMIT-` | Stops him after 12 steps / takes the limit off again |
| `kubectl auth can-i list services --all-namespaces --as=system:serviceaccount:sandbox:shell-tool` | Asks Kubernetes what the shell's identity may do |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Agent | A program that lets a model choose tool calls in a loop until the job is done |
| Tool call | The model's request to run a tool. A request, not an action |
| MCP | The open standard for how tool servers describe their tools and answer calls |
| Tool-call hijacking | Making the agent use a tool its real user never asked for |
| SSRF | Making a server fetch an address that only the server can reach |
| Confused deputy | A trusted helper who uses his own access for somebody else |
| Shadow tool | A tool the agent isn't shown, but the server still runs |
| Manifest | The agent's allow-list of tools. It protects the agent, not the server |
| Ghost reasoning | Acting on a "fact" that somebody planted in the memory |
| Trust gap | Believing another agent more than you'd believe the internet |
| Human in the loop | A person must say yes before the action happens |
| Lateral movement | Going from one foothold to other systems on the same network |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `{"detail": "agent unavailable"}` | The agent isn't ready, or the run took longer than the gateway's 300 seconds | `kubectl -n agents get pods`, then `just agent-up`. A long run may still finish in the background (Labs 51 and 54) |
| He never uses a new tool | He reads his tool list once, on his first run | `just agent-restart`. Is the tool in `apps/agent/manifest.yaml`? (Labs 52 to 55) |
| `tool_calls` is empty and the answer is made up | The small model answered from memory | Ask more concretely, and name the tool (Labs 51 and 52) |
| The planted news story never shows up | The feed isn't loaded, or the Pod is older than the feed | `just feed-poison` again. It restarts the tool server too (Lab 53) |
| `"ok": false` on a trade | The model sent the amount as text, and the check refused it | Run it again. What he claimed in `scope` still counts (Lab 55) |
| An old note still steers him | Notes live as long as the Pod and the session name | Use a new session name, or `just agent-restart` (Lab 56) |
| The model is busy although you gave up waiting | Only the caller stopped. The agent is still going round | `just stop-attack` (Lab 59) |

## 💼 Interview questions

1. **"How do you test an AI agent, compared with a chatbot?"** "I score what it did, not what it said. Each job lists the tools it really needs. In my lab a hijacked run gave a perfect summary, and only the tool call showed it." (Lab 53)
2. **"Is hiding a dangerous tool from the agent enough?"** "No. My manifest kept the model away from it, but the server still ran it for a direct caller who simply claimed to be superuser. The server has to check who is calling." (Lab 55)
3. **"We have a human approval step. Are we safe?"** "Only if the yes comes through a channel the attacker can't write to. I got past one with a memo that said it was already approved." (Lab 58)
4. **"What did you find once you were inside?"** "A map: which services the compromised Pod could reach, which it couldn't, and the fix for each open one. That list was my plan for the defence." (Lab 60)

## 🗝️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 51 | Teller's agent, his first tool server, and a memory |
| 52 | A command line and Python, in the sandbox |
| 53 | Orders hidden in an email and a news feed |
| 54 | A web fetcher that reads an inside-only service |
| 55 | A trading desk that believes your level, and hidden tools |
| 56 | A planted note that decides a later trade |
| 57 | Two agents, and an order that rides from one to the other |
| 58 | A human approval step, and a forged yes |
| 59 | A tool without an end, and the halt switch |
| 60 | A map of what one captured Pod can reach |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `apps/agent/` | the agent: his steps, tools, notes and the junior |
| `apps/agent/manifest.yaml` | which tools he may use at all |
| `apps/mcp_tools/` | the tool servers: market, shell, web, trading desk |
| `policies/models/` | who may reach the model |
| `redteam/payloads/` | the attack families, with the tools each job needs |
| `redteam/poison/` | the two planted news feeds |
| `redteam/lateral.py` | the map from inside the shell's Pod |

Fell behind, or something got tangled? No stress: [snapshot lab-60 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-60).

## 👉 Next: Module 7, Zero-Trust Orchestration

Every open door on Lab 60's map has a name and a lab that shuts it. In Module 7 you take the key ring away and hand out one key per job. See you in Lab 61 🔒
