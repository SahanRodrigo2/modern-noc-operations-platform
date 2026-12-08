#!/usr/bin/env python3

import json
import sys
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path("/opt/mnoc-jira")
REPORT_ROOT = BASE_DIR / "investigation/reports"
SUMMARY_ROOT = BASE_DIR / "ai-investigation/evidence"
AI_REPORT_ROOT = BASE_DIR / "ai-investigation/reports"

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:1.5b-instruct"


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def call_ollama(prompt):
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "").strip()

    except urllib.error.URLError as e:
        sys.exit(f"Ollama connection failed: {e}")

    except Exception as e:
        sys.exit(f"Ollama inference failed: {e}")


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: windows_ai_investigator.py <JIRA-KEY>")

    issue_key = sys.argv[1]

    investigation_file = (
        REPORT_ROOT / issue_key / "windows_investigation_report.json"
    )

    summary_file = (
        SUMMARY_ROOT / issue_key / "windows_evidence_summary.json"
    )

    if not investigation_file.exists():
        sys.exit(f"Windows investigation report not found: {investigation_file}")

    if not summary_file.exists():
        sys.exit(f"Windows evidence summary not found: {summary_file}")

    investigation = load_json(investigation_file)
    evidence_summary = load_json(summary_file)

    ai_input = {
        "incident": investigation.get("incident", {}),
        "operating_system": investigation.get("operating_system", {}),
        "resource_state": investigation.get("resource_state", {}),
        "service_analysis": investigation.get("service_analysis", {}),
        "incident_service_assessment": investigation.get(
            "incident_service_assessment", {}
        ),
        "active_windows_alerts": investigation.get(
            "active_windows_alerts", []
        ),
        "confirmed_findings": investigation.get(
            "confirmed_findings", []
        ),
        "verification_actions": investigation.get(
            "verification_actions", []
        ),
        "evidence_summary": evidence_summary,
        "human_validation_required": True,
        "generated_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
    }

    prompt = f"""
You are an AI-assisted Windows infrastructure investigation analyst
working within a 24/7 Network Operations Centre (NOC).

Analyze the supplied Windows Server incident evidence.

INVESTIGATION REQUIREMENTS:

1. Summarize the incident and affected Windows service.
2. Explain the observed service state using the supplied metrics.
3. Assess CPU, available memory and disk utilization.
4. Identify confirmed findings separately from possible explanations.
5. Identify evidence gaps and additional checks required.
6. Recommend safe investigation and verification steps.

IMPORTANT CONSTRAINTS:

- Use only the supplied evidence.
- Do not invent historical service states or recovery events.
- A current running service does not prove that no earlier outage occurred.
- Do not claim a root cause unless the evidence establishes it.
- Do not interpret a missing metric as proof of a failure.
- NTDS refers to Active Directory Domain Services, not Network Time DNS.
- Do not claim that an incident is resolved based only on a current running service.
- Do not recommend closing an incident without verified recovery evidence.
- Do not describe a point-in-time snapshot as proof that there was no recent issue.
- Distinguish current health from historical incident recovery.
- Do not perform remediation or make configuration changes.
- Clearly identify assumptions and limitations.
- Human NOC engineer validation is mandatory.

Return a professional, structured NOC investigation report with these
sections:

Incident Overview
Current System State
Service Health Assessment
Resource Utilization
Confirmed Findings
Possible Causes (clearly marked as unconfirmed)
Recommended Verification Steps
Investigation Limitations
NOC Engineer Validation

INCIDENT EVIDENCE:

{json.dumps(ai_input, indent=2)}

Analyze this incident using only the evidence above.
"""

    output_dir = AI_REPORT_ROOT / issue_key
    output_dir.mkdir(parents=True, exist_ok=True)

    input_output = output_dir / "windows_ai_investigation_input.json"

    with open(input_output, "w") as f:
        json.dump(ai_input, f, indent=2)
        f.write("\n")

    print(f"Windows AI input prepared: {input_output}")
    print(f"Sending investigation to local model: {OLLAMA_MODEL}")

    ai_response = call_ollama(prompt)

    if not ai_response:
        sys.exit("Ollama returned an empty investigation report.")

    report = {
        "issue_key": issue_key,
        "investigation_type": "windows",
        "model": OLLAMA_MODEL,
        "provider": "local_ollama",
        "generated_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "human_validation_required": True,
        "investigation": ai_response
    }

    report_output = output_dir / "windows_ai_investigation_report.json"

    with open(report_output, "w") as f:
        json.dump(report, f, indent=2)
        f.write("\n")

    print(f"Windows AI investigation report created: {report_output}")


if __name__ == "__main__":
    main()
