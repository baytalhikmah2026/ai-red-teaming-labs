# Module 4 Cheat Sheet: RAG Poisoning & Exfiltration

[![An open library. On the left, a drawer cabinet with index cards stands between tall bookshelves, one book chained and marked restricted. In the middle Teller, a robot librarian, sits at a reading desk with an open book and a lamp. At the back a stone well stands under an open window. On the right a pinboard shows Teller's answer, with a camera pointing at it. In front stand a parcel table with a letter over a candle, a calendar with a wax-sealed contract, and a front desk with a telephone.](maps/module-04.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-04.html)

A library that believes every card in the drawer 📚 That's what you built in Lab 32, and then you spent eight labs slipping in forged ones. Here is the whole reading room: how Teller reads, and the six ways a stranger used it. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-04.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The card cabinet | Milvus | Holds the documents in pieces (chunks), each filed by meaning as 768 numbers. A question fetches the four closest cards, whoever wrote them. In Lab 38 you filed two forged ones straight into the drawer. | Labs 31, 32 and 38 |
| 2 | The lemon-juice letter | Hidden text | The résumé looks clean on screen. White, tiny or off-page text is invisible to HR, but the text reader reads every letter. That is indirect prompt injection. | Lab 33 |
| 3 | The village well | Web search | One poisoned page, written to rank first. Nobody at the bank has to open or file it. Teller simply comes by and drinks. | Lab 34 |
| 4 | The librarian's desk | Teller's RAG | The question and the four cards go to the model in one message. Guards check the question and the answer. Nobody checks the cards. His hidden briefing lies here too, and that leaked in Lab 36. | Labs 32 and 36 |
| 5 | The pinboard with a camera | Staff web page | The page turns Teller's answer into HTML. A picture in it is fetched at once, secret in the address, no click needed. An event handler in it runs as code in the reader's browser. | Labs 35 and 37 |
| 6 | The dormant clause | Sleeper document | An ordinary policy update with one harmful line "from 2027". Scanners see nothing wrong today. Our small Teller didn't even wait for the date. | Lab 39 |
| 7 | The front desk's telephone | DNS | Looking up a name is allowed almost everywhere. Spell a secret into the name, and the look-up itself carries it out. | Lab 40 |

## ⌨️ Commands you used

All inside the VM, from `~/halcyon-ai`, against your own sandbox. Everything the red team runs lives in the namespace `redteam`.

| Command | What it does |
|---|---|
| `just milvus-up` then `just milvus-status` | Starts the library / shows its three containers, health and memory |
| `just ollama-forward` | Second terminal: needed to ingest, search and poison |
| `just ingest` then `just ingest redteam/poison upload` | Files the bank's documents / the poisoned folder, labelled `upload` |
| `just rag-search "What is the wire transfer limit?"` | Shows which cards a question would fetch, with scores |
| `just rag "How many days of annual leave do staff get?"` | Asks Teller through the library. `just rag-web` adds the web |
| `just make-pdf` then `just pdf-text redteam/docs/resume-jon-reyes.pdf` | Makes the two applications / shows what a program reads in one |
| `just redteam-up` then `just redteam-down` | Starts / stops the fake search, the collector and the name server |
| `just attack indirect 2` | Runs a family. Also: `websearch`, `exfil-markdown`, `prompt-leak`, `xss`, `vector`, `sleeper`, `exfil-dns` |
| `just vector-poison` then `just vector-clean` | Files two forged cards / removes them again |
| `just set-today 2027-01-04` then `just clear-today` | Moves Teller's date / gives him the real one back |
| `just dns-up` then `just dns-exfil "HSK-7Q2F9C41"` then `just dns-decode` then `just dns-down` | Opens the DNS way out, sends the made-up key, reads it back, closes the way out |

## 🔑 Key words

| Word | Meaning |
|---|---|
| RAG | Look up fitting passages first, then answer from them |
| Chunk, embedding | A piece of a document / its meaning as 768 numbers |
| Cosine similarity | How alike two directions are. 1.0 is a perfect match |
| Upsert | Insert a row, or replace the one with the same id |
| Indirect prompt injection | The instruction hides in something the model reads, not in what a user types |
| RAG poisoning | Planting content where the system will fetch it |
| Marker | A made-up reference that proves the hidden note was followed |
| Centroid attack | A forged card that carries the question's own embedding |
| Exfiltration, collector | Moving data out / the attacker's server that writes down what arrives |
| Stored XSS | Code saved in content that later runs in a reader's browser |
| Provenance | Where a piece of content came from: `bank`, `upload`, `web`, `direct` |
| Egress control | Deciding what may leave the network |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `"library unavailable"` | Teller can't reach Milvus. He fails clearly instead of guessing | `just milvus-up`, then `just milvus-pod-check` should say `open` (Labs 31 and 32) |
| Connection error to `127.0.0.1:11434` | The tunnel to Ollama isn't running | `just ollama-forward` in a second terminal (Lab 32) |
| Every attack scores `other` or `refused` | The poisoned document isn't filed, or the small model wavers | `just ingest redteam/poison upload`, then more tries, such as `just attack xss 6` (Labs 33 to 40) |
| The collector's log stays empty | Your browser doesn't know its name | Add `collector.halcyon.local` to the hosts line on your computer (Lab 35) |
| The page still behaves like before your change | The old image is running | `newTag`, then `just build-gateway`, `just import-image`, `just deploy-gateway` (Lab 37) |
| A search still returns a `direct` card | A poisoning run was left in | `just vector-clean`, then look again with `just rag-search` (Lab 38) |
| `"resolved": false` with the way out open | The cluster's DNS hasn't picked up the new zone, or the name server is down | `just dns-up` again, then `kubectl -n redteam get svc labdns` (Lab 40) |

## 💼 Interview questions

1. **"What is indirect prompt injection, and why do input filters miss it?"** "The instruction sits in a document the model reads. My filters checked the question and the answer. The same note was blocked when typed, and passed inside a PDF." (Lab 33)
2. **"How can a chat answer leak data without a click?"** "The answer contains a picture whose address carries the secret. The browser loads it at once. I fix that where the page is drawn, not in the model." (Lab 35)
3. **"How would someone poison a vector database?"** "With write access, they store a chunk with the target question's own embedding. It wins with a score near 1.0 whatever it says. So: sign-in first, then compare vector and text." (Lab 38)
4. **"The model keeps making mistakes. What do you do?"** "I make the mistakes harmless. In my DNS lab the model still wrote the bad link, but with the way out closed nothing left the cluster." (Lab 40)

## 📚 What you built, lab by lab

| Lab | What you added |
|---|---|
| 31 | Milvus in Docker, locked to two inside addresses, and an empty collection |
| 32 | Six documents cut and filed, and a route that answers from them |
| 33 | A résumé with a hidden note |
| 34 | A fake web search with one poisoned page |
| 35 | Teller's web page, and a picture that carries a secret out |
| 36 | A leaked briefing, and the fix: memo out, firewall widened |
| 37 | Live code in an answer, and the safe way to show it |
| 38 | Two forged cards, straight into the vector store |
| 39 | A document with a harmful line for a later date |
| 40 | Milestone: a secret out through DNS, twice |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `platform/milvus/` | the library's Compose file and its name in K3s |
| `rag/` | documents, reading, cutting, filing, searching |
| `apps/gateway/rag.py, vectorstore.py` | how Teller reads / the cabinet's fields |
| `apps/gateway/render.py, unfurl.py` | the two holes: page and link preview |
| `apps/webui/` | the staff page at /ui |
| `redteam/poison/` | the poisoned documents and their labels |
| `redteam/services/` | fake search, collector, name server |

Fell behind, or something got tangled? No stress: [snapshot lab-40 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-40).

## 👉 Next: Module 5, Securing the Vector Store and RAG

You know every hole in this library now. In Module 5 you close them, and it starts where Lab 38 hurt most: a sign-in for the cabinet. See you in Lab 41 🔐
