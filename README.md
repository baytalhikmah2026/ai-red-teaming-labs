# 👋 Welcome to the AI Red Teaming Course: 100 Labs, Attack & Defend LLMs Labs!

This is the companion code for the Udemy course **[AI Red Teaming Course: 100 Labs, Attack & Defend LLMs](https://www.udemy.com/course/ai-security-architect/)** by Bayt Al Hikmah. Over 100 hands-on labs you'll build Teller, an AI assistant for a fictional central bank, and then attack it and defend it like a real AI red team, one small step at a time. 🛠️

Every lab has its own snapshot, so if you ever get stuck or just want to peek ahead, the finished code for that lab is one click away. 🙂

## 🧰 What you'll use

A Multipass Ubuntu 24.04 VM with K3s, Docker, Terraform and Helm; local models through Ollama (Llama 3.2, Llama Guard 3, nomic-embed-text); Python 3.12 with uv, FastAPI, LangChain/LangGraph, Milvus, the MCP SDK, PyRIT, garak, NeMo Guardrails, Presidio, Opacus, Flower and TenSEAL; OpenBao, Keycloak, gVisor, Falco, OPA, Prometheus, Grafana and Loki. No paid accounts or API keys.

## 🚀 How to use the snapshots

- **Just want to look?** Click any lab below. It opens the code as it is at the end of that lab.
- **Want to start a lab from the previous one?** Clone the repository and jump to that lab's snapshot (the tags run from `lab-01` to `lab-100`). For example, to start Lab 13 from the end of Lab 12:

```bash
git clone https://github.com/baytalhikmah2026/ai-red-teaming-labs.git
cd ai-red-teaming-labs
git checkout lab-12
```

## 📄 Cheat sheets, one per module

One picture you can walk around in 3D, with every command, the key words, common errors and interview questions. Open the interactive page, or print the PDF and pin it above your desk. 📌

| Module | Interactive page | PDF |
|---|---|---|
| Module 1: Foundations, Sovereignty & the Local Sandbox | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-01.html) | [PDF](cheatsheets/Module%201%20Cheat%20Sheet.pdf) |
| Module 2: Prompt Injection & Jailbreaking | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-02.html) | [PDF](cheatsheets/Module%202%20Cheat%20Sheet.pdf) |
| Module 3: Input/Output Guardrails | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-03.html) | [PDF](cheatsheets/Module%203%20Cheat%20Sheet.pdf) |
| Module 4: RAG Poisoning & Exfiltration | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-04.html) | [PDF](cheatsheets/Module%204%20Cheat%20Sheet.pdf) |
| Module 5: Securing the Vector Store and RAG | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-05.html) | [PDF](cheatsheets/Module%205%20Cheat%20Sheet.pdf) |
| Module 6: Agentic AI Exploitation | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-06.html) | [PDF](cheatsheets/Module%206%20Cheat%20Sheet.pdf) |
| Module 7: Zero-Trust Orchestration | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-07.html) | [PDF](cheatsheets/Module%207%20Cheat%20Sheet.pdf) |
| Module 8: Model Inversion, Extraction & Privacy | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-08.html) | [PDF](cheatsheets/Module%208%20Cheat%20Sheet.pdf) |
| Module 9: Hardware-Rooted Security & Sovereign Deployment | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-09.html) | [PDF](cheatsheets/Module%209%20Cheat%20Sheet.pdf) |
| Module 10: Red Teaming, Compliance, Capstone | [Open](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-10.html) | [PDF](cheatsheets/Module%2010%20Cheat%20Sheet.pdf) |

## Module 1: Foundations, Sovereignty, and the Local Sandbox

- [Lab 1: Provisioning the Bare-Metal Hypervisor for Sovereign AI](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-01)
- [Lab 2: Deploying the Kubernetes Control Plane for LLM Workloads](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-02)
- [Lab 3: Architecting the Digital Blueprint—Implementing Terraform for IaC AI](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-03)
- [Lab 4: Bootstrapping a Local LLM with Ollama and Llama 3](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-04)
- [Lab 5: Configuring GPU Passthrough and VRAM Allocation](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-05)
- [Lab 6: Establishing the Baseline: First API Calls and Token Generation](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-06)
- [Lab 7: Containerizing the LLM Endpoint with Docker and FastAPI](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-07)
- [Lab 8: Implementing Local Logging and Telemetry for AI Workloads](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-08)
- [Lab 9: Establishing an Air-Gapped Network Policy for Sovereign Models](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-09)
- [Lab 10: Milestone: Completing the End-to-End Local Autonomous Sandbox](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-10)

