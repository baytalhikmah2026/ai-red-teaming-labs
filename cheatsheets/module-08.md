# Module 8 Cheat Sheet: Model Inversion, Extraction & Privacy

[![A bakery. Teller, the robot, sits at a table with a cake marked Thursday. On the left a visitor with a magnifying glass holds a slice, and behind them a lamp throws the shadow of a statue onto a screen, next to a lump of clay. On the back wall hangs a recipe with blacked-out lines. On the right stand three small bakeries around one mixing bowl, a glass box with gloves, and a customer with a tall stack of cake boxes. In front stands a lemon cake with a small book.](maps/module-08.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-08.html)

Nobody breaks in this time 🍰 A bakery has a secret recipe and tasters who love to talk. Visitors only ask friendly questions, and still walk out with the recipe. You learned how they do it, and how to bake so that it no longer works. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-08.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | Knows it by heart | Memorisation | Trained 400 times on the same customers, the model stops learning the pattern and starts remembering people. Planted records, the canaries, show it. | Lab 71 |
| 2 | One slice is enough | Membership | The attacker sees only answers. "Was this customer in your data?" The model is a little too sure about people it knows, and that gives them away. | Lab 72 |
| 3 | The one who buys everything | Extraction | A thousand made-up customers, scored through your own API, are enough to train a copy. A detector now looks at the shape of the questions. | Labs 73 and 80 |
| 4 | A statue from its shadow | Gradients | A training update isn't harmless. Shape a fake customer until it casts the same shadow, and you have the real one, down to the decimal. | Lab 74 |
| 5 | Small bites and a veil | Privacy noise | Differential privacy: each customer's influence is capped and measured noise hides the rest. The promise has a number, ε. Smaller means more private. | Lab 75 |
| 6 | The blacked-out names | Redaction | Names, emails and numbers become labels like <PERSON> before any model reads them, and once more on the way out. The log keeps only counts. | Lab 76 |
| 7 | Three bakeries, one recipe | Federated | Each branch trains at home and sends only weights. Together they beat every branch alone. Private by itself? No, updates can leak too. | Lab 77 |
| 8 | A hint of lemon | Watermark | A secret key nudges the word choices. Nobody tastes it, but the key can count it. A good paraphrase washes it out. | Lab 78 |
| 9 | Baking through the gloves | Blind scoring | The bank calculates on encrypted numbers and never sees them. Only the customer can open the answer. It costs far more data and time. | Lab 79 |

## ⌨️ Commands you used

All inside the VM, from `~/halcyon-ai`. Every customer here is made up, and you attack only your own models.

| Command | What it does |
|---|---|
| `just privacy-train` then `just privacy-train 60` | Makes the customers and trains the risk model with 400 passes, the careless way / with only 60 |
| `just memorise` then `just canary-llm` | Has the risk model remembered people? / The same test with a small language model |
| `just leak-scan privacy/out/llm-canary.log` | Searches any text for customer data |
| `just mia` then `just mia risk-dp-v1` | Membership attack on the careless / the private model |
| `just extract 1000` then `just staff-scoring` | The theft through the API / an ordinary day of an analyst, for comparison |
| `just dlg 1` then `just dlg 32` | Rebuilds customers from one update, with 1 or 32 customers in it |
| `just dp-train 3` then `just dp-audit` | Trains with ε 3 / compares four models and writes the report |
| `just risk-model-apply risk-dp-v1` | Gives the gateway the private model. No new code, only a new file |
| `just ingest privacy/docs bank --redact` | Loads documents without the personal data. Needs `just milvus-up` |
| `just fl-run` then `just fl-stop` | Three branches train together / stops the coordinator, which would keep running |
| `just watermark` then `just blind` | Signs and checks generated text / scores a customer on encrypted numbers |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Memorisation | The model stores single records, not only the pattern |
| Canary | A planted record that shows whether something leaks |
| Overfitting | Much better on its own training data than on anything new |
| Advantage | How much better than guessing an attack is. 0 is guessing |
| Shadow model | The attacker's look-alike, for studying how members are answered |
| Gradient | How each weight should change after looking at some data |
| ε (epsilon) | The privacy budget. Smaller means one person counts for less |
| Clipping | The cap on how far one record may push the model |
| PII | Information that identifies a person |
| FedAvg | Averaging the branches' weights into one shared model |
| z-score | How far above chance a count is. Here, above 3 means "ours" |
| CKKS | Encryption you can calculate with, for ordinary decimal numbers |
| Off-distribution | Unlike anything in the training data |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `No module named 'torch'` or `'art'` | The heavy packages load only with their group | Use the `just` recipes, or add `uv run --group ml` (Labs 71 and 73) |
| The membership attack is close to 50% | The careful 60-pass model is still in place | `just privacy-train`, then again (Lab 72) |
| `the risk model is for credit staff` | That's the role check, working | Ask as `omar.credit` (Lab 73) |
| `risk model not loaded` | The ConfigMap is missing or younger than the Pod | `just risk-model-apply` (Lab 73) |
| The gateway won't start and mentions `en_core_web_lg` | Presidio wants to download its large language model | `apps/gateway/pii.py` must name `en_core_web_sm` (Lab 76) |
| A name or phone number isn't redacted | The small model doesn't know the name, or the number has no clue word next to it | Add the name to the customer directory. Try texts with `just pii-check` (Lab 76) |
| Federated run waits for nodes | The simulation isn't set to three branches | `just fl-stop`, then `just fl-run` (Lab 77) |
| The thief never stops, it only waits | That's the rate limit, not the detector | Check that the gateway runs the `lab-80` image (Lab 80) |

## 💼 Interview questions

1. **"How can a model leak data if nobody has access to it?"** "Through its answers. I trained a model that was right on all its own customers and weaker on new ones. That difference alone told an attacker who was in the training data." (Labs 71 and 72)
2. **"Isn't a rate limit enough against model theft?"** "It only makes it slower. I copied my own model through its API on a normal account, in minutes. What helps is looking at the pattern of the questions, and I also showed how to get around my own detector." (Labs 73 and 80)
3. **"What does ε mean in differential privacy?"** "It's how much one person may change the model. I compared several values, and ε 3 kept the quality while the attack fell back to guessing. A very large ε promises almost nothing." (Lab 75)
4. **"Is federated learning private?"** "Not by itself. The data stays at home, but the updates travel, and I rebuilt a customer from a single update. It needs secure aggregation or noise on top." (Labs 74 and 77)

## 🍰 What you built, lab by lab

| Lab | What you added |
|---|---|
| 71 | A model that remembers five planted customers |
| 72 | Who was in the training data? Asked from outside |
| 73 | A copy of your model, through your own API |
| 74 | A customer rebuilt from one training update |
| 75 | Noise with a promise, and the private model goes live |
| 76 | Personal data out, before any model reads it |
| 77 | Three branches, one model, no customer data on the road |
| 78 | An invisible signature in generated text |
| 79 | A score for a customer the bank never sees |
| 80 | An alarm for model theft, and its limits |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `privacy/customers.py` | the made-up customers and the canaries |
| `privacy/attacks/` | membership, extraction, gradients |
| `privacy/dp_train.py` | training with differential privacy |
| `privacy/reports/` | the audit report, your evidence |
| `privacy/federated/` | the three branches, a project of its own |
| `apps/gateway/pii.py` | the redaction |
| `apps/gateway/guards/query_shape.py` | the detector for model theft |

Fell behind, or something got tangled? No stress: [snapshot lab-80 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-80).

## 👉 Next: Module 9, Hardware-Rooted Security & Sovereign Deployment

The recipe is safe from visitors. But who watches the owner of the kitchen? In Module 9 you go down to the hardware, where even the machine's administrator can't look in. See you in Lab 81 🔒
