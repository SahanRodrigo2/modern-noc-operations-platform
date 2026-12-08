#!/usr/bin/env python3
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

BASE = Path("/opt/mnoc-jira")
ISSUE = sys.argv[1] if len(sys.argv) > 1 else ""

if not ISSUE:
    sys.exit("Usage: investigate_windows.py <JIRA-KEY>")

EVIDENCE = BASE / "evidence" / ISSUE
REPORT_DIR = BASE / "investigation" / "reports" / ISSUE
REPORT_DIR.mkdir(parents=True, exist_ok=True)

FILES = {
    "cpu": "windows_cpu_usage.json",
    "memory": "windows_memory_available.json",
    "disk_free": "windows_disk_free.json",
    "disk_size": "windows_disk_size.json",
    "os": "windows_os_info.json",
    "services": "windows_ad_dns_services.json",
    "alerts": "windows_prometheus_alerts.json",
}

def load_results(filename):
    path = EVIDENCE / filename
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text())
        if payload.get("status") != "success":
            return []
        return payload.get("data", {}).get("result", [])
    except (json.JSONDecodeError, OSError):
        return []

def first_value(filename):
    results = load_results(filename)
    if not results:
        return None
    value = results[0].get("value")
    try:
        return float(value[1])
    except (TypeError, ValueError, IndexError):
        return None

def bytes_to_gb(value):
    return round(value / (1024 ** 3), 2) if value is not None else None

manifest_path = EVIDENCE / "incident_manifest.json"
if not manifest_path.exists():
    sys.exit(f"Missing incident manifest: {manifest_path}")

manifest = json.loads(manifest_path.read_text())
alert = manifest.get("alert", {})
service_name = alert.get("service", "")

cpu = first_value(FILES["cpu"])
memory = first_value(FILES["memory"])
disk_free = first_value(FILES["disk_free"])
disk_size = first_value(FILES["disk_size"])

os_results = load_results(FILES["os"])
os_info = os_results[0].get("metric", {}) if os_results else {}

service_results = load_results(FILES["services"])
services = {}

for item in service_results:
    metric = item.get("metric", {})
    name = metric.get("service")
    state = metric.get("state")
    value = item.get("value", [None, None])

    if name and state:
        try:
            services.setdefault(name, {})[state] = float(value[1])
        except (TypeError, ValueError, IndexError):
            pass

service_assessments = {}
for name, states in services.items():
    running_value = states.get("running")
    if running_value is None:
        status = "unknown"
    elif running_value == 1:
        status = "running"
    else:
        status = "not_running"

    service_assessments[name] = {
        "status": status,
        "running_metric": running_value,
        "observed_states": states,
    }

alerts = load_results(FILES["alerts"])
active_alerts = [
    item.get("metric", {})
    for item in alerts
    if str(item.get("value", [None, "0"])[1]) == "1"
]

target_service = service_assessments.get(
    service_name, {"status": "unknown", "running_metric": None}
)

findings = []
if target_service["status"] == "running":
    findings.append(f"{service_name} was running in the captured evidence.")
elif target_service["status"] == "not_running":
    findings.append(f"{service_name} was not running in the captured evidence.")
else:
    findings.append(f"Could not verify the state of {service_name}.")

if active_alerts:
    findings.append(f"{len(active_alerts)} active Windows alert metric(s) were present.")
else:
    findings.append("No active Windows alert metrics were present in the captured query.")

disk_used_percent = None
if disk_free is not None and disk_size:
    disk_used_percent = round((disk_size - disk_free) / disk_size * 100, 2)

report = {
    "issue_key": ISSUE,
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "investigation_type": "windows",
    "incident": {
        "alertname": alert.get("alertname"),
        "fingerprint": alert.get("fingerprint"),
        "device": alert.get("device"),
        "service": service_name,
    },
    "operating_system": {
        "product": os_info.get("product"),
        "version": os_info.get("version"),
        "build_number": os_info.get("build_number"),
        "installation_type": os_info.get("installation_type"),
    },
    "resource_state": {
        "cpu_usage_percent": round(cpu, 2) if cpu is not None else None,
        "memory_available_gb": bytes_to_gb(memory),
        "disk": {
            "volume": "C:",
            "free_gb": bytes_to_gb(disk_free),
            "total_gb": bytes_to_gb(disk_size),
            "used_percent": disk_used_percent,
        },
    },
    "service_analysis": service_assessments,
    "incident_service_assessment": target_service,
    "active_windows_alerts": active_alerts,
    "confirmed_findings": findings,
    "verification_actions": [
        f"Verify the {service_name} service state on the Windows server.",
        "Check DNS and Active Directory functionality.",
        "Review CPU, memory and disk utilization.",
        "Confirm recovery before resolving the incident.",
    ],
    "human_validation_required": True,
}

output = REPORT_DIR / "windows_investigation_report.json"
output.write_text(json.dumps(report, indent=2))
print(f"Windows investigation completed: {output}")
print(json.dumps({
    "service": service_name,
    "service_status": target_service["status"],
    "cpu_usage_percent": report["resource_state"]["cpu_usage_percent"],
    "memory_available_gb": report["resource_state"]["memory_available_gb"],
    "disk_free_gb": report["resource_state"]["disk"]["free_gb"],
    "human_validation_required": True,
}, indent=2))
