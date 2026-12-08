#!/usr/bin/env python3

import json
import sys
from pathlib import Path
from datetime import datetime, timezone


EVIDENCE_ROOT = Path("/opt/mnoc-jira/evidence")
TIMELINE_ROOT = Path("/opt/mnoc-jira/investigation/timeline")
REPORT_ROOT = Path("/opt/mnoc-jira/investigation/reports")


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def format_timestamp(timestamp):
    return datetime.fromtimestamp(
        timestamp,
        timezone.utc
    ).strftime("%Y-%m-%dT%H:%M:%SZ")


def analyze_historical_timeline(issue_key):
    timeline_file = (
        TIMELINE_ROOT
        / issue_key
        / "interface_status_range.json"
    )

    if not timeline_file.exists():
        return {
            "timeline_available": False,
            "reason": "Historical interface timeline evidence not found."
        }

    data = load_json(timeline_file)

    results = data.get("data", {}).get("result", [])

    if not results:
        return {
            "timeline_available": False,
            "reason": "Historical interface timeline contains no time series."
        }

    values = results[0].get("values", [])

    if not values:
        return {
            "timeline_available": False,
            "reason": "Historical interface timeline contains no samples."
        }

    states = []

    for sample in values:
        if len(sample) < 2:
            continue

        timestamp = float(sample[0])
        state = str(sample[1])

        states.append({
            "timestamp": timestamp,
            "state": state
        })

    if not states:
        return {
            "timeline_available": False,
            "reason": "No valid historical interface samples found."
        }

    initial_state = states[0]["state"]
    final_state = states[-1]["state"]

    down_samples = [
        sample
        for sample in states
        if sample["state"] == "2"
    ]

    sampling_interval = None

    if len(states) >= 2:
        sampling_interval = (
            states[1]["timestamp"]
            - states[0]["timestamp"]
        )

    failure_timestamp = None
    recovery_timestamp = None

    for index, sample in enumerate(states):
        if sample["state"] == "2":
            failure_timestamp = sample["timestamp"]
            break

    if failure_timestamp is not None:
        for sample in states:
            if (
                sample["timestamp"] > failure_timestamp
                and sample["state"] == "1"
            ):
                recovery_timestamp = sample["timestamp"]
                break

    historical_analysis = {
        "timeline_available": True,
        "observed_initial_state": initial_state,
        "observed_failure_state": "2" if down_samples else None,
        "observed_recovery_state": final_state,
        "failure_detected_at": (
            format_timestamp(failure_timestamp)
            if failure_timestamp is not None
            else None
        ),
        "recovery_detected_at": (
            format_timestamp(recovery_timestamp)
            if recovery_timestamp is not None
            else None
        ),
        "observed_duration_seconds": (
            int(recovery_timestamp - failure_timestamp)
            if failure_timestamp is not None
            and recovery_timestamp is not None
            else None
        ),
        "observed_duration_minutes": (
            round(
                (recovery_timestamp - failure_timestamp) / 60,
                1
            )
            if failure_timestamp is not None
            and recovery_timestamp is not None
            else None
        ),
        "down_samples": len(down_samples),
        "sampling_interval_seconds": (
            int(sampling_interval)
            if sampling_interval is not None
            else None
        )
    }

    return historical_analysis


def analyze_traffic_timeline(issue_key):
    timeline_dir = TIMELINE_ROOT / issue_key

    in_file = timeline_dir / "in_octets_range.json"
    out_file = timeline_dir / "out_octets_range.json"

    if not in_file.exists() or not out_file.exists():
        return {
            "traffic_timeline_available": False,
            "reason": "Historical traffic timeline evidence not found."
        }

    incoming = load_json(in_file)
    outgoing = load_json(out_file)

    in_results = incoming.get("data", {}).get("result", [])
    out_results = outgoing.get("data", {}).get("result", [])

    if not in_results or not out_results:
        return {
            "traffic_timeline_available": False,
            "reason": "Historical traffic timeline contains no usable series."
        }

    in_values = in_results[0].get("values", [])
    out_values = out_results[0].get("values", [])

    if not in_values or not out_values:
        return {
            "traffic_timeline_available": False,
            "reason": "Historical traffic timeline contains no samples."
        }

    incoming_values = [
        (float(sample[0]), float(sample[1]))
        for sample in in_values
        if len(sample) >= 2
    ]

    outgoing_values = [
        (float(sample[0]), float(sample[1]))
        for sample in out_values
        if len(sample) >= 2
    ]

    if not incoming_values or not outgoing_values:
        return {
            "traffic_timeline_available": False,
            "reason": "Historical traffic timeline contains invalid samples."
        }

    in_initial = incoming_values[0][1]
    in_final = incoming_values[-1][1]

    out_initial = outgoing_values[0][1]
    out_final = outgoing_values[-1][1]

    out_delta = out_final - out_initial

    duration_seconds = (
        outgoing_values[-1][0] - outgoing_values[0][0]
    )

    average_outgoing_counter_rate = None

    if duration_seconds > 0:
        average_outgoing_counter_rate = round(
            out_delta / duration_seconds,
            4
        )

    incoming_all_zero = all(
        value == 0
        for _, value in incoming_values
    )

    return {
        "traffic_timeline_available": True,
        "incoming": {
            "samples": len(incoming_values),
            "initial_counter": in_initial,
            "final_counter": in_final,
            "counter_delta": in_final - in_initial,
            "all_samples_zero": incoming_all_zero
        },
        "outgoing": {
            "samples": len(outgoing_values),
            "initial_counter": out_initial,
            "final_counter": out_final,
            "counter_delta": out_delta,
            "average_counter_increase_per_second":
                average_outgoing_counter_rate
        },
        "interpretation": (
            "Incoming traffic counter remained at zero throughout "
            "the collected window."
            if incoming_all_zero
            else
            "Incoming traffic counter changed during the collected window."
        ),
        "note": (
            "Interface octet counters are cumulative counters. "
            "Counter changes indicate observed counter activity but "
            "do not by themselves establish the incident root cause."
        )
    }



