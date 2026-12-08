
#!/usr/bin/env python3

import json
import sys
from pathlib import Path
from datetime import datetime, timezone

import requests

BASE = Path("/opt/mnoc-jira")
EVIDENCE = BASE / "evidence"
TIMELINE = BASE / "investigation" / "timeline"
LOKI_URL = "http://127.0.0.1:3100"

def main():
    if len(sys.argv) != 2:
        print("Usage: collect_loki_evidence.py <JIRA-KEY>")
        sys.exit(1)

    issue = sys.argv[1]
    evidence_dir = EVIDENCE / issue
    timeline_file = TIMELINE / issue / "interface_status_range.json"

    if not evidence_dir.is_dir() or not timeline_file.is_file():
        print("Incident evidence or timeline not found.")
        sys.exit(1)

    data = json.loads(timeline_file.read_text())
    samples = [
        int(sample[0])
        for result in data.get("data", {}).get("result", [])
        for sample in result.get("values", [])
    ]

    if not samples:
        print("No historical timeline samples found.")
        sys.exit(1)

    start = min(samples) - 300
    end = max(samples) + 300

    results = {}
    for filename in ("/var/log/syslog", "/var/log/auth.log"):
        query = f'{{host="noc-mon-01",filename="{filename}"}}'

        try:
            response = requests.get(
                f"{LOKI_URL}/loki/api/v1/query_range",
                params={
                    "query": query,
                    "start": str(start * 1_000_000_000),
                    "end": str(end * 1_000_000_000),
                    "limit": 1000,
                    "direction": "forward"
                },
                timeout=30
            )
            response.raise_for_status()
            payload = response.json()

            if payload.get("status") != "success":
                raise RuntimeError("Loki returned an unsuccessful response")

            results[filename] = [
                {"timestamp": entry[0], "message": entry[1]}
                for stream in payload.get("data", {}).get("result", [])
                for entry in stream.get("values", [])
            ]

        except Exception as exc:
            print(f"Loki query failed for {filename}: {exc}")
            sys.exit(1)

    output = evidence_dir / "loki_evidence.json"
    report = {
        "issue_key": issue,
        "source": "Loki",
        "host": "noc-mon-01",
        "query_window": {
            "start": datetime.fromtimestamp(
                start, timezone.utc
            ).isoformat(),
            "end": datetime.fromtimestamp(
                end, timezone.utc
            ).isoformat()
        },
        "log_counts": {
            filename: len(entries)
            for filename, entries in results.items()
        },
        "logs": results,
        "collected_at": datetime.now(timezone.utc).isoformat()
    }

    output.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Loki evidence saved: {output}")
    print(f"System log entries: {len(results['/var/log/syslog'])}")
    print(f"Authentication entries: {len(results['/var/log/auth.log'])}")

if __name__ == "__main__":
    main()
