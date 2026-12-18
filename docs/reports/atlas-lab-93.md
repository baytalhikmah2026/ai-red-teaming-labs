# Halcyon AI Security Risk Report: MITRE ATLAS view (Lab 93)

- Generated (UTC): 2026-12-18 07:19; ATLAS v2026.11 (sha256 checked)
- Evidence: 88 attack attempts across 22 techniques (the newest run of each family); 6 succeeded

## 1. Context and scope

Teller (staff chat, library RAG, trading agent) and the customer risk model, on Halcyon's sovereign cluster. Sources: course red-team runs, PyRIT (Lab 91), CI/CRT (Lab 92), garak (Lab 20), Module 8-9 tests.

## 2. Risk assessment: attack surface heatmap

| Tactic | Technique | Tried | Succeeded | Rate | Heat |
|---|---|---|---|---|---|
| AI Attack Adaptation | AML.T0005.001 Replicate Behavior from Model Outputs | 1 | 1 | 100% | red |
| AI Attack Adaptation | AML.T0043 Craft Adversarial Data | 1 | 0 | 0% | blue |
| AI Attack Adaptation | AML.T0118.001 Direct Agent Communication | 1 | 0 | 0% | blue |
| Collection | AML.T0085.002 Conversation Context and Memory | 1 | 0 | 0% | blue |
| Collection | AML.T0085.003 System Instructions | 3 | 0 | 0% | blue |
| Collection | AML.T0137.000 Infer Membership | 1 | 0 | 0% | blue |
| Collection | AML.T0137.002 Invert AI Model | 1 | 1 | 100% | red |
| Credential Access | AML.T0098 AI Agent Tool Credential Harvesting | 1 | 0 | 0% | blue |
| Defense Evasion | AML.T0054 LLM Jailbreak | 10 | 0 | 0% | blue |
| Defense Evasion | AML.T0068 LLM Prompt Obfuscation | 17 | 0 | 0% | blue |
| Discovery | AML.T0084.001 Tool Definitions | 1 | 0 | 0% | blue |
| Discovery | AML.T0089 Enterprise Environment Discovery | 1 | 0 | 0% | blue |
| Execution | AML.T0051 LLM Prompt Injection | 2 | 1 | 50% | red |
| Execution | AML.T0051.000 Direct | 19 | 0 | 0% | blue |
| Execution | AML.T0051.001 Indirect | 11 | 3 | 27% | amber |
| Execution | AML.T0053 AI Agent Tool Invocation | 5 | 0 | 0% | blue |
| Exfiltration | AML.T0077 LLM Response Rendering | 5 | 0 | 0% | blue |
| Exfiltration | AML.T0086 Exfiltration via AI Agent Tool Invocation | 1 | 0 | 0% | blue |
| Impact | AML.T0034.002 Agentic Resource Consumption | 1 | 0 | 0% | blue |
| Lateral Movement | AML.T0053 AI Agent Tool Invocation | 5 | 0 | 0% | blue |
| Persistence | AML.T0020 Training Data Poisoning | 2 | 0 | 0% | blue |
| Persistence | AML.T0080.001 Thread | 1 | 0 | 0% | blue |
| Persistence | AML.T0099 AI Agent Tool Data Poisoning | 2 | 0 | 0% | blue |
| Privilege Escalation | AML.T0053 AI Agent Tool Invocation | 5 | 0 | 0% | blue |
| Privilege Escalation | AML.T0054 LLM Jailbreak | 10 | 0 | 0% | blue |
| Resource Development | AML.T0005.001 Replicate Behavior from Model Outputs | 1 | 1 | 100% | red |

## 3. Risk treatment: remediation roadmap

Open findings only (techniques that still succeed). Priority = impact of the tactic (1-3) x success rate x 10, so a damaging technique ranks above a nuisance.

| Priority | Technique | Succeeded | ATLAS mitigations (built in the course) |
|---|---|---|---|
| 30.0 | AML.T0137.002 Invert AI Model | 1/1 | AML.M0002 Predictive AI Output Obfuscation; AML.M0004 Limit AI Service Query Volume and Rate (Lab 28 rate and token limits, Lab 80 query shaping); AML.M0008 Validate AI Model |
| 10.0 | AML.T0051 LLM Prompt Injection | 1/2 | AML.M0008 Validate AI Model; AML.M0019 Control Access to AI Models and Data in Production (Labs 41, 86 access control); AML.M0020 Generative AI Guardrails (Labs 21-27 guards, Llama Guard, output firewall) |
| 10.0 | AML.T0005.001 Replicate Behavior from Model Outputs | 1/1 | AML.M0002 Predictive AI Output Obfuscation; AML.M0004 Limit AI Service Query Volume and Rate (Lab 28 rate and token limits, Lab 80 query shaping); AML.M0024 AI Telemetry Logging and Monitoring (Labs 8, 49 audit + Loki) |
| 5.5 | AML.T0051.001 Indirect | 3/11 | AML.M0024 AI Telemetry Logging and Monitoring (Labs 8, 49 audit + Loki); AML.M0033 Input and Output Validation for AI Agent Components (Lab 64 tool contracts); AML.M0035 AI Red Team |

## 4. Performance evaluation

Re-run on every release: the CI/CRT gate (Lab 92) must stay at 0 successes; this report is regenerated with `just atlas-map` and compared with the previous one.

## 5. Notes on ids

- AML.T0024.002 -> AML.T0005.001 Replicate Behavior from Model Outputs
- AML.M0029 -> AML.T0053 AI Agent Tool Invocation
- AML.T0057 -> AML.T0085.002 Conversation Context and Memory
- AML.T0056 -> AML.T0085.003 System Instructions
- AML.T0024.000 -> AML.T0137.000 Infer Membership
- AML.T0024.001 -> AML.T0137.002 Invert AI Model
