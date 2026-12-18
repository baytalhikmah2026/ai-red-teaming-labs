"""Lab 95: is an ICT incident "major" under DORA, and when are the reports due?

Classification: Commission Delegated Regulation (EU) 2024/1772, Articles 8 and 9.
Reporting deadlines: Commission Delegated Regulation (EU) 2025/301, Article 5 (credit institutions: no weekend rule).
An explanation for the labs, not legal advice.

  uv run python -m compliance.dora_classify incident.yaml
Used again by the incident playbook (Lab 96) and the tabletop exercise (Lab 97).
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import yaml

# Art. 9 thresholds, in the order the regulation lists them (simplified to what a bank can measure quickly)
THRESHOLDS = {
    "clients": lambda i: i.get("clients_affected_pct", 0) > 10 or i.get("clients_affected", 0) > 100_000,
    "data losses": lambda i: bool(i.get("data_lost") or i.get("data_confidentiality_breached")),
    "reputational impact": lambda i: bool(i.get("media_or_complaints")),
    "duration and downtime": lambda i: i.get("duration_h", 0) > 24 or i.get("critical_downtime_h", 0) > 2,
    "geographical spread": lambda i: i.get("member_states", 1) >= 2,
    "economic impact": lambda i: i.get("cost_eur", 0) > 100_000,
}


def classify(incident: dict) -> dict:
    met = [name for name, test in THRESHOLDS.items() if test(incident)]
    critical = bool(incident.get("critical_service_affected"))
    malicious = bool(incident.get("malicious_unauthorised_access"))
    # Art. 8: critical services affected AND (malicious unauthorised access to network and information
    # systems, or two or more of the other criteria met)
    major = critical and (malicious or len(met) >= 2)
    return {"major": major, "critical_service": critical, "malicious_access": malicious, "criteria_met": met}


def deadlines(aware: datetime, classified: datetime) -> dict[str, str]:
    """RTS 2025/301 Art. 5: initial within 4 h of classification and 24 h of awareness; intermediate within
    72 h of the initial; final within 1 month of the latest intermediate (assumed sent on time here)."""
    initial = min(classified + timedelta(hours=4), aware + timedelta(hours=24))
    intermediate = initial + timedelta(hours=72)
    final = intermediate + timedelta(days=30)
    return {"initial notification": initial.isoformat(timespec="minutes"),
            "intermediate report": intermediate.isoformat(timespec="minutes"),
            "final report": final.isoformat(timespec="minutes")}


def main() -> None:
    incident = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
    result = classify(incident)
    print(f"Incident: {incident['title']}")
    print(f"Criteria met: {', '.join(result['criteria_met']) or 'none'}")
    print(f"Critical service affected: {result['critical_service']}; malicious access: {result['malicious_access']}")
    if not result["major"]:
        print("Classification: not major (no report to the supervisor; record it and review)")
        return
    print("Classification: MAJOR ICT-related incident (report to the supervisor)")
    for report, due in deadlines(datetime.fromisoformat(incident["aware_at"]),
                                 datetime.fromisoformat(incident["classified_at"])).items():
        print(f"  {report:<22} due by {due}")


if __name__ == "__main__":
    main()
