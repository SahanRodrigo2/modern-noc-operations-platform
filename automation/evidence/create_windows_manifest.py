#!/usr/bin/env python3

import json
import sys
from pathlib import Path
from datetime import datetime, timezone

if len(sys.argv) != 6:
    sys.exit("Usage: create_windows_manifest.py ISSUE ALERT FINGERPRINT INSTANCE SERVICE")

issue, alert, fingerprint, instance, service = sys.argv[1:]

folder = Path("/opt/mnoc-jira/evidence") / issue

if not folder.is_dir():
    sys.exit(f"Evidence directory not found: {folder}")

files = [
    "windows_cpu_usage.json",
    "windows_memory_available.json",
    "windows_disk_free.json",
    "windows_disk_size.json",
    "windows_os_info.json",
    "windows_ad_dns_services.json",
    "windows_prometheus_alerts.json"
]

missing = [name for name in files if not (folder / name).is_file()]
if missing:
    sys.exit(f"Missing evidence files: {missing}")

manifest = {
    "issue_key": issue,
    "alert": {
        "alertname": alert,
        "fingerprint": fingerprint,
        "service": service,
        "device": instance
    },
    "evidence_sources": {
        "windows": files
    },
    "created_at": datetime.now(timezone.utc).isoformat()
}

output = folder / "incident_manifest.json"
output.write_text(json.dumps(manifest, indent=2) + "\n")

print(f"Windows incident manifest created: {output}")
