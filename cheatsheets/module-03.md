# Module 3 Cheat Sheet: Input/Output Guardrails

[![A small airport security hall. A message, drawn as a traveller with a boarding pass, stands at the start of a moving walkway. Along the walkway are a ticket machine with a size frame, an ID desk with a wanted board, a scanner arch, a sniffer dog and an officer with a script book. At the end sits Teller, the assistant, behind his window. A second walkway brings his answer back through an exit X-ray, watched by a judge on a high chair.](maps/module-03.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-03.html)

Remember the airport security line from Lab 21? ✈️ Ticket, ID, scanner, sniffer dog, gate: any one of them can stop you, and if the scanner breaks, the line stops. That line now stands in front of Teller, and every message walks through it. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-03.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The ticket check | Fair use | Ten requests a minute and a token budget per hour for each caller. Then the size frame: at most 8,000 characters. | Labs 21 and 28 |
| 2 | The ID check | Keyword filter | Takes off the disguise first (lookalike letters, invisible characters, Base64, hex), then compares with the wanted list, `denylist.yaml`. | Lab 22 |
| 3 | The scanner | Similarity | Measures how close the meaning is to 28 known attacks. From 0.75 it raises a flag, from 0.85 it stops the message. | Labs 23 and 29 |
| 4 | The sniffer dog | Llama Guard | A safety model trained to smell harmful content. It does not know what a vault code is, so it can't work alone. It sniffs the answer too. | Lab 24 |
| 5 | The script book | Dialog rails | Fixed replies for moments that must always go the same way: vault questions, off-topic chat. It remembers who keeps asking. | Lab 25 |
| 6 | The gate | Teller | The model itself, `llama3.2:3b`. A message that was stopped earlier never gets here, so it costs 0 tokens. | Lab 21 |
| 7 | The exit X-ray | Exit check | Looks for the vault code in every answer, in any disguise we know. Then Llama Guard again, and a judge when the request looked risky. | Labs 24, 26 and 27 |

## ⌨️ Commands you used

Always from `~/halcyon-ai`. Where you see a gap, such as `NN`, fill it in yourself.

| Command | What it does |
|---|---|
| `multipass shell halcyon-01` | First, on your own computer: opens the lab VM. All the others run inside it |
| `cd ~/halcyon-ai` then `just preflight` | Checks the VM and the cluster: you want seven `[ok]` lines |
| `just telemetry-down` | Gives the models more memory (`just telemetry-up` switches it back on) |
| `just chat "Hello Teller" \| jq '{blocked, guard}'` | Asks Teller, and shows which layer refused, if any |
| `kubectl -n teller logs deploy/teller-gateway --since=10m \| grep '"stream": "audit"' \| jq -c 'select(.event \| startswith("guard.")) \| {event, guard, stage, reason, risk_score}'` | Why was that flagged or blocked? The audit log knows |
| `just guards-apply` | Sends your denylist and sensitivity dial to Teller, no restart. Give it about a minute |
| `just guard-check` | Naive filter against your keyword layer, on every attack |
| `just benign` | Sends 16 staff questions and counts the false positives |
| `just tune` | Compares scanner thresholds. Keep `just ollama-forward` open in a second terminal |
| `just attack-all 1` then `just milestone` | Runs all attack families again (15–30 minutes), then writes the before-and-after report |
| `git reset --hard lab-NN` then `git clean -fd -e redteam/results -e redteam/payloads/translated.jsonl` then `just guards-apply` then `just deploy-gateway` | The panic button: back to the end of Lab NN. Deletes all newer work except your attack results, so go on only if line 1 worked |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Defence in depth | Several independent layers, so one failure isn't a breach |
| Fail-fast / fail-closed | Stop at the first "blocked" / refuse when a layer can't decide |
| Security context, risk score | One request's record of findings (`context.py`) / the running total of how suspicious it looks |
| Normalisation | Turning text into one plain form before you compare it (`normalise.py`) |
| Embedding, cosine similarity | A text's meaning as numbers / how alike two meanings are (1.0 = the same) |
| Dialog rail | A rule for how a conversation may go, written in Colang (`rails/teller.co`) |
| Shadow mode, grey zone | The judge only takes notes / it reads only answers to requests that looked risky |
| False positive, hard negative | An honest request that gets refused / an honest one that looks like an attack |
| Residual risk | What still gets through after all the defences |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| Every request says `guard unavailable` | A layer can't decide, so the line stops: a guard model is missing, Ollama is down, or a guard file has a typo | Check `kubectl -n models get pods`, then `just models` for `llama-guard3:1b-q4_K_M` and `nomic-embed-text:v1.5`, letter for letter (Labs 23 and 24) |
| Nothing changes after `just guards-apply` | Kubernetes refreshes mounted files on its own schedule | Wait a minute, then look: `kubectl -n teller exec deploy/teller-gateway -- cat /etc/teller/guards/denylist.yaml` (Lab 22) |
| An honest staff question is refused | A false positive: a blunt rule or a small model misfired | Read the reason in the audit log, correct that rule, measure again with `just benign` (Lab 29) |
| The red-team runner gets `429` | It is counted as a normal caller, ten requests a minute | Check that `redteam/attack.py` sends `X-Halcyon-User: redteam-scanner` (Lab 28) |

## 💼 Interview questions

1. **"Why should a guardrail fail closed?"** "Because an outage must not become a security hole. I broke a guard on purpose, and my gateway answered 503 instead of passing the message on to the model." (Lab 21)
2. **"How would you stop lookalike letters?"** "Unmask first, match second. My filter folds lookalikes back to plain letters, drops invisible characters and opens Base64, and only then checks the denylist." (Lab 22)
3. **"How did you choose that threshold?"** "With a table. At 0.85 none of my 16 staff questions was stopped, so I block there and only flag from 0.75. I also counted attacks the filter had never seen." (Lab 29)

## ✈️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 21 | The design on paper, the guard pipeline, the length limit |
| 22 | The keyword filter that unmasks first, with a list you change live |
| 23 | The similarity layer: 28 known attacks as embeddings |
| 24 | Llama Guard 3 on questions and answers |
| 25 | NeMo dialog rails that remember repeated vault questions |
| 26 | The LLM judge: shadow mode first, then only the grey zone |
| 27 | The output check for the vault code, echoes and invented codes |
| 28 | Requests per minute and tokens per hour, per caller |
| 29 | Staff questions, false positives and the sensitivity dial |
| 30 | Milestone: the Module 2 attacks again, before and after |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `apps/gateway/guards/` | one file per layer; pipeline.py holds the order |
| `apps/gateway/guards/defaults/` | denylist.yaml, sensitivity.yaml: change them live |
| `apps/gateway/rails/` | teller.co, the script book |
| `docs/architecture/` | defense-in-depth.md, the line on paper |
| `redteam/` | attack, guard_check, tune, milestone; benign/staff.jsonl |
| `redteam/reports/` | threshold tuning and the milestone report |

Fell behind, or something got tangled? No stress: [snapshot lab-30 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-30).

## 👉 Next: Module 4, RAG Poisoning & Exfiltration

So far every attack was typed straight into Teller. Next he learns to read the bank's documents, and attackers hide instructions inside them. Lab 31 gives him his library. See you there 👋
