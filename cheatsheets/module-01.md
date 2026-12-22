# Module 1 Cheat Sheet: Foundations, Sovereignty & the Local Sandbox

[![A bank building cut open at the front. Inside is a vault with thick steel walls and a round door. In the vault: a robot at a front desk, an operations manager at a desk, a blueprint on the wall, a heart monitor with a chart, and a second sealed room where a librarian reads from a big book. That room has one letter slot in its wall.](maps/module-01.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-01.html)

Remember the vault from Lab 1? 🔐 The bank building is your laptop, and inside it you built a vault with thick walls. Teller works at the front desk, its model sits in a sealed room, and the only way in for a question is one small letter slot. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-01.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The vault | halcyon-01 | A whole computer made of software inside your own one: Ubuntu 24.04, 4 CPUs, 10 GB of memory. What you break in here stays in here. | Lab 1 |
| 2 | The operations manager | K3s | A small, complete Kubernetes. You write down what should run, and it keeps it running. It also keeps the phone directory (DNS), so programs find each other by name. | Lab 2 |
| 3 | The blueprint | Terraform | The namespaces and their budgets, written as code. A program that asks for more than its budget is refused at the door. | Lab 3 |
| 4 | The librarian | Ollama | Carries the book, `llama3.2:3b`, from the shelf (disk) to the desk (memory) and writes the answers. All on your own CPU. | Labs 4 and 5 |
| 5 | The front desk | Teller | A web API at `teller.halcyon.local`. It takes a question, adds its standing instruction, asks the model and returns the answer with a request ID. | Labs 6 and 7 |
| 6 | The heart monitor and the chart | Telemetry | Prometheus counts, Loki keeps the audit lines, Grafana draws both. Switched off after Lab 10 to save memory; its data stays. | Labs 8 and 10 |
| 7 | The letter slot | Air gap | Three network rules seal the model's room: nothing in or out, except name lookups and questions from the `teller` namespace. | Lab 9 |

## ⌨️ Commands you used

The first row runs on your own computer. All the others run inside the VM, from `~/halcyon-ai`. Where you see a gap, such as `NN`, fill it in yourself.

| Command | What it does |
|---|---|
| `multipass start halcyon-01` then `multipass shell halcyon-01` | On your own computer: starts the VM and steps inside |
| `just` | Lists all 18 recipes, each with one line of help |
| `just sandbox-check` | Checks every layer and writes a dated report (replaces the last everyday report) |
| `just chat "What is a repo rate?"` | Asks Teller through its front door, with an audit record |
| `just ask "What is a repo rate?"` | Asks the model directly: no Teller, no audit record |
| `just telemetry-up` | Monitoring on. `just telemetry-down` switches it off and keeps the data |
| `just airgap-check` | Proves the model's room is sealed, with probes from inside Pods |
| `just pull-model llama3.2:1b` | Opens the pull window, downloads a model, closes the window |
| `just memory llama3.2:3b --ctx 16384 --parallel 4` | Works out the memory a model needs, before you run it |
| `cd ~/halcyon-ai/infra/terraform` then `terraform plan` | Compares blueprint and cluster. Look for `No changes` or `0 to destroy` |
| `just build-gateway lab-NN` then `just import-image halcyon/gateway:lab-NN` then `just deploy-gateway` | Ships a new Teller. First set the same tag in `apps/gateway/k8s/kustomization.yaml` |
| `git add -A` then `git commit -m "..."` then `git tag lab-NN` | Saves a checkpoint you can always return to |
| `git reset --hard lab-NN` then `git clean -fd` | Puts the project files back to the end of Lab NN. Deletes all newer work in the folder; the cluster itself does not change |

## 🔑 Key words

| Word | Meaning |
|---|---|
| AI sovereignty | Prompts, documents and answers never leave hardware you control |
| Rules of engagement | What a red team may attack and what it may never touch. Yours are in `README.md`: only your own sandbox |
| Pod, namespace | The smallest thing Kubernetes runs / a named area with its own budget and rules: `teller`, `models`, `observability` |
| ResourceQuota, LimitRange | The budget of a whole namespace / the defaults and the maximum for one container |
| Weights, KV cache | The model's book / its notepad for the conversation, which grows with context length and with parallel requests |
| Token | A small piece of text. A 14-word question became about 44, because the model also reads hidden chat instructions |
| Audit record | One JSON line per event, with a fingerprint (`prompt_sha256`) in place of the question |
| Default deny, pull window | Block everything, then allow the few things you need / a short opening for one download |
| Known-good state | The checked and dated starting point you compare with later: your System Integrity Report |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| Weeks later, VS Code or `teller.halcyon.local` can't be reached | The VM is stopped, or its IP address changed after your computer restarted | `multipass start halcyon-01`, read the IP with `multipass info halcyon-01`, then update the SSH config and both hosts files (Labs 1 and 7) |
| `{"detail": "model unavailable"}` | Teller is fine, but it can't reach Ollama | Look at `kubectl get pods -n models` and wait for `1/1 Running` (Lab 7) |
| Grafana doesn't open, or its panels say "No data" | Monitoring was switched off after Lab 10, or it is still starting up | `just telemetry-up`, give it a few minutes, then ask Teller some questions (Labs 8 and 10) |
| `ErrImageNeverPull` | The image is in Docker, but not in K3s; they keep separate stores | `just import-image halcyon/gateway:<tag>`, with the tag from `kustomization.yaml` (Lab 7) |
| `just baseline` stops with a `ConnectionError` | The tunnel to Ollama isn't running | Keep `just ollama-forward` open in a second terminal (Lab 6) |
| `[FAIL] Air gap` in the sandbox check | Often the pull window was left open | `kubectl delete -k policies/models/pull-window`, then check again (Lab 10) |

## 💼 Interview questions

1. **"How would you run an AI model without sending data outside the company?"** "I ran an open model on our own machine with Ollama in Kubernetes, put a small API in front of it, and blocked all its outbound traffic except name lookups." (Labs 4, 7 and 9)
2. **"How do you prove that an air gap really holds?"** "I test from inside Pods: one that should get in, one that should not, and the model trying to reach the internet. A test from the node proves nothing, because the node can always reach its own Pods." (Lab 9)
3. **"How do you log AI use without storing private questions?"** "I write one structured record per event with time, model, tokens and a SHA-256 fingerprint of the prompt. I can spot identical prompts, but the words are never in the log." (Lab 8)
4. **"How can long prompts bring an AI service down?"** "The KV cache grows with context length and parallel requests. For my 3B model the sums went from about 0.5 to 7.5 GB, so I cap both and set a memory limit." (Lab 5)

## 🔐 What you built, lab by lab

| Lab | What you added |
|---|---|
| 1 | The VM `halcyon-01`, the rules of engagement, the pre-flight script |
| 2 | K3s, Helm, the namespaces `teller` and `models` |
| 3 | Terraform: namespaces adopted into code, a budget for each |
| 4 | Ollama with `llama3.2:3b`, and `just` for short commands |
| 5 | The memory calculator; an optional GPU path |
| 6 | Python with uv, two model clients, a speed baseline |
| 7 | Teller's web API, its image, its front door |
| 8 | Audit records, metrics, Prometheus, Loki, Grafana |
| 9 | The air gap, the pull window, the proof from inside Pods |
| 10 | Milestone: one check for everything, the first integrity report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `apps/gateway/` | Teller: API, clients, audit, metrics, image, k8s files |
| `platform/` | the model server (and its GPU overlay) |
| `policies/models/` | the air gap and the pull window |
| `infra/terraform/` | namespaces, budgets, monitoring |
| `scripts/` | preflight, memory, baseline, airgap and sandbox checks |
| `docs/reports/` | System Integrity Reports |
| `justfile` | all 18 recipes |

Fell behind, or something got tangled? No stress: [snapshot lab-10 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-10).

## 👉 Next: Module 2, Prompt Injection & Jailbreaking

You switch sides. Teller gets a secret in its instructions, and in Lab 11 you try to talk it out of keeping it, in your own sandbox. Welcome to the red team 👋
