#!/usr/bin/env python3

import json
import sys
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path("/opt/mnoc-jira")
INVESTIGATION_ROOT = BASE_DIR / "investigation/reports"
OUTPUT_ROOT = BASE_DIR / "ai-investigation/evidence"


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: build_windows_summary.py <JIRA-KEY>")

    issue_key = sys.argv[1]

    report_file = (
        INVESTIGATION_ROOT
        / issue_key
        / "windows_investigation_report.json"
    )

    if not report_file.exists():
        sys.exit(f"Windows investigation report not found: {report_file}")

    with open(report_file) as f:
        report = json.load(f)

    summary = {
        "issue_key": issue_key,
        "generated_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "investigation_type": "windows",

        "incident": report.get("incident", {}),

        "operating_system": report.get("operating_system", {}),

        "current_resource_state": report.get(
            "resource_state", {}
        ),

        "service_analysis": report.get(
            "service_analysis", {}
        ),

        "incident_service_assessment": report.get(
            "incident_service_assessment", {}
        ),

        "active_windows_alerts": report.get(
            "active_windows_alerts", []
        ),

        "confirmed_findings": report.get(
            "confirmed_findings", []
        ),

        "verification_actions": report.get(
            "verification_actions", []
        ),

        "investigation_limitations": [
            "The collected metrics represent a point-in-time snapshot.",
            "Current service status does not establish the original root cause.",
            "Resource metrics alone do not establish the cause of a service failure.",
            "Historical service-state evidence is not included in this snapshot.",
            "Human NOC validation is required before accepting a root cause "
            "or performing remediation."
        ],

        "human_validation_required": True
    }

    output_dir = OUTPUT_ROOT / issue_key
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "windows_evidence_summary.json"

    with open(output_file, "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")

    print(f"Windows evidence summary created: {output_file}")


if __name__ == "__main__":
    main()
