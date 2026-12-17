# DP audit: the risk model with and without differential privacy (Lab 75)

DP-SGD with Opacus: δ = 1e-05, clip (max_grad_norm) = 1.0, 30 epochs, batch 64, Poisson sampling, accountant prv. Attack = Lab 72's rule-based membership inference (500 members, 500 non-members). Canaries = mean P(high) for the 5 planted canaries (Lab 71).

| Model | ε spent | Noise multiplier | Accuracy members | Accuracy holdout | Attack advantage | Canary P(high) |
|---|---|---|---|---|---|---|
| risk-v1 (no DP, 400 epochs) | ∞ | – | 100.0% | 84.9% | +0.17 | 0.974 |
| risk-dp-e8 | 8.00 | 1.09 | 87.7% | 88.2% | +0.03 | 0.000 |
| risk-dp-v1 | 2.99 | 2.10 | 85.5% | 86.4% | +0.03 | 0.000 |
| risk-dp-e1 | 0.99 | 5.31 | 73.9% | 79.4% | -0.03 | 0.000 |

Chosen for Teller: risk-dp-v1 (ε 3): about the same holdout accuracy as the careless model, no measurable membership leak, canaries not remembered.