def collect_live_state(interface):
    """
    Query current Prometheus state for the monitored interface.
    This is separate from incident-start evidence.
    """
    import subprocess

    result = subprocess.run(
        [
            "curl",
            "-sG",
            "http://localhost:9090/api/v1/query",
            "--data-urlencode",
            f'query=ifOperStatus{{job="snmp_vyos",ifName="{interface}"}}'
        ],
        capture_output=True,
        text=True,
        timeout=15
    )

    if result.returncode != 0:
        return {
            "prometheus_interface_state": "unknown",
            "prometheus_alert_active": False,
            "live_state_available": False,
            "error": result.stderr.strip()
        }

    try:
        data = json.loads(result.stdout)

        results = data.get("data", {}).get("result", [])

        interface_state = "unknown"

        if results:
            value = results[0].get("value", [])
            if len(value) >= 2:
                interface_state = value[1]

        alert_query = subprocess.run(
            [
                "curl",
                "-sG",
                "http://localhost:9090/api/v1/query",
                "--data-urlencode",
                f'query=ALERTS{{alertname="InterfaceDown",job="snmp_vyos",ifName="{interface}",alertstate="firing"}}'
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        alert_data = json.loads(alert_query.stdout)

        alert_active = (
            len(
                alert_data.get("data", {}).get("result", [])
            ) > 0
        )

        return {
            "prometheus_interface_state": interface_state,
            "prometheus_alert_active": alert_active,
            "live_state_available": True
        }

    except Exception as e:
        return {
            "prometheus_interface_state": "unknown",
            "prometheus_alert_active": False,
            "live_state_available": False,
            "error": str(e)
        }



def collect_live_snmp_state(interface):
    """
    Query current SNMP interface state through SNMP Exporter.
    Incident-start SNMP evidence remains preserved separately.
    """
    import subprocess

    result = subprocess.run(
        [
            "curl",
            "-s",
            "http://localhost:9116/snmp"
            "?target=192.168.211.137"
            "&module=if_mib"
            "&auth=noc_v2"
        ],
        capture_output=True,
        text=True,
        timeout=15
    )

    if result.returncode != 0:
        return {
            "snmp_interface_state": "unknown",
            "live_snmp_available": False,
            "error": result.stderr.strip()
        }

    for line in result.stdout.splitlines():
        if (
            line.startswith("ifOperStatus")
            and f'ifName="{interface}"' in line
        ):
            parts = line.split()

            if len(parts) >= 2:
                return {
                    "snmp_interface_state": parts[-1],
                    "live_snmp_available": True
                }

    return {
        "snmp_interface_state": "unknown",
        "live_snmp_available": False
    }


def main():
    if len(sys.argv) != 2:
        print("Usage: investigate_incident.py <JIRA-KEY>")
        sys.exit(1)

    issue_key = sys.argv[1]

    evidence_dir = EVIDENCE_ROOT / issue_key
    report_dir = REPORT_ROOT / issue_key

    if not evidence_dir.exists():
        print(f"Evidence directory not found: {evidence_dir}")
        sys.exit(1)

    required_files = [
        "incident_manifest.json",
        "prometheus_interface_status.json",
        "prometheus_alert.json",
        "snmp_interface_evidence.txt"
    ]

    for filename in required_files:
        if not (evidence_dir / filename).exists():
            print(f"Required evidence missing: {filename}")
            sys.exit(1)

    report_dir.mkdir(parents=True, exist_ok=True)

    manifest = load_json(
        evidence_dir / "incident_manifest.json"
    )

    prometheus_status = load_json(
        evidence_dir / "prometheus_interface_status.json"
    )

    prometheus_alert = load_json(
        evidence_dir / "prometheus_alert.json"
    )

    snmp_lines = (
        evidence_dir / "snmp_interface_evidence.txt"
    ).read_text().splitlines()

    alert = manifest.get("alert", {})

    interface = alert.get("interface", "unknown")
    device = alert.get("device", "unknown")
    alertname = alert.get("alertname", "unknown")
    fingerprint = alert.get("fingerprint", "")

    # Incident-start evidence is preserved separately.
    # Current state is obtained from live Prometheus.
    live_state = collect_live_state(interface)

    prometheus_interface_state = live_state.get(
        "prometheus_interface_state",
        "unknown"
    )

    prometheus_alert_active = live_state.get(
        "prometheus_alert_active",
        False
    )

    incident_start_prometheus_state = "unknown"

    results = prometheus_status.get("data", {}).get("result", [])

    if results:
        value = results[0].get("value", [])

        if len(value) >= 2:
            incident_start_prometheus_state = value[1]

    # Incident-start SNMP evidence is preserved separately.
    # Current SNMP state is obtained live through SNMP Exporter.
    live_snmp_state = collect_live_snmp_state(interface)

    snmp_interface_state = live_snmp_state.get(
        "snmp_interface_state",
        "unknown"
    )

    incident_start_snmp_state = "unknown"

    for line in snmp_lines:
        if line.startswith("ifOperStatus"):
            parts = line.split()

            if len(parts) >= 2:
                incident_start_snmp_state = parts[-1]

    findings = []
    verification = []

    if prometheus_interface_state == "1":
        findings.append(
            "Prometheus currently reports the monitored interface as UP."
        )
    elif prometheus_interface_state == "2":
        findings.append(
            "Prometheus currently reports the monitored interface as DOWN."
        )
    else:
        findings.append(
            "Prometheus interface state could not be determined."
        )

    if snmp_interface_state == "1":
        findings.append(
            "SNMP currently reports the monitored interface as UP."
        )
    elif snmp_interface_state == "2":
        findings.append(
            "SNMP currently reports the monitored interface as DOWN."
        )
    else:
        findings.append(
            "SNMP interface state could not be determined."
        )

    if not prometheus_alert_active:
        findings.append(
            "No currently active matching Prometheus alert was found "
            "in the collected evidence."
        )
    else:
        findings.append(
            "A matching Prometheus alert is present in the collected evidence."
        )

    if (
        prometheus_interface_state == "1"
        and snmp_interface_state == "1"
        and not prometheus_alert_active
    ):
        findings.append(
            "Prometheus and SNMP evidence are consistent with "
            "current interface recovery."
        )

        verification.extend([
            "Continue monitoring the interface for recurrence.",
            "Review traffic counters and related service symptoms "
            "if the incident recurs."
        ])
    else:
        verification.append(
            "Perform additional NOC verification before considering "
            "the incident fully recovered."
        )

    historical_analysis = analyze_historical_timeline(issue_key)
    traffic_analysis = analyze_traffic_timeline(issue_key)

    if historical_analysis.get("timeline_available"):
        if (
            historical_analysis.get("observed_failure_state") == "2"
            and historical_analysis.get("observed_recovery_state") == "1"
        ):
            findings.append(
                "Historical Prometheus evidence shows the interface "
                "transitioned from UP to DOWN and later recovered to UP."
            )

            duration = historical_analysis.get(
                "observed_duration_minutes"
            )

            if duration is not None:
                findings.append(
                    f"The observed DOWN interval lasted approximately "
                    f"{duration} minutes."
                )
        else:
            findings.append(
                "Historical Prometheus evidence was available, but a "
                "complete DOWN-to-UP recovery sequence was not observed."
            )
    else:
        findings.append(
            "Historical interface timeline evidence was not available "
            "for this investigation."
        )

    report = {
        "issue_key": issue_key,
        "incident": {
            "alertname": alertname,
            "fingerprint": fingerprint,
            "device": device,
            "interface": interface
        },
        "analysis": {
            "prometheus_interface_state": prometheus_interface_state,
            "snmp_interface_state": snmp_interface_state,
            "prometheus_alert_active": prometheus_alert_active,
            "incident_start_prometheus_state": incident_start_prometheus_state,
            "incident_start_snmp_state": incident_start_snmp_state,
            "live_state_available": live_state.get(
                "live_state_available",
                False
            ),
            "live_snmp_available": live_snmp_state.get(
                "live_snmp_available",
                False
            ),
            "findings": findings,
            "verification": verification
        },
        "historical_analysis": historical_analysis,
        "traffic_analysis": traffic_analysis,
        "generated_at": datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
    }

        # Optional Loki evidence integration
    loki_file = evidence_dir / "loki_evidence.json"

    if loki_file.exists():
        try:
            loki_data = load_json(loki_file)
            log_counts = loki_data.get("log_counts", {})

            report["loki_analysis"] = {
                "available": True,
                "query_window": loki_data.get("query_window", {}),
                "log_counts": log_counts,
                "total_entries": sum(log_counts.values()),
                "sources": list(log_counts.keys())
            }

        except Exception as exc:
            report["loki_analysis"] = {
                "available": False,
                "error": str(exc)
            }
    else:
        report["loki_analysis"] = {
            "available": False,
            "reason": "Loki evidence not collected"
        }

    output = report_dir / "investigation_report.json"

    with open(output, "w") as f:
        json.dump(report, f, indent=2)
        f.write("\n")

    print(f"Investigation completed: {output}")


if __name__ == "__main__":
    main()