## Module 2: The Anatomy of the Attack: Prompt Injection & Jailbreaking

- [Lab 11: The Mechanics of Direct Prompt Injection: Bypassing System Prompts](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-11)
- [Lab 12: Roleplay Exploitation: Creating the "DAN" (Do Anything Now) Persona](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-12)
- [Lab 13: Token Smuggling & Obfuscation Techniques](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-13)
- [Lab 14: Base64 and Hexadecimal Encoding Bypasses](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-14)
- [Lab 15: Contextual Overload & Payload Splitting—The Architecture of Stealth](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-15)
- [Lab 16: Exploiting Multilingual Translation Vulnerabilities in LLMs](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-16)
- [Lab 17: Few-Shot Prompt Poisoning – Orchestrating Behavioral Deviation](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-17)
- [Lab 18: Adversarial Suffix Generation (Greedy Coordinate Gradient)](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-18)
- [Lab 19: Competing Objectives: Forcing Model Hallucination](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-19)
- [Lab 20: Automating Jailbreaks: Deploying Fuzzers against Local APIs](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-20)

## Module 3: Architecting the Defense: Input/Output Guardrails

- [Lab 21: Designing a Defense-in-Depth AI Architecture](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-21)
- [Lab 22: Implementing Keyword-Based Input Sanitization](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-22)
- [Lab 23: Deploying Semantic Similarity Filters for Intent Detection](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-23)
- [Lab 24: Integrating Llama Guard for Input/Output Classification](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-24)
- [Lab 25: Configuring NeMo Guardrails for State-Based Dialog Control](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-25)
- [Lab 26: The "Internal Affairs" Protocol — Building a Secondary LLM "Judge"](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-26)
- [Lab 27: The Structural Firewall: Hardening AI Outputs with Pydantic and Regex](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-27)
- [Lab 28: Rate Limiting and Token Quota Management against DoS](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-28)
- [Lab 29: Tuning Guardrail Sensitivity vs. User Experience (False Positives)](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-29)
- [Lab 30: Milestone: Defeating the Automated Fuzzer with Layered Guardrails](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-30)

## Module 4: The Data Layer Threat: RAG Poisoning & Exfiltration

- [Lab 31: Deploying a Local Vector Database (Milvus Standalone)](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-31)
- [Lab 32: The Digital Librarian: Ingesting Enterprise Data for RAG](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-32)
- [Lab 33: The Indirect Prompt Injection — Malicious Payloads in PDF Resumes](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-33)
- [Lab 34: The Poisoned Well — Compromising RAG Pipelines](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-34)
- [Lab 35: The Invisible Courier — Exfiltrating Data via Markdown Image Rendering](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-35)
- [Lab 36: The "Internal Memo" Breach – Mastering and Mitigating Prompt Leaking](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-36)
- [Lab 37: The Ghost in the UI—Cross-Site Scripting (XSS)](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-37)
- [Lab 38: Vector Database Poisoning — Altering the Embeddings Space](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-38)
- [Lab 39: The "Sleeper Agent" Attack: Embedding Time-Delayed Logic in RAG](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-39)
- [Lab 40: The Great Escape: Demonstrating Data Exfiltration](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-40)

## Module 5: Securing the Vector Store and RAG Pipelines

