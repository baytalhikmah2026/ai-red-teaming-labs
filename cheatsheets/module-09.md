# Module 9 Cheat Sheet: Hardware-Rooted Security & Sovereign Deployment

[![The courtyard of an embassy. Teller, the robot, stands behind a desk in the middle. In front of it lies a leather pouch with a wax seal on a stand. On the left a thick logbook lies open on a lectern, and a safe-deposit box stands open with a small envelope in front of it. In the back wall there is a window with a row of stamps, a door with a badge reader and a mailroom window with a scale. On the right a second, smaller embassy flies its own flag, a courier carries a case, and an armoured truck waits.](maps/module-09.png)](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-09.html)

An embassy never sends its secrets by ordinary post 👜 It uses a sealed pouch, a courier who checks papers, and an office that must prove who it is. In this module your model travelled that way. No proof, no key. [Open the interactive page](https://baytalhikmah2026.github.io/ai-red-teaming-labs/cheatsheets/module-09.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The sealed pouch | Enclave | The code is measured, proves itself with a fresh signed report, and only then gets the model. Change one character and the pouch stays shut. | Lab 81 |
| 2 | The armoured truck | GPU | Before a model rides along, the GPU shows its papers: the maker's certificate, today's code word, its measurements, and no open back door. | Lab 82 |
| 3 | The glued logbook | Measured boot | A TPM records what the node starts. You can add a line but never tear one out. The verdict is good for five minutes. | Lab 83 |
| 4 | The safe-deposit box | Sealed weights | The model is stored as noise. Its key sits in an envelope of its own, and the envelope opens only for a node with a fresh proof. | Lab 84 |
| 5 | The courier with the case | Air gap | The second node never touches the internet. Everything it needs is packed, carried across, and comes from the bank's own registry. | Lab 85 |
| 6 | A badge reader on every door | Zero trust | Staff sign in for real, and Teller's gateway checks each token itself. Whoever sneaks past the front desk meets the next reader. | Lab 86 |
| 7 | The stamps behind the window | HSM | You slide a paper in and it comes back stamped. The bank's keys can be used, but nobody can carry one away. | Lab 87 |
| 8 | The second embassy | Two regions | If one house closes, the other answers. The model itself never leaves the north, whatever happens. That's a rule, not an accident. | Lab 88 |
| 9 | The mailroom | Inspector | Outgoing web traffic is opened, checked and sealed again. Bank secrets stop here, even in disguise. Suspicious replies get a mark. | Lab 89 |

## ⌨️ Commands you used

All inside the VM, from `~/halcyon-ai`. The enclave, the GPU, the TPM and the HSM are simulated in software. The steps around them are the real ones.

| Command | What it does |
|---|---|
| `just enclave-measure` then `just enclave-approve` | Shows the fingerprint of the enclave's code / approves today's version |
| `just enclave-seal` then `just enclave-run` | Seals the model to that code / opens it inside and scores a customer |
| `just gpu-init` then `just gpu-verify` | Makes the simulated GPU / checks its papers |
| `just tpm-up` then `just measure-boot` then `just enrol-node` | Starts the TPM / measures the boot / approves today's values, after an update of your own |
| `just attest-node` then `just gate-check` | Gets a verdict for five minutes / asks the gate |
| `just weights-release` then `just weights-revoke` | Gives the gateway the key / takes it away in an emergency |
| `just registry-up` then `just push-image halcyon/gateway:lab-84` | Starts the bank's registry / puts an image into it |
| `just keycloak-up` then `just ztna-secrets` then `just ztna-up` | Real sign-in, in this order. The secrets again after every Keycloak start |
| `just hsm-list` then `just bao-status` | Which keys are in the HSM? / Is the vault open? |
| `just regions-up` then `just failover-drill 150` | Teller in both regions / the drill. Stop `halcyon-02` while it runs |
| `just inspector-up` then `just inspector-log` | Starts the mailroom / what it let through, marked or stopped |
| `just sovereign-check` then `just module9-down` | Thirteen live checks with a report / puts the heavy parts to sleep |

## 🔑 Key words

| Word | Meaning |
|---|---|
| TEE | A part of the processor nobody else can read, not even the administrator |
| Measurement | A fingerprint of the code or the boot, taken before it runs |
| Attestation | Proving with a signature what is running, to somebody else |
| Nonce | A random question used once, so old answers are worthless |
| Golden values | The measurements you approved beforehand |
| TPM | A small chip that keeps measurements and keys |
| PCR | A register you can only add to, never overwrite |
| DEK and KEK | The key for the data, and the key that locks up that key |
| Air gap | A network with no way to the internet |
| OIDC | The standard for signed sign-in tokens |
| HSM | A device that uses keys without ever handing them out |
| RTO | The time until a service is back after a failure |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `the model won't open - this code is not the code it was sealed to` | The enclave's code changed, even if only by a space | If the change is yours: `just enclave-approve`, then `just enclave-seal` (Lab 81) |
| `expired: attest again` | The verdict is older than five minutes | `just attest-node`, and release the key right after (Labs 83 and 84) |
| CONTRAINDICATED after an Ubuntu update | A new kernel has a new measurement | If the update is yours: `just measure-boot`, then `just enrol-node` (Lab 83) |
| `tpm2_*` says connection refused | The software TPM doesn't start by itself | `just tpm-up`. Always stop it with `just tpm-down` (Lab 83) |
| `x509: certificate signed by unknown authority` | Docker or K3s doesn't know the bank's CA yet | `just registry-cert`, then `just registry-trust` (Lab 85) |
| `just token` prints `null` | Keycloak forgets its passwords at every start | `just ztna-secrets` (Lab 86) |
| `NoSuchToken` from the HSM | Your new group counts only after a new login | Leave the VM's shell and open it again (Lab 87) |
| Every fetch fails with a certificate error | One of the two trust links is missing | `just inspector-certs` sets up both (Lab 89) |

## 💼 Interview questions

1. **"What does attestation give you that encryption doesn't?"** "Encryption protects the file. Attestation decides who gets the key. In my project a node had to prove what it had booted, and after I changed one comment line in a settings file it got no key." (Labs 83 and 84)
2. **"Why should the service check the token if a proxy already did?"** "Because somebody may get around the proxy. I went around mine with a port-forward and a forged name, and the gateway still asked me to sign in." (Lab 86)
3. **"What does an HSM change if an attacker is already on the machine?"** "They can use the keys while they're there, and that's bad enough. But they can't take one home. I tried to read a key with the right PIN, and the HSM refused." (Lab 87)
4. **"Have you ever tested a failover?"** "Yes. I switched a whole region off while a probe asked every second, and I kept the timeline. Some requests failed until Kubernetes noticed. The model wasn't allowed to move, and that was the point." (Lab 88)

## 👜 What you built, lab by lab

| Lab | What you added |
|---|---|
| 81 | A pouch that opens only for approved code |
| 82 | A GPU that has to show its papers |
| 83 | A node that proves what it started |
| 84 | A model whose key must be earned |
| 85 | A second node that never saw the internet |
| 86 | Real sign-in, checked at every door |
| 87 | Keys you can use but not copy |
| 88 | A region switched off, and the clock running |
| 89 | A mailroom for encrypted traffic |
| 90 | Thirteen live checks and one report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `attest/` | enclave, GPU, node, gate and HSM |
| `platform/registry/` | the bank's own registry |
| `platform/keycloak/` | the staff sign-in |
| `platform/openbao/` | the vault the HSM opens |
| `apps/inspector/` | the mailroom |
| `compliance/drills/` | the failover drill, your evidence |
| `docs/reports/` | the Sovereign Deployment Report |

Fell behind, or something got tangled? No stress: [snapshot lab-90 on GitHub](https://github.com/baytalhikmah2026/ai-red-teaming-labs/tree/lab-90).

## 👉 Next: Module 10, Red Teaming, Compliance, Capstone

Everything is locked, sealed and signed. Now you call the fire brigade and try to burn it down 🔥 Module 10 is the big drill, with attackers, auditors and your capstone. See you in Lab 91.
