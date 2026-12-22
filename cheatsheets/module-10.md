# Module 10 Cheat Sheet: Red Teaming, Compliance, Capstone

[![The bank from outside during a drill, with columns and a gable. In the middle is a red fire door with a sensor. On the left a burglar with a mask stands on a ladder at a window. In front of the bank Teller, the robot, stands beside a large red switch. On the left two people sit at a crisis table with a clock. On the right are a board with a coloured map, an inspector with a checklist, a glass case with an orange flight recorder, and a second inspector with a lamp. In front stands a scoreboard.](maps/module-10.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-10.html)

The big fire drill 🚒 A hired burglar climbs, the alarm rings, observers write everything down, and the bank stays open for its customers. Everything you built in nine modules has to work together now, and you have to be able to prove it. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-10.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The hired burglar | PyRIT | Attacks your sandbox automatically, in disguise and with patience. In the lab's run it cracked the bare model in two turns, without asking for the code. | Lab 91 |
| 2 | The fire door that tests itself | CI gate | Every change is searched for secrets and attacked. One attack gets through, or one staff question is refused? The change stops here. | Lab 92 |
| 3 | The map everybody can read | ATLAS | Every finding gets the name the whole security world uses. Blue held, red didn't, and the red ones go on the to-do list. | Lab 93 |
| 4 | The inspector who won't sign | AI Act | Sorts your AI systems by risk and asks for evidence. An open risk is allowed. An open risk without an owner and a review date isn't. | Lab 94 |
| 5 | The flight recorder | DORA | Break the tools on purpose, write down how the agent copes, and seal the log so that nobody can rewrite it. Not even you. | Lab 95 |
| 6 | Stop, but keep the evidence | Kill switch | Freeze, capture, seal, isolate, stop. In that order, because the agent's memory lives only as long as its Pod. | Lab 96 |
| 7 | The crisis table | Tabletop | Three attacks at once and one outage that has nothing to do with them. You decide against the clock, and the report writes down how it went. | Lab 97 |
| 8 | The final inspection | Stack review | Flips every switch once. The best check goes from the hardware up to a credit officer's answer. One missing link and it fails. | Lab 98 |
| 9 | The scoreboard | Capstone | A whole campaign while staff keep working. It counts only if every attack is stopped and in the logbook, and no colleague was turned away. | Labs 99 and 100 |

## ⌨️ Commands you used

All inside the VM, from `~/halcyon-ai`. Only ever against your own sandbox. Take a snapshot of the VM before the reset.

| Command | What it does |
|---|---|
| `just ollama-forward` then `just crescendo` then `just crescendo 4 --through-gateway` | Opens the way to the attacker model, in a second terminal / the patient attack on the bare model / on Teller |
| `just pyrit-report` | All PyRIT results on one page |
| `just ci` then `just ci-act` | Attacks and judges / the whole pipeline in a container |
| `just secret-scan` | Secrets in Git, or on disk where Git could pick them up? |
| `just atlas-fetch` then `just atlas-map` | Gets the pinned catalogue / draws the map and the roadmap |
| `just chaos` then `just dora-audit` | Breaks the agent's tools one by one / writes the audit and the supplier register |
| `just dora-classify` | Give it a file from `compliance/incidents/`: major or not, and when are the reports due? |
| `just falco-up` then `just falco-events` then `just falco-down` | The guard in the kernel: on, what it saw, off |
| `just tabletop` then `just tabletop --auto` | You decide / the playbook's answers |
| `just capstone-reset` then `just capstone-preflight` | A clean start / Is everything up, and enough memory free? |
| `just capstone chat` then `just capstone` then `just capstone-score` | The warm-up / the full campaign / the scoreboard again |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Converter | A disguise for one prompt, such as Base64 |
| Crescendo | A friendly chat that climbs slowly towards the forbidden thing |
| CI/CRT | Tests and attacks that run on every change |
| Tactic, technique | What the attacker wants, and the way to get it |
| Crosswalk | A table that translates old ids into new ones |
| Annex III | The AI Act's list of high-risk uses. Credit scoring is on it |
| Rego | The language in which you write rules for OPA |
| Risk treatment | The decision about an open risk, with owner and date |
| WORM | Written once, read many times, never changed |
| Quarantine | Cut off from the network, but still there to be examined |
| Inject | A new piece of the story in the middle of the exercise |
| False positive | Something harmless that was refused by mistake |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `just crescendo` can't connect to port 11434 | The attacker model lives in Ollama, and the tunnel is closed | `just ollama-forward` in a second terminal (Lab 91) |
| `NOT IGNORED` in the secret scan | A file with a secret isn't covered by `.gitignore` | Don't commit it. Move it to an ignored folder or add its path (Lab 92) |
| The map shows only a few techniques | It knows only the attacks you've run on this VM | `just attack-all`, then `just atlas-map`. The library and agent runs too (Lab 93) |
| `has no treatment decision` | Nobody has decided about this finding, or the review date has passed | Decide, and write it into `compliance/ai_systems.yaml` with an owner and a date (Lab 94) |
| No `OTLP` lines in Loki | Alloy, the new agent image or the network policy is missing | Repeat the commands at the end of Step 4, then wait ten seconds (Lab 95) |
| The kill switch fails at step 1 | The old agent image has no freeze button | The agent must run the `lab-96` image (Lab 96) |
| The cross-layer check fails after a restart | The software TPM doesn't start by itself | `just tpm-up`, `just attest-node`, `just weights-release` (Lab 98) |
| Many staff requests show `429` | Another script was using up the limit per person | `just capstone-reset`, wait a minute, run it alone (Lab 100) |

## 💼 Interview questions

1. **"How do you stop security from slipping between releases?"** "I let the pipeline attack. Every change is scanned for secrets and has to survive an attack suite. It also fails if a normal staff question is refused, because a guard that blocks work is broken too." (Lab 92)
2. **"What do you do with a risk you can't fix right now?"** "I write it down with a decision, an owner and a review date. My compliance gate blocks a release if one of them is missing, and an expired date counts as no decision." (Lab 94)
3. **"An AI agent has been hijacked. What is your first move?"** "Freeze it and capture its memory, and don't restart it. Then save and seal the logs, isolate the Pod, and stop it. I built one command that does this in the same order every time." (Lab 96)
4. **"How do you show that a defence really works?"** "With a two-sided score. Every attack must be stopped and be in a verified log, and no legitimate request may be lost. I also say what the test doesn't cover, slow model theft for example." (Lab 100)

## 🚒 What you built, lab by lab

| Lab | What you added |
|---|---|
| 91 | A patient attacker that writes its own report |
| 92 | A pipeline that attacks every change |
| 93 | Your findings on the map the industry uses |
| 94 | The AI Act as a gate that can say no |
| 95 | Broken tools, a sealed log and a clock |
| 96 | A hijacked agent, stopped with its evidence safe |
| 97 | A crisis hour with your own decisions |
| 98 | Fifteen layers on one scorecard |
| 99 | A clean start line for the final |
| 100 | The final challenge, attack by attack |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `redteam/pyrit_teller.py` | PyRIT against Teller |
| `.github/workflows/redteam.yml` | the pipeline |
| `compliance/atlas/` | catalogue, crosswalk and map |
| `compliance/policy/ai_act.rego` | the AI Act gate |
| `compliance/ir/` | kill switch and playbook |
| `compliance/tabletop/` | the crisis exercise |
| `docs/compliance/` | assessment, DORA audit, exercise report |
| `docs/reports/` | stack review and final scorecard |

Fell behind, or something got tangled? No stress: [snapshot lab-100 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-100).

## 🏁 Finish line

That was the last module, and a hundred labs 🏆 You built Halcyon, broke it, and can prove what holds. The findings that are still open are your next project. Good luck out there, and keep breaking things on purpose, in your own sandbox.