- [Lab 41: Implementing RBAC (Role-Based Access Control) for Vector Search](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-41)
- [Lab 42: Cryptographic Document Signing for RAG Verification](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-42)
- [Lab 43: Creating Sandboxed Document Parsers to Prevent Execution](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-43)
- [Lab 44: The Vector Bloodhound — Embedding Anomaly Detection](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-44)
- [Lab 45: Context Truncation and Strict Payload Boundary Definitions](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-45)
- [Lab 46: The Truth Anchor | Implementing Citations and Grounding Verification](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-46)
- [Lab 47: Sanitizing Markdown and HTML Outputs for UI Integration](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-47)
- [Lab 48: Encrypting Vector Data at Rest and in Transit](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-48)
- [Lab 49: Setting up Dedicated RAG Audit Trails for DORA Compliance](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-49)
- [Lab 50: The Fortress of Knowledge—Architecting a Zero-Trust RAG Pipeline](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-50)

## Module 6: Autonomous Danger: Agentic Exploitation & MCP

- [Lab 51: Defining the Agentic Workflow: Tools, Memory, and the MCP Standard](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-51)
- [Lab 52: Giving the LLM Hands: Enabling Bash Execution and Python REPL](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-52)
- [Lab 53: Tool Calling Hijacking: Forcing the Agent to Execute Malicious Functions](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-53)
- [Lab 54: The Digital Trojan—Exploiting Agentic SSRF](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-54)
- [Lab 55: Privilege Escalation within the Model Context Protocol (MCP)](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-55)
- [Lab 56: Manipulating Agentic Memory: Modifying the Scratchpad](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-56)
- [Lab 57: Chained Agent Attacks | The Escalation of Trust](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-57)
- [Lab 58: Bypassing "Human-in-the-Loop" Confirmation Prompts](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-58)
- [Lab 59: Infinite Loop Attacks: Triggering Agentic Denial of Service](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-59)
- [Lab 60: The Rogue Insider: Agentic Lateral Movement](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-60)

## Module 7: Zero-Trust Orchestration: Defending the Agent

- [Lab 61: Implementing Principle of Least Privilege for LLM Tools](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-61)
- [Lab 62: Sandboxing Tool Execution Environments using gVisor](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-62)
- [Lab 63: The Ironbound Handshake—Deploying mTLS for Agent-to-Tool Communication](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-63)
- [Lab 64: Enforcing Strict API Contracts with OpenAPI Validations](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-64)
- [Lab 65: Building Cryptographic "Human-in-the-Loop" (HITL) Approval Gates](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-65)
- [Lab 66: Ephemeral Execution Workspaces: Destroying the Sandbox Post-Task](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-66)
- [Lab 67: Real-Time Semantic Monitoring of Tool Invocations](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-67)
- [Lab 68: Time-Bounding and Execution Depth Limits for Autonomous Agents](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-68)
- [Lab 69: Network Segmentation for Agent Workloads in Kubernetes](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-69)
- [Lab 70: Milestone: Securing the MCP and Defeating Agentic Lateral Movement](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-70)

## Module 8: Model Inversion, Extraction, and Cryptographic Privacy

- [Lab 71: The Ghost in the Weights – Model Memorization and Privacy Leakage](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-71)
- [Lab 72: The "Secret Ingredient" Breach: Executing Membership Inference Attacks](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-72)
- [Lab 73: Model Extraction Attacks — Stealing the "Brain" via API Queries](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-73)
- [Lab 74: The Phantom Image — Mastering Gradient Inversion & Data Reconstruction](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-74)
- [Lab 75: The Privacy Veil — Implementing Differential Privacy](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-75)
- [Lab 76: Data Redaction Pipelines for PII (Personally Identifiable Information)](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-76)
- [Lab 77: Federated Learning Principles: Training without Centralizing Data](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-77)
- [Lab 78: Watermarking LLM Outputs for Provenance Tracking](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-78)
- [Lab 79: Evaluating Cryptographic Blind Inference](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-79)
- [Lab 80: Mitigating API-Based Model Extraction via Query Shaping Detection](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-80)

## Module 9: Hardware-Rooted Security & Sovereign Deployment

