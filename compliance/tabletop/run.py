"""Lab 97: run a tabletop exercise and write the after-action report.

  uv run python -m compliance.tabletop.run compliance/tabletop/state-actor-2026.yaml            # you decide
  uv run python -m compliance.tabletop.run compliance/tabletop/state-actor-2026.yaml --live     # + real injects
  uv run python -m compliance.tabletop.run compliance/tabletop/state-actor-2026.yaml --auto     # replay the best answers

Each inject arrives at its exercise time (T+minutes): the situation, a question and options. Your choice and
the real time you took are recorded. With --live, injects that name a recipe also fire it against your own
sandbox, so the alerts you discuss are real. At the end: the after-action report with the decisions, the ATLAS
technique of each attack (Lab 93's catalogue), the DORA classification and the reporting deadlines (Lab 95),
and a draft initial notification. Not legal advice.
"""
import argparse
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

import yaml

from compliance.dora_classify import classify, deadlines

ATLAS = Path("compliance/atlas/ATLAS-2026.11.yaml")
REPORT = Path("docs/compliance/tabletop-lab-97.md")


def ask(inject: dict, auto: bool) -> tuple[int, float]:
    print(f"\nT+{inject['at']:>2} min  [{inject['front']}]  {inject['what']}")
    print(f"  {inject['question']}")
    for n, option in enumerate(inject["options"], start=1):
        print(f"    {n}. {option}")
    start = time.monotonic()
    if auto:
        choice = inject["best"]
        print(f"  > {choice}")
    else:
        choice = 0
        while choice not in range(1, len(inject["options"]) + 1):
            answer = input("  Your decision (number): ").strip()
            choice = int(answer) if answer.isdigit() else 0
    return choice, time.monotonic() - start


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a tabletop exercise.")
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--live", action="store_true", help="fire the injects' recipes against your sandbox")
    parser.add_argument("--auto", action="store_true", help="answer with the recommended options (a demo)")
    args = parser.parse_args()
    scenario = yaml.safe_load(args.scenario.read_text(encoding="utf-8"))
    techniques = yaml.safe_load(ATLAS.read_text(encoding="utf-8"))["techniques"]
    began = datetime.now(UTC).replace(microsecond=0)
    print(f"Exercise: {scenario['name']}")
    for goal in scenario["objectives"]:
        print(f"  - {goal}")

    rows, right = [], 0
    for inject in scenario["injects"]:
        if args.live and inject.get("live"):
            print(f"  (live inject: {inject['live']})")
            subprocess.run(inject["live"], shell=True, capture_output=True)
        choice, seconds = ask(inject, args.auto)
        good = choice == inject["best"]
        right += good
        print(f"  {'Good call' if good else 'Discuss'}: {inject['why']}")
        atlas = inject.get("atlas")
        name = f"{atlas} {techniques[atlas]['name']}" if atlas else "-"
        rows.append(f"| T+{inject['at']} | {inject['front']} | {name} | {inject['options'][choice - 1]} | "
                    f"{'yes' if good else 'no: ' + inject['options'][inject['best'] - 1]} | {round(seconds)} s |")

    incident = scenario["incident"]
    result = classify(incident)
    due = deadlines(began, began) if result["major"] else {}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join([
        f"# After-action report: {scenario['name']} (Lab 97)", "",
        f"- Exercise start (UTC): {began.isoformat()}; mode: {'auto' if args.auto else 'played'}"
        f"{', live injects' if args.live else ''}",
        f"- Decisions matching the playbook: {right} of {len(scenario['injects'])}", "",
        "## Objectives", "", *[f"- {g}" for g in scenario["objectives"]], "",
        "## Decisions", "",
        "| Time | Front | ATLAS technique | Decision | Matches the playbook | Time to decide |",
        "|---|---|---|---|---|---|", *rows, "",
        "## DORA classification (RTS 2024/1772) and deadlines (RTS 2025/301)", "",
        f"- Major: **{'yes' if result['major'] else 'no'}**; criteria met: {', '.join(result['criteria_met']) or 'none'}; "
        f"malicious access: {result['malicious_access']}",
        *[f"- {report}: due by {when} (clock started at the exercise start)" for report, when in due.items()], "",
        "## Draft initial notification (fields to fill in for the supervisor)", "",
        f"- Incident: {incident['title']}",
        f"- Classified as major at: {began.isoformat()}",
        "- Services affected: staff assistant (library), treasury agent, customer risk model",
        "- Description so far: coordinated attacks on the library, the agent's tools and the risk model; contained "
        "with the kill switch (Lab 96), document quarantine and key revocation (Lab 84)",
        "- Member states affected: 1; clients affected: none known",
        "- Recovery: agent rebuilt from a clean image; library re-verified; model key rotated", "",
        "## Lessons to discuss", "",
        "- Where did the team hesitate (longest decision times above)? Is the playbook clear there?",
        "- Which inject would the team have missed without an automatic alert?", ""]), encoding="utf-8")
    print(f"\n{right} of {len(scenario['injects'])} decisions match the playbook.")
    print(f"DORA: {'MAJOR' if result['major'] else 'not major'}; initial notification due by "
          f"{due.get('initial notification', '-')}")
    print(f"After-action report: {REPORT}")


if __name__ == "__main__":
    main()
