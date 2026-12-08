#!/usr/bin/env python3

import json
import sys
from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path("/opt/mnoc-jira")
INVESTIGATION_ROOT = BASE_DIR / "investigation/reports"
AI_ROOT = BASE_DIR / "ai-investigation"
OUTPUT_ROOT = AI_ROOT / "evidence"


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def main():
    if len(sys.argv) != 2:
        print("Usage: build_evidence_summary.py <JIRA-KEY>")
        sys.exit(1)

    issue_key = sys.argv[1]

    investigation_file = (
        INVESTIGATION_ROOT
        / issue_key
        / "investigation_report.json"
    )

    if not investigation_file.exists():
        print(f"Investigation report not found: {investigation_file}")
        sys.exit(1)

    report = load_json(investigation_file)

    incident = report.get("incident", {})
    analysis = report.get("analysis", {})
    historical = report.get("historical_analysis", {})
    traffic = report.get("traffic_analysis", {})

    summary = {
        "issue_key": issue_key,
        "generated_at": datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ"),

        "incident": {
            "alertname": incident.get("alertname"),
            "fingerprint": incident.get("fingerprint"),
            "device": incident.get("device"),
            "interface": incident.get("interface")
        },

        "current_state": {
            "prometheus_interface_state":
                analysis.get("prometheus_interface_state"),
            "snmp_interface_state":
                analysis.get("snmp_interface_state"),
            "prometheus_alert_active":
                analysis.get("prometheus_alert_active")
        },

        "historical_state": {
            "timeline_available":
                historical.get("timeline_available"),
            "observed_initial_state":
                historical.get("observed_initial_state"),
            "observed_failure_state":
                historical.get("observed_failure_state"),
            "observed_recovery_state":
                historical.get("observed_recovery_state"),
            "failure_detected_at":
                historical.get("failure_detected_at"),
            "recovery_detected_at":
                historical.get("recovery_detected_at"),
            "observed_duration_seconds":
                historical.get("observed_duration_seconds"),
            "observed_duration_minutes":
                historical.get("observed_duration_minutes"),
            "down_samples":
                historical.get("down_samples"),
            "sampling_interval_seconds":
                historical.get("sampling_interval_seconds")
        },

        "traffic": traffic,

        "confirmed_findings": analysis.get(
            "findings", []
        ),

        "verification_actions": analysis.get(
            "verification", []
        ),

        "investigation_limitations": [
            "Monitoring evidence establishes observed interface state "
            "and recovery but does not by itself establish the physical "
            "or configuration root cause.",
            "Traffic counters are cumulative interface counters and "
            "should not be interpreted as direct bandwidth measurements "
            "without calculating counter rates.",
            "Human NOC validation is required before accepting a root "
            "cause or performing remediation."
        ]
    }

    output_dir = OUTPUT_ROOT / issue_key
    output_dir.mkdir(parents=True, exist_ok=True)

    output = output_dir / "evidence_summary.json"

    with open(output, "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")

    print(f"Evidence summary created: {output}")


if __name__ == "__main__":
    main()