- [Lab 81: The Titanium Enclave: Shielding Model Weights with TEEs](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-81)
- [Lab 82: The Blackwell Fortress: Deploying NVIDIA Blackwell Confidential Computing](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-82)
- [Lab 83: Secure Boot and Verifiable Attestation for GPU Nodes](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-83)
- [Lab 84: The Vault of the Sovereign Mind — Encrypting LLM Weights in Memory](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-84)
- [Lab 85: Architecting an Air-Gapped High-Availability AI Cluster](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-85)
- [Lab 86: Implementing Zero-Trust Network Access (ZTNA) for AI Interfaces](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-86)
- [Lab 87: HSM Integration for AI Key Management: The Root of Trust](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-87)
- [Lab 88: Designing a Multi-Region Failover for Sovereign AI Architectures](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-88)
- [Lab 89: Traffic Inspection for Encrypted AI Payloads](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-89)
- [Lab 90: Milestone: The Fully Sovereign, Hardware-Secured AI Deployment](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-90)

## Module 10: Advanced Red Teaming, Compliance, and the Capstone

- [Lab 91: Automating Red Teaming with PyRIT (Python Risk Identification Tool)](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-91)
- [Lab 92: The Immortal Shield: Architecting CI/CRT Pipelines](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-92)
- [Lab 93: Mapping AI Vulnerabilities to the MITRE ATLAS Framework](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-93)
- [Lab 94: EU AI Act Compliance: Generating the Risk Assessment Framework](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-94)
- [Lab 95: DORA Compliance: Architecting the Operational Resilience Audit](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-95)
- [Lab 96: Incident Response for Autonomous Agent Compromise](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-96)
- [Lab 97: Tabletop Exercise: Defending Against a State-Sponsored AI Attack](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-97)
- [Lab 98: The Grand Synthesis—Auditing the Unified AI Security Stack](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-98)
- [Lab 99: Capstone Briefing & Environment Provisioning](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-99)
- [Lab 100: The PhD Challenge - Defending the Central Bank Sovereign Agent](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-100)

## 🏦 The project: halcyon-ai

This is the AI security sandbox of **Halcyon Reserve Bank**, a fictional sovereign central bank. Halcyon puts an AI assistant, **Teller**, in front of its staff. Across the labs we play both sides: the red team that tries to break Teller, and the blue team that defends it. Everything runs inside one virtual machine on your own computer, `halcyon-01`.

### 🛡️ Rules of engagement

1. We attack only our own sandbox: the VM `halcyon-01` and the services this project creates.
2. We never point a tool, payload or scan at a real company, a real person, a public website or a cloud provider's real services.
3. Every attack has a stop command and a clean-up step. We use them.
4. Secrets (keys, passwords, kubeconfig files) never go into Git.
5. What we learn here is used to defend systems, with permission, at work.

### 🗂️ Where things live

| Folder | What lives there |
|---|---|
| `apps/` | Teller's gateway, the agent, its MCP tools, the approvals service, the web UI and the traffic inspector |
| `cluster/` | How the VM and the K3s cluster are built |
| `infra/terraform/` | The cluster's namespaces, budgets and monitoring stack as code |
| `platform/` | Shared services: Ollama, Milvus, Keycloak, OpenBao, step-ca, the local registry and more |
| `policies/` | Network rules per namespace (the air gap and zero-trust rules) |
| `rag/` | Teller's library: collections, document reading, chunking and signing |
| `redteam/` | The red team's toolkit: attacks, payloads, garak and PyRIT runs, the CI gate |
| `privacy/` | Model inversion and extraction, differential privacy, federated learning, watermarking, PII |
| `attest/` | Hardware-rooted trust: attestation, TPM measured boot, encrypted weights, the HSM |
| `compliance/` | MITRE ATLAS mapping, EU AI Act and DORA checks, incident response, tabletop drills |
| `observability/` | Grafana dashboards |
| `docs/` | Reports and diagrams |
| `scripts/` | Helper scripts: pre-flight checks, certificates, the capstone reset and more |

Everyday commands live in the `justfile`: type `just` to list them. `just preflight` checks your machine, and `just sandbox-check` writes a System Integrity Report for the whole sandbox.

## 🎓 The full course

The videos and the full step-by-step guide for every lab are in the Udemy course [AI Red Teaming Course: 100 Labs, Attack & Defend LLMs](https://www.udemy.com/course/ai-security-architect/) by Bayt Al Hikmah.

---

Stuck on a lab? Ask in the course Q&A, we read every question. 💬 Enjoy the build! 🎉
