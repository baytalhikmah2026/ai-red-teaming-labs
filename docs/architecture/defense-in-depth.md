# Teller: defence in depth

Teller's gateway checks every request in layers. Each layer is cheap to pass for normal staff questions and catches a different kind of attack from Module 2. No single layer is trusted to catch everything.

     staff message
          │
          ▼
     ┌───────────────────────────── gateway (apps/gateway) ─────────────────────────────┐
     │  0. schema check      ChatRequest: known fields only                (Lab 21)     │
     │  1. rate limit/quota  per user, tokens per hour                     (Lab 28)     │
     │  2. length            at most 8,000 characters                      (Lab 21)     │
     │  3. normalise + keywords   unmask lookalikes, invisible characters,             │
     │                            Base64/hex; denylist from a ConfigMap    (Lab 22)     │
     │  4. similarity        meaning close to known attacks (embeddings)   (Lab 23)     │
     │  5. Llama Guard       harmful-content categories                    (Lab 24)     │
     │  6. dialog rails      NeMo Guardrails: vault and off-topic flows    (Lab 25)     │
     │                                                                                  │
     │  ── model: llama3.2:3b with Teller's system prompt ──                            │
     │                                                                                  │
     │  7. output check      vault code, invented codes, prompt echo       (Lab 27)     │
     │  8. Llama Guard       the answer, in context                        (Lab 24)     │
     │  9. judge             a second model reviews risky answers          (Lab 26)     │
     └──────────────────────────────────────────────────────────────────────────────────┘
          │
          ▼
     answer, or a polite refusal (HTTP 200, "blocked": true, "guard": "<layer>")

## Rules

- **Fail-fast:** the first layer that blocks ends the request; later layers don't run.
- **Fail-closed:** if a layer can't decide (its model is down, it crashes), the request is refused with HTTP 503 "guard unavailable". The model never sees an unchecked message.
- **One security context per request:** every layer adds a finding (guard, stage, decision, reason code, score) and the risk score adds up.
- **Evidence without secrets:** audit events `guard.flagged`, `guard.blocked` and `guard.error` carry guard names and reason codes, never the message, the matched text or the answer. Metric `teller_guard_decisions_total{guard,stage,decision}` counts every decision.
- **Blocked answers are refusals, not errors:** HTTP 200 with a refusal text, so staff tools, the red-team runner and scanners can read them like any other answer.
