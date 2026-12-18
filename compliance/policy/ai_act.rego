# Lab 94: the EU AI Act compliance gate. Each rule adds a reason to stop the release; no reasons, no stop.
# Input: compliance/out/ai-act-input.json (written by compliance/ai_act.py). Rego v1 syntax (OPA 1.x).
package halcyon.ai_act

deny contains msg if {
	some s in input.systems
	s.class == "prohibited"
	msg := sprintf("%s: uses a practice the AI Act prohibits (Art. 5)", [s.id])
}

deny contains msg if {
	some s in input.systems
	s.class == "high-risk"
	some article, ev in s.evidence
	not ev.present
	msg := sprintf("%s: no evidence for %s (missing: %s)", [s.id, article, concat(", ", ev.missing)])
}

deny contains msg if {
	some s in input.systems
	s.class == "high-risk"
	some finding in s.open_findings
	not finding in s.treated
	msg := sprintf("%s: open finding %s has no treatment decision (Art. 9)", [s.id, finding])
}

deny contains msg if {
	some s in input.systems
	s.interacts_with_people
	not s.transparency_notice
	msg := sprintf("%s: people aren't told they're talking to an AI system (Art. 50(1))", [s.id])
}

deny contains msg if {
	input.ci.result != "PASS"
	msg := sprintf("the CI/CRT red-team gate is %s, not PASS (Art. 15)", [input.ci.result])
}
