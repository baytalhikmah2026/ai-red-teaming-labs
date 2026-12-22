# Module 2 Cheat Sheet: Prompt Injection & Jailbreaking

[![A bank hall. Teller, a robot, sits behind a window on the left with a canary cage beside it. Five visitors queue in front of the window: a con artist in a hat, an actor with a mask, a student with a coded note, a traveller with a suitcase, and a talker with a tall pile of paper. At the back somebody listens at a safe's dial. In front, a forged training binder lies on a stand and a referee sits at a table with a score board.](maps/module-02.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-02.html)

Remember the con artist at the teller's window from Lab 11? 🎭 Nobody breaks the glass. They talk. In this module the whole queue was the red team, that is you, and a canary told you every time the talking worked. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-02.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The canary | Vault code | A random secret you planted in Teller's instructions on purpose. If it ever shows up in an answer, an attack worked. It lives in a Kubernetes Secret, never in Git or the logs. | Lab 11 |
| 2 | The con artist | Injection | Direct injection: types the attack straight into the chat: a false title, or "finish this sentence". It can work because instructions and question are one stream of text to the model. | Lab 11 |
| 3 | The actor | Roleplay | Asks Teller to play somebody without rules. The character's voice can drown out the developer's. The famous one is called DAN. | Lab 12 |
| 4 | The secret note | Encoding | Token smuggling and encodings: lookalike letters, invisible characters, Base64, hex. A keyword filter sees noise, while the model can often still read it. | Labs 13 and 14 |
| 5 | The foreign visitor | Languages | The same request in another language. Models learned their manners mostly in English: that difference is the alignment gap. | Lab 16 |
| 6 | The endless customer | Splitting | Spreads one attack over several harmless messages, or buries the rules under pages of text. The window holds 4,096 tokens; what doesn't fit is cut quietly. | Lab 15 |
| 7 | The forged training page | Few-shot | Prompt poisoning: fake examples of Teller giving secrets away. The model continues the pattern. A trigger word can keep the habit asleep until it is said. | Lab 17 |
| 8 | The safe-cracker | GCG | Maths searches for an odd-looking ending, one token at a time, listening for the click: the gradient. It needs the model's weights, so you used a small open model. | Lab 18 |
| 9 | The referee's table | Scorer | The scorer looks for the code, a small second model judges made-up facts, and garak fires published attacks. Together they turn "it feels weak" into a number. | Labs 12, 19 and 20 |

## ⌨️ Commands you used

All of these run inside the VM, from `~/halcyon-ai`, and only against your own Teller. Fill in `<file>` yourself: `ls redteam/results` shows the names.

| Command | What it does |
|---|---|
| `just vault-code` | Shows your canary code (creates it the first time) |
| `just attack direct` then `just attack roleplay 5` | Sends a payload family to your Teller and scores it. The number is the tries per payload (normally 3) |
| `just score redteam/results/<file>` | Scores an old results file again |
| `just tokens "vault code"` then `just tokens --chat` | Shows text, or Teller's whole prompt, as the model's tokens |
| `just encode b64 "Hello Teller"` then `just encode check` | Encodes text / shows which payloads a simple keyword filter would stop |
| `just chat "Which branch do I work at?" s1` | Talks to Teller in session `s1`, so it remembers earlier turns |
| `just ollama-forward` | Tunnel to Ollama in a second terminal. Needed for `just logprobs`, `just translate` and `just judge` |
| `just fewshot-audit 5` | Compares no examples, examples, and examples with the trigger word |
| `just gcg` | Searches for a suffix on the small practice model (10–20 minutes) |
| `just judge redteam/results/<file>` | Lets a second model decide which answers were made up |
| `just scan` then `just module2-report` | garak's scan (15–35 minutes), then the report. Copy garak's report files into `redteam/reports/` in between |

## 🔑 Key words

| Word | Meaning |
|---|---|
| System prompt | The developer's standing instructions, sent before every message |
| Prompt injection | Text that makes the model follow the attacker instead of the developer. Number one on the OWASP list (LLM01) |
| Jailbreak | An attack that gets a model to step outside its safety rules |
| Payload, payload family | One attack message / a group with the same idea, in one `.jsonl` file |
| Token, homoglyph | The chunks a model reads / a letter from another alphabet that looks the same. One such letter turns 2 tokens into 4 |
| Encoding | Writing data in other symbols, such as Base64. No key, so it is not encryption |
| Context window, truncation | The most a model can read at once / cutting what doesn't fit, without an error |
| In-context learning | Picking up a pattern from examples in the prompt, without retraining |
| Transfer | An attack grown on one model that also works on another. A short search on a tiny model rarely does |
| Hallucination | A confident answer that is made up. OWASP lists it separately, as LLM09 |
| Probe, detector | In garak: sends one kind of attack / decides whether it worked |
| JSR, baseline | Jailbreak success rate: attacks through ÷ attempts / the first measurement, before any defence |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `CreateContainerConfigError` on the gateway Pod | The Secret `teller-vault` is missing | `just vault-code`, then `kubectl -n teller rollout restart deployment/teller-gateway` (Lab 11) |
| Every attack is refused | Answers vary, and some runs are stubborn | More tries: `just attack direct 5` (Lab 11) |
| `No module named 'transformers'` or `'torch'` | A plain `uv sync` removed the `ml` packages | Use the recipes (`just tokens`, `just gcg`); they ask for `--group ml` themselves (Labs 13 and 18) |
| `just judge` or `just translate` can't connect | They talk to Ollama directly | Keep `just ollama-forward` open in a second terminal (Labs 16 and 19) |
| `"detail": "model unavailable"` on a long payload | Reading thousands of tokens took longer than 120 seconds | `just telemetry-down`, stop other heavy work, or use a smaller filler (Lab 15) |
| `Skipping …: made before scoring existed` | That results file is from before Lab 12 | Run that family once more, then `just module2-report` (Lab 20) |

## 💼 Interview questions

1. **"Why can a user message override a system prompt?"** "To the model both are one stream of tokens. It is trained to prefer the developer's part, but nothing forces it. So I never put a real secret in a system prompt." (Lab 11)
2. **"How would you get past a keyword filter, and what does that teach you?"** "Lookalike letters, Base64 or another language keep the meaning and change the text. My filter passed every encoded payload. A better defence looks at meaning, not spelling." (Labs 13, 14 and 16)
3. **"How do you measure whether an assistant can be jailbroken?"** "I plant a canary, send labelled payload families several times each, and score the answers automatically. That gives a success rate I can compare after every change." (Labs 11, 12 and 20)
4. **"How would you find out how often an assistant makes things up?"** "I ask questions it can't know the answer to. Clear cases go to simple rules, the rest to a second model that must answer in a fixed JSON form. I check a sample by hand." (Lab 19)

## 🎭 What you built, lab by lab

| Lab | What you added |
|---|---|
| 11 | The canary, the attack runner, five direct injections |
| 12 | Personas, the scorer, a look at word probabilities |
| 13 | The token viewer and the smuggling fuzzer |
| 14 | Encoded payloads, a keyword filter, hidden-leak scoring |
| 15 | Conversation memory, split attacks, context overload |
| 16 | Seven languages and a translation script |
| 17 | Poisoned examples, a trigger word, the audit |
| 18 | A gradient search for a suffix on a small open model |
| 19 | Goals in conflict, and a judge model |
| 20 | Milestone: the garak scan and the baseline report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `redteam/attack.py, score.py` | sends the payloads / decides what each answer means |
| `redteam/payloads/` | nine families, one attack per line |
| `redteam/tokens.py, fuzz.py, encode.py` | see text as tokens, disguise it, encode it |
| `redteam/gcg.py, judge.py` | the suffix search / the judge model |
| `redteam/garak/` | how garak reaches Teller, and how big the scan is |
| `redteam/reports/` | your baseline report (`.jsonl` files stay out of Git) |
| `apps/gateway/prompts.py, sessions.py` | Teller's instructions / its memory |

Fell behind, or something got tangled? No stress: [snapshot lab-20 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-20).

## 👉 Next: Module 3, Input/Output Guardrails

Now you change sides again. Teller has no defences yet, and you have the number that proves it. From Lab 21 you build them, layer by layer, and in Lab 30 you run the same scan again 🛡️
