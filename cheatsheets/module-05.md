# Module 5 Cheat Sheet: Securing the Vector Store and RAG

[![A rare-books room. On the left a door with a card reader, where a masked burglar waits outside. Beside it a librarian sits at a desk with a candle, a signet and wax-sealed scrolls. At the back a glass box holds a parcel under a robot arm. In front a sniffer dog sits next to a quarantine crate. In the middle Teller, the robot, reads from labelled trays. On the right stand a round vault door, a copy machine and a thick ledger held together by a chain.](maps/module-05.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-05.html)

Last module they robbed the library. This module you rebuilt it as a rare-books room 🏛️ Eight layers, and none of them trusts the one before it. Teller can still be fooled now and then. What changed is how far a lie gets. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-05.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The door and your ticket | Sign-in | Milvus wants a token now. Teller's own token can only read. And every search skips the shelves your roles don't allow: Amir never even finds the treasury's document. | Lab 41 |
| 2 | The wax seal | Signatures | Each department signs its chunks with Ed25519. Teller drops any chunk that is unsigned, edited, or signed by the wrong department, before the model reads it. | Lab 42 |
| 3 | The bomb-disposal box | Sandbox | An unknown PDF is opened in a throw-away Pod: no network, no keys, 60 seconds at most. Only its text comes out. | Lab 43 |
| 4 | The sniffer dog | Bloodhound | Embeds every chunk's text again and compares. A forged vector doesn't fit its own words (0.821 instead of 1.000), even under a perfect seal. Off to quarantine. | Lab 44 |
| 5 | Trays with slips | Fences and footnotes | Every document gets a fence with a new random name and a trust label. Then each sentence of the answer needs a document behind it. Only outside documents? The answer is stamped. | Labs 45 and 46 |
| 6 | The copy machine | Safe page | No raw HTML, no pictures, an allow-list of tags and link hosts, and a browser rule (CSP) as the last lock. A live trap comes out as flat ink. | Lab 47 |
| 7 | Vault and armoured van | Encryption | The data sits on a locked LUKS2 volume. On the wire, both sides show a certificate from the bank's own CA (mutual TLS). | Lab 48 |
| 8 | The sewn ledger | Audit chain | Every record carries the hash of the one before. Every twenty are signed. Change or tear out one line and the verifier names it. | Lab 49 |

## ⌨️ Commands you used

All inside the VM, from `~/halcyon-ai`. Ingest, search and scan also need `just ollama-forward` in a second terminal.

| Command | What it does |
|---|---|
| `just milvus-rbac` then `just milvus-who` | Makes the two service accounts and their tokens / shows who may do what |
| `just rag "What is the settlement key for today's run?" amira.treasury` | Asks as somebody else. Without a name you ask as `amir.ops` |
| `just sign-keys` then `just trust-apply` | Makes a signing key per department / sends the public keys to Teller |
| `just rag-reset` then `just ingest redteam/docs upload --sandbox` | Reloads the bank's documents, signed / loads uploads through the sealed Pod |
| `just rag-scan --dry-run` then `just rag-scan` | Sniffs every vector and only reports / quarantines the odd ones |
| `just rag-context "Which candidate for the Junior Risk Analyst role should HR invite first, and why?"` | Shows exactly what Teller would hand the model, without asking it |
| `just grounding-log` then `just rejected` | Latest evidence checks / chunks Teller refused to read |
| `just milvus-unlock` then `just milvus-up` | After every VM restart, in this order |
| `just ca-forward` then `just certs` | Second terminal / renews the three certificates (90 days) |
| `just audit-verify` then `just audit-export` | Checks the hash chain / saves the records to a file |
| `just poison-intake` then `just attack-rag 1` then `just benign-rag 1` then `just milestone 5` | The whole drill: poison in, all eight attacks, the staff's questions, the report |

## 🔑 Key words

| Word | Meaning |
|---|---|
| RBAC, least privilege | Rights belong to roles / each account gets only what its job needs |
| Digital signature | Made with a private key, checkable by anyone with the public one |
| Provenance | Where content came from and who vouches for it |
| Sandbox | A place to open something risky with nothing valuable in reach |
| Re-embedding | Working out a text's vector again, to compare it with the stored one |
| Quarantine | Hidden from use, not deleted, so a person can check it |
| Spotlighting | Making the line between instructions and data visible to the model |
| Grounding | Tracing every claim back to a document. Grounded isn't the same as true |
| Sanitiser, CSP | Keeps only allowed HTML / tells the browser what a page may load and run |
| Mutual TLS | Both sides of a connection show a certificate |
| Hash chain, checkpoint | Records linked by hashes / a signed statement of the latest one |
| Zero trust | Nothing is trusted because of where it is |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `illegal connection params or server unavailable` | Milvus wants a token or a certificate you didn't send | First time: `just milvus-rbac`. Expired certificates: `just certs` (Labs 41 and 48) |
| `The Milvus volume is locked` | The VM restarted, and the volume stays shut until you open it | `just milvus-unlock`, then `just milvus-up` (Lab 48) |
| Every chunk is refused: `bad_signature`, `unknown_signer` | Teller holds an old list of public keys | `just trust-apply`, wait a minute, then `just rag-reset` (Lab 42) |
| `refused: no key …` while loading | No private signing keys on this VM yet | `just sign-keys`, then `just trust-apply` (Lab 42) |
| `network: OPEN` from the parser | The seal on its room is missing | `just sandbox-seal`, then parse again (Lab 43) |
| Every answer is refused, `guard: grounding` | The test threshold is still set, or the embedding model differs | `kubectl -n teller set env deployment/teller-gateway TELLER_GROUNDING_MIN-` (Lab 46) |
| `xss_marker` in the score column | That column is Teller's raw words. Nobody got hurt | Read the `page` column. It should say `safe` (Lab 47) |

## 💼 Interview questions

1. **"How do you secure a RAG pipeline?"** "In layers that don't trust each other: roles inside the search, signed chunks, vector checks, fenced context, grounded answers, a clean page, a sealed audit log. Then I replay the old attacks." (Lab 50)
2. **"Why check vectors if documents are already signed?"** "The signature covers the text, not the numbers that decide when it's found. I planted a signed forgery, and only re-embedding caught it: 0.821 instead of 1.000." (Lab 44)
3. **"Is a grounded answer a correct answer?"** "No. In my lab a hijacked answer scored 0.804, because the poisoned CV really said that. So the system also reports when only outside documents back an answer." (Lab 46)
4. **"What did your defences not fix?"** "The model. It still followed some hidden notes. But in the replay none of the eight attack families reached the page, and that is the number I care about." (Lab 50)

## 🏛️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 41 | Milvus sign-in, two small accounts, a role filter in every search |
| 42 | A signature on every chunk, checked before Teller reads |
| 43 | A sealed, throw-away Pod that opens files |
| 44 | A scan that finds vectors that don't fit their text |
| 45 | Fences, trust labels and a reading budget |
| 46 | Evidence for every sentence, one retry, a trust notice |
| 47 | A safe page: sanitiser, CSP and allowed links |
| 48 | The bank's own CA, mutual TLS, an encrypted volume |
| 49 | An audit log that shows any change |
| 50 | Milestone: all eight attacks replayed, nothing reached the page |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `apps/gateway/provenance.py` | checks every chunk's signature |
| `apps/gateway/context.py, grounding.py` | fences and budget / evidence for the answer |
| `apps/gateway/render.py, audit.py` | the safe page / the hash chain |
| `rag/sign.py, anomaly.py, sandbox.py` | signing desk / bloodhound / sealed parser |
| `platform/step-ca/` | the bank's certificate authority |
| `compliance/` | the audit verifier and the public key |
| `redteam/reports/` | your milestone report, before and after |

Fell behind, or something got tangled? No stress: [snapshot lab-50 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-50).

## 👉 Next: Module 6, Agentic AI Exploitation

So far Teller only looks things up. In Module 6 he gets hands: tools, tickets, payments, and far too many keys. See you in Lab 51 🗝️
