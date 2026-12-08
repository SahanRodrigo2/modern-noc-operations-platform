#!/usr/bin/env python3

import json
import sys
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path("/opt/mnoc-jira")
REPORT_ROOT = BASE_DIR / "investigation/reports"
EVIDENCE_ROOT = BASE_DIR / "evidence"
PROMPT_FILE = BASE_DIR / "ai-investigation/prompts/investigation_prompt.txt"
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

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "").strip()

    except urllib.error.URLError as e:
        print(f"Ollama connection failed: {e}")
        sys.exit(1)

    except Exception as e:
        print(f"Ollama inference failed: {e}")
        sys.exit(1)


def main():
    if len(sys.argv) != 2:
        print("Usage: ai_investigator.py <JIRA-KEY>")
        sys.exit(1)

    issue_key = sys.argv[1]

    investigation_file = (
        REPORT_ROOT / issue_key / "investigation_report.json"
    )

    evidence_dir = EVIDENCE_ROOT / issue_key

    evidence_summary_file = (
        BASE_DIR
        / "ai-investigation/evidence"
        / issue_key
        / "evidence_summary.json"
    )

    if not investigation_file.exists():
        print(f"Investigation report not found: {investigation_file}")
        sys.exit(1)

    if not evidence_dir.exists():
        print(f"Evidence directory not found: {evidence_dir}")
        sys.exit(1)

    if not PROMPT_FILE.exists():
        print(f"AI prompt not found: {PROMPT_FILE}")
        sys.exit(1)

    if not evidence_summary_file.exists():
        print(f"Evidence summary not found: {evidence_summary_file}")
        sys.exit(1)

    investigation = load_json(investigation_file)
    evidence_summary = load_json(evidence_summary_file)
    prompt = PROMPT_FILE.read_text()

    evidence_files = sorted(
        str(path.relative_to(evidence_dir))
        for path in evidence_dir.rglob("*")
        if path.is_file()
    )

    timeline_dir = BASE_DIR / "investigation/timeline" / issue_key

    timeline_files = []

    if timeline_dir.exists():
        timeline_files = sorted(
            str(path.relative_to(timeline_dir))
            for path in timeline_dir.rglob("*")
            if path.is_file()
        )

    analysis = investigation.get("analysis", {})
    historical_analysis = investigation.get("historical_analysis", {})
    traffic_analysis = investigation.get("traffic_analysis", {})

    # Explicit semantic interpretation for the small local AI model.
    # These values are derived directly from the deterministic evidence.
    state_interpretation = {
        "state_code_1": "UP",
        "state_code_2": "DOWN",
        "current_state": {
            "prometheus": (
                "UP"
                if analysis.get("prometheus_interface_state") == "1"
                else "DOWN"
                if analysis.get("prometheus_interface_state") == "2"
                else "UNKNOWN"
            ),
            "snmp": (
                "UP"
                if analysis.get("snmp_interface_state") == "1"
                else "DOWN"
                if analysis.get("snmp_interface_state") == "2"
                else "UNKNOWN"
            ),
            "alert_active": analysis.get("prometheus_alert_active")
        },
        "incident_start_state": {
            "prometheus": (
                "UP"
                if analysis.get("incident_start_prometheus_state") == "1"
                else "DOWN"
                if analysis.get("incident_start_prometheus_state") == "2"
                else "UNKNOWN"
            ),
            "snmp": (
                "UP"
                if analysis.get("incident_start_snmp_state") == "1"
                else "DOWN"
                if analysis.get("incident_start_snmp_state") == "2"
                else "UNKNOWN"
            )
        },
        "historical_timeline": {
            "failure_detected_at": historical_analysis.get(
                "failure_detected_at"
            ),
            "recovery_detected_at": historical_analysis.get(
                "recovery_detected_at"
            ),
            "observed_duration_minutes": historical_analysis.get(
                "observed_duration_minutes"
            ),
            "interpretation": (
                "Interface was observed DOWN at the failure timestamp "
                "and recovered to UP at the recovery timestamp."
            )
        },
        "traffic_interpretation": {
            "incoming_initial_counter": traffic_analysis.get(
                "incoming", {}
            ).get("initial_counter"),
            "incoming_final_counter": traffic_analysis.get(
                "incoming", {}
            ).get("final_counter"),
            "incoming_counter_delta": traffic_analysis.get(
                "incoming", {}
            ).get("counter_delta"),
            "outgoing_initial_counter": traffic_analysis.get(
                "outgoing", {}
            ).get("initial_counter"),
            "outgoing_final_counter": traffic_analysis.get(
                "outgoing", {}
            ).get("final_counter"),
            "outgoing_counter_delta": traffic_analysis.get(
                "outgoing", {}
            ).get("counter_delta"),
            "note": (
                "These are cumulative interface octet counters, "
                "not direct bandwidth measurements."
            )
        }
    }

    ai_input = {
        "system_prompt": prompt,
        "incident": investigation.get("incident", {}),
        "deterministic_analysis": analysis,
        "historical_analysis": investigation.get(
            "historical_analysis", {}
        ),
        "traffic_analysis": traffic_analysis,
        "state_interpretation": state_interpretation,
        "evidence_summary": evidence_summary,
        "evidence_files": evidence_files,
        "timeline_files": timeline_files,
        "human_validation_required": True,
        "generated_at": datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
    }

    output_dir = AI_REPORT_ROOT / issue_key
    output_dir.mkdir(parents=True, exist_ok=True)

    input_output = output_dir / "ai_investigation_input.json"

    with open(input_output, "w") as f:
        json.dump(ai_input, f, indent=2)
        f.write("\n")

    print(f"AI investigation input prepared: {input_output}")

    model_prompt = f"""
{prompt}

INCIDENT DATA:
{json.dumps(ai_input, indent=2)}

Analyze this incident using only the evidence provided above.

Return a structured NOC investigation report.
Clearly distinguish confirmed facts from possible causes.
Do not invent a root cause.
Do not perform remediation.
Human NOC engineer validation is required.
"""

    print(f"Sending investigation to local model: {OLLAMA_MODEL}")

    ai_response = call_ollama(model_prompt)

    report = {
        "issue_key": issue_key,
        "model": OLLAMA_MODEL,
        "provider": "local_ollama",
        "generated_at": datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "human_validation_required": True,
        "investigation": ai_response
    }

    report_output = output_dir / "ai_investigation_report.json"

    with open(report_output, "w") as f:
        json.dump(report, f, indent=2)
        f.write("\n")

    print(f"AI investigation report created: {report_output}")


if __name__ == "__main__":
    main()
