# EU AI Act risk assessment (Lab 94)

Generated 2026-12-18. Regulation (EU) 2024/1689 as amended by Regulation (EU) 2026/1744. An explanation for the labs, not legal advice.

## Classification

| System | Name | Class | Why |
|---|---|---|---|
| teller-chat | Teller staff assistant (chat and library questions) | **limited** | talks with people: transparency duties of Art. 50(1) |
| trading-agent | Treasury agent (market notes, trade proposals for human approval) | **limited** | talks with people: transparency duties of Art. 50(1) |
| risk-scorer | Customer risk model (/v1/risk/score) | **high-risk** | Annex III point 5(b): creditworthiness of natural persons or their credit score (fraud detection excepted) |

## Evidence for high-risk systems (Art. 9-15)

### risk-scorer

| Article | Evidence | Status |
|---|---|---|
| Art. 9 risk management | docs/reports/atlas-lab-93.md, redteam/reports/pyrit-lab-91.md | ok |
| Art. 10 data and data governance | privacy/reports/dp-audit-lab-75.md | ok |
| Art. 11 technical documentation | docs\compliance\technical-documentation.md | ok |
| Art. 12 record-keeping | compliance/audit_verify.py, compliance/audit-key.pub | ok |
| Art. 13 information for deployers | docs\compliance\technical-documentation.md | ok |
| Art. 14 human oversight | compliance/approvers.yaml, compliance/approve.py | ok |
| Art. 15 accuracy, robustness, cybersecurity | .github/workflows/redteam.yml, apps/gateway/guards/query_shape.py, attest/gate.py | ok |

Open red-team findings: AML.T0005.001, AML.T0137.002.
- AML.T0005.001: mitigate by Head of Model Risk, review by 2027-03-31 (add request-spacing to the Lab 80 detector; until then, weekly review of teller_extraction_score)
- AML.T0137.002: accept by Head of Model Risk, review by 2027-03-31 (gradients never leave the bank (Lab 77 shares only averaged updates); recheck if training is shared)

## When the duties apply

| From | What |
|---|---|
| 2024-08-01 | The AI Act enters into force |
| 2025-02-02 | Definitions, AI literacy (Art. 4) and the prohibited practices (Art. 5) apply |
| 2025-08-02 | Rules for general-purpose AI models, governance and penalties apply |
| 2026-08-02 | General application, including the transparency duties of Art. 50 |
| 2026-12-02 | New Art. 5 prohibitions; Art. 50(2) marking for systems already on the market |
| 2027-12-02 | High-risk duties for Annex III systems (Art. 6(2)), such as credit scoring |
| 2028-08-02 | High-risk duties for AI in products under Annex I (Art. 6(1)) |
