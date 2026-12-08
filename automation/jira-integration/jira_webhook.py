#!/usr/bin/env python3

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import urllib.request
import urllib.error
import base64
import tempfile
import subprocess
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

JIRA_URL = os.getenv("JIRA_URL")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")

SERVICE_DESK_ID = "1"
REQUEST_TYPE_ID = "8"

HOST = "127.0.0.1"
PORT = 8080

STATE_FILE = "/opt/mnoc-jira/incidents.json"


def load_state():
    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    directory = os.path.dirname(STATE_FILE)

    fd, temp_path = tempfile.mkstemp(
        dir=directory,
        prefix="incidents-",
        suffix=".tmp"
    )

    try:
        with os.fdopen(fd, "w") as f:
            json.dump(state, f, indent=2)
            f.write("\n")

        os.replace(temp_path, STATE_FILE)

    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def jira_request(method, endpoint, payload=None):
    credentials = f"{JIRA_EMAIL}:{JIRA_API_TOKEN}".encode("utf-8")
    auth = base64.b64encode(credentials).decode("ascii")

    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        f"{JIRA_URL}{endpoint}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Basic {auth}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(request, timeout=15) as response:
        response_body = response.read().decode("utf-8")

        if response_body:
            return json.loads(response_body)

        return {}


def create_jira_ticket(alert):
    labels = alert.get("labels", {})
    annotations = alert.get("annotations", {})

    alert_name = labels.get("alertname", "UnknownAlert")
    instance = labels.get("instance", "unknown")
    severity = labels.get("severity", "unknown")
    category = labels.get("category", "unknown")
    fingerprint = alert.get("fingerprint", "")

    is_windows = category.lower() == "windows" or bool(labels.get("service"))

    if is_windows:
        component = labels.get("service", "unknown")
        component_label = "Service"
        summary = f"[{severity.upper()}] {alert_name}: {component} on {instance}"
    else:
        component = labels.get("ifName", "unknown")
        component_label = "Interface"
        summary = f"[{severity.upper()}] {alert_name}: {component} on {instance}"

    description = (
        f"NOC automated incident detected.\n\n"
        f"Alert: {alert_name}\n"
        f"Category: {category}\n"
        f"Severity: {severity}\n"
        f"Device: {instance}\n"
        f"{component_label}: {component}\n\n"
        f"Summary: {annotations.get('summary', '')}\n"
        f"Description: {annotations.get('description', '')}\n\n"
        f"Source: Prometheus / Alertmanager\n"
        f"Fingerprint: {fingerprint}\n"
    )

    payload = {
        "serviceDeskId": SERVICE_DESK_ID,
        "requestTypeId": REQUEST_TYPE_ID,
        "requestFieldValues": {
            "summary": summary,
            "description": description
        }
    }

    try:
        result = jira_request(
            "POST",
            "/rest/servicedeskapi/request",
            payload
        )

        issue_key = result.get("issueKey")
        issue_id = result.get("issueId")

        print("=== Jira Ticket Created ===")
        print(f"Issue Key: {issue_key}")
        print(f"Issue ID: {issue_id}")
        print(f"Fingerprint: {fingerprint}")

        return issue_key

    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        print(f"Jira API error: HTTP {e.code}")
        print(error_body)

    except Exception as e:
        print(f"Jira connection error: {e}")

    return None

def add_jira_comment(issue_key, comment):
    payload = {
        "body": comment,
        "public": False
    }

    try:
        jira_request(
            "POST",
            f"/rest/servicedeskapi/request/{issue_key}/comment",
            payload
        )

        print(f"Jira comment added to {issue_key}")
        return True

    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        print(f"Jira comment error: HTTP {e.code}")
        print(error_body)

    except Exception as e:
        print(f"Jira comment connection error: {e}")

    return False


def resolve_jira_ticket(issue_key):
    try:
        result = jira_request(
            "GET",
            f"/rest/api/3/issue/{issue_key}/transitions"
        )

        resolve_id = None

        for transition in result.get("transitions", []):
            if transition.get("name", "").lower() == "resolve":
                resolve_id = transition.get("id")
                break

        if not resolve_id:
            print(f"No Resolve transition available for {issue_key}")
            return False

        jira_request(
            "POST",
            f"/rest/api/3/issue/{issue_key}/transitions",
            {
                "transition": {
                    "id": resolve_id
                }
            }
        )

        print(f"Jira ticket resolved: {issue_key}")
        return True

    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        print(f"Jira transition error: HTTP {e.code}")
        print(error_body)

    except Exception as e:
        print(f"Jira transition connection error: {e}")

    return False


def collect_incident_timeline(issue_key, alert):
    labels = alert.get("labels", {})
    interface = labels.get("ifName", "")

    if not issue_key or not interface:
        print("Timeline collection skipped: missing Jira key or interface.")
        return

    try:
        import time

        end = int(time.time())
        start = end - (15 * 60)

        command = [
            "/opt/mnoc-jira/investigation/timeline/collect_timeline.sh",
            issue_key,
            interface,
            str(start),
            str(end),
            "15"
        ]

        print("=== Starting Automatic Incident Timeline Collection ===")
        print(f"Jira ticket: {issue_key}")
        print(f"Interface: {interface}")
        print(f"Start epoch: {start}")
        print(f"End epoch: {end}")

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.returncode != 0:
            print("Timeline collection failed.")
            print(result.stderr)
            return

        if result.stdout:
            print(result.stdout.strip())

        print("Automatic incident timeline collection completed.")

    except subprocess.TimeoutExpired:
        print("Timeline collection timed out.")

    except Exception as e:
        print(f"Timeline collection error: {e}")

def collect_incident_evidence(issue_key, alert):
    labels = alert.get("labels", {})
    fingerprint = alert.get("fingerprint", "")

    interface = labels.get("ifName", "")

    if not issue_key or not fingerprint or not interface:
        print("Evidence collection skipped: missing Jira key, fingerprint, or interface.")
        return

    evidence_dir = f"/opt/mnoc-jira/evidence/{issue_key}"

    commands = [
        [
            "/opt/mnoc-jira/evidence/collect_prometheus.sh",
            issue_key,
            interface
        ],
        [
            "/opt/mnoc-jira/evidence/collect_alertmanager.sh",
            issue_key,
            fingerprint
        ],
        [
            "/opt/mnoc-jira/evidence/collect_snmp.sh",
            issue_key,
            interface
        ],
        [
            "/opt/mnoc-jira/evidence/create_manifest.sh",
            issue_key,
            interface,
            fingerprint,
            labels.get("alertname", "UnknownAlert")
        ]
    ]

    print("=== Starting Incident Evidence Collection ===")
    print(f"Jira ticket: {issue_key}")
    print(f"Interface: {interface}")
    print(f"Fingerprint: {fingerprint}")

    try:
        for command in commands:
            print(f"Running: {' '.join(command)}")

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode != 0:
                print(f"Evidence command failed: {' '.join(command)}")
                print(result.stderr)
                return

            if result.stdout:
                print(result.stdout.strip())

        print(f"Evidence collection completed: {evidence_dir}")

    except subprocess.TimeoutExpired:
        print("Evidence collection timed out.")

    except Exception as e:
        print(f"Evidence collection error: {e}")


def run_investigation_pipeline(issue_key):
    """
    Run the deterministic investigation, AI investigation,
    and Jira publication stages for an incident.
    """
    if not issue_key:
        print("Investigation pipeline skipped: missing Jira issue key.")
        return False

    commands = [
        [
            "/usr/bin/python3",
            "/opt/mnoc-jira/investigation/investigate_incident.py",
            issue_key
        ],
        [
            "/usr/bin/python3",
            "/opt/mnoc-jira/ai-investigation/ai_investigator.py",
            issue_key
        ],
        [
            "/usr/bin/python3",
            "/opt/mnoc-jira/ai-investigation/scripts/publish_investigation_to_jira.py",
            issue_key
        ]
    ]

    print("=== Starting Automated Investigation Pipeline ===")
    print(f"Jira ticket: {issue_key}")

    try:
        for command in commands:
            print(f"Running: {' '.join(command)}")

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.stdout:
                print(result.stdout.strip())

            if result.returncode != 0:
                print(f"Investigation stage failed: {' '.join(command)}")
                if result.stderr:
                    print(result.stderr.strip())
                return False

        print(f"Automated investigation pipeline completed: {issue_key}")
        return True

    except subprocess.TimeoutExpired:
        print(f"Investigation pipeline timed out: {issue_key}")
        return False

    except Exception as e:
        print(f"Investigation pipeline error: {e}")
        return False


def collect_windows_incident_evidence(issue_key, alert):
    labels = alert.get("labels", {})
    fingerprint = alert.get("fingerprint", "")
    service = labels.get("service", "")
    instance = labels.get("instance", "")

    if not all([issue_key, fingerprint, service, instance]):
        print("Windows evidence collection skipped: required alert fields missing.")
        return False

    commands = [
        [
            "/opt/mnoc-jira/evidence/collect_windows.sh",
            issue_key
        ],
        [
            "/usr/bin/python3",
            "/opt/mnoc-jira/evidence/create_windows_manifest.py",
            issue_key,
            labels.get("alertname", "UnknownAlert"),
            fingerprint,
            instance,
            service
        ]
    ]

    print("=== Starting Windows Incident Evidence Collection ===")
    print(f"Jira ticket: {issue_key}")
    print(f"Windows device: {instance}")
    print(f"Affected service: {service}")

    try:
        for command in commands:
            print(f"Running: {' '.join(command)}")
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=120
            )

            if result.stdout:
                print(result.stdout.strip())

            if result.returncode != 0:
                print(f"Windows evidence stage failed: {' '.join(command)}")
                if result.stderr:
                    print(result.stderr.strip())
                return False

        print("Windows evidence collection completed.")
        return True

    except subprocess.TimeoutExpired:
        print("Windows evidence collection timed out.")
        return False

    except Exception as e:
        print(f"Windows evidence collection error: {e}")
        return False


def run_windows_investigation_pipeline(issue_key):
    if not issue_key:
        print("Windows investigation skipped: missing Jira issue key.")
        return False

    commands = [
        [
            "/usr/bin/python3",
            "/opt/mnoc-jira/investigation/investigate_windows.py",
            issue_key
        ],
        [
            "/usr/bin/python3",
            "/opt/mnoc-jira/ai-investigation/evidence/build_windows_summary.py",
            issue_key
        ],
        [
            "/usr/bin/python3",
            "/opt/mnoc-jira/ai-investigation/windows_ai_investigator.py",
            issue_key
        ],
        [
            "/usr/bin/python3",
            "/opt/mnoc-jira/ai-investigation/scripts/publish_windows_investigation.py",
            issue_key
        ]
    ]

    print("=== Starting Windows Investigation Pipeline ===")
    print(f"Jira ticket: {issue_key}")

    try:
        for command in commands:
            print(f"Running: {' '.join(command)}")

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.stdout:
                print(result.stdout.strip())

            if result.returncode != 0:
                print(f"Windows investigation stage failed: {' '.join(command)}")
                if result.stderr:
                    print(result.stderr.strip())
                return False

        print(f"Windows investigation pipeline completed: {issue_key}")
        return True

    except subprocess.TimeoutExpired:
        print(f"Windows investigation pipeline timed out: {issue_key}")
        return False

    except Exception as e:
        print(f"Windows investigation pipeline error: {e}")
        return False


def verify_windows_service_recovery(alert):
    labels = alert.get("labels", {})
    service = labels.get("service", "")
    instance = labels.get("instance", "")

    if not service or not instance:
        print("Windows recovery verification failed: missing service or instance.")
        return False

    query = (
        'windows_service_state{job="windows_server",'
        f'service="{service}",state="running",instance="{instance}"}}'
    )

    url = "http://127.0.0.1:9090/api/v1/query?" + urllib.parse.urlencode(
        {"query": query}
    )

    try:
        with urllib.request.urlopen(url, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))

        if result.get("status") != "success":
            print("Prometheus recovery query was unsuccessful.")
            return False

        samples = result.get("data", {}).get("result", [])

        for sample in samples:
            metric = sample.get("metric", {})
            value = sample.get("value", [])

            if (
                metric.get("service") == service
                and metric.get("instance") == instance
                and len(value) >= 2
                and float(value[1]) == 1.0
            ):
                print(f"Windows recovery verified: {service} is running on {instance}.")
                return True

        print(f"Windows recovery NOT verified: {service} is not confirmed running.")
        return False

    except Exception as e:
        print(f"Windows recovery verification error: {e}")
        return False


def process_alert(alert):
    status = alert.get("status")
    labels = alert.get("labels", {})
    fingerprint = alert.get("fingerprint")

    if not fingerprint:
        print("Alert has no fingerprint. Skipping.")
        return

    state = load_state()

    if status == "firing":

        if fingerprint in state and state[fingerprint].get("status") == "firing":
            issue_key = state[fingerprint].get("issue_key")

            print("=== Duplicate Alert Detected ===")
            print(f"Fingerprint: {fingerprint}")
            print(f"Existing Jira ticket: {issue_key}")
            print("No duplicate ticket will be created.")

            return

        if fingerprint in state and state[fingerprint].get("status") == "resolved":
            print("=== New Incident Recurrence Detected ===")
            print(f"Fingerprint: {fingerprint}")
            print(f"Previous Jira ticket: {state[fingerprint].get('issue_key')}")
            print("Previous incident is resolved. Creating a new Jira ticket.")

        issue_key = create_jira_ticket(alert)

        if issue_key:
            state[fingerprint] = {
                "issue_key": issue_key,
                "alertname": labels.get("alertname", ""),
                "instance": labels.get("instance", ""),
                "ifName": labels.get("ifName", ""),
                "category": labels.get("category", ""),
                "service": labels.get("service", ""),
                "status": "firing",
                "startsAt": alert.get("startsAt", "")
            }

            save_state(state)

            print("Incident state saved.")

            is_windows = (
                labels.get("category", "").lower() == "windows"
                or bool(labels.get("service"))
            )

            if is_windows:
                print("=== Windows Incident Detected ===")

                evidence_ok = collect_windows_incident_evidence(
                    issue_key, alert
                )

                if evidence_ok:
                    run_windows_investigation_pipeline(issue_key)
                else:
                    print("Windows investigation not started: evidence collection failed.")

                return

            collect_incident_evidence(issue_key, alert)

            collect_incident_timeline(issue_key, alert)

    elif status == "resolved":

        if fingerprint not in state:
            print("=== Resolved Alert Without Stored Ticket ===")
            print(f"Fingerprint: {fingerprint}")
            print("No Jira ticket mapping found.")
            return

        issue_key = state[fingerprint].get("issue_key")
        starts_at = state[fingerprint].get("startsAt", "")
        ends_at = alert.get("endsAt", "")

        print("=== Alert Resolved ===")
        print(f"Fingerprint: {fingerprint}")
        print(f"Jira ticket: {issue_key}")
        print(f"Alert startsAt: {starts_at}")
        print(f"Alert endsAt: {ends_at}")

        incident_state = state.get(fingerprint, {})

        is_windows = (
            labels.get("category", "").lower() == "windows"
            or bool(labels.get("service"))
            or incident_state.get("category", "").lower() == "windows"
            or bool(incident_state.get("service"))
        )

        if is_windows:
            print("=== Windows Incident Recovery Verification ===")

            if not verify_windows_service_recovery(alert):
                print("Windows incident remains open: recovery not verified.")
                return

            service = labels.get(
                "service", incident_state.get("service", "unknown")
            )
            instance = labels.get(
                "instance", incident_state.get("instance", "unknown")
            )

            recovery_comment = (
                "NOC monitoring has confirmed that the Windows alert condition "
                "has cleared.\n\n"
                f"Alert: {labels.get('alertname', 'UnknownAlert')}\n"
                f"Device: {instance}\n"
                f"Service: {service}\n\n"
                f"Prometheus currently confirms that the {service} service "
                "is running. This verifies the current service state only; "
                "it does not establish the original root cause.\n\n"
                "Human NOC validation is required before accepting the "
                "investigation conclusions."
            )

            comment_added = add_jira_comment(
                issue_key, recovery_comment
            )

            if comment_added:
                resolved = resolve_jira_ticket(issue_key)

                if resolved:
                    state[fingerprint]["status"] = "resolved"
                    save_state(state)
                    print("Windows incident state updated to resolved.")
                else:
                    print("Recovery verified, but Jira ticket resolution failed.")
            else:
                print("Recovery verified, but Jira recovery comment failed.")

            return

        if starts_at and ends_at:
            try:
                from datetime import datetime, timezone

                start_dt = datetime.fromisoformat(
                    starts_at.replace("Z", "+00:00")
                )
                end_dt = datetime.fromisoformat(
                    ends_at.replace("Z", "+00:00")
                )

                start_epoch = int(start_dt.timestamp())
                end_epoch = int(end_dt.timestamp())

                interface = labels.get("ifName", "")

                if interface and end_epoch >= start_epoch:
                    command = [
                        "/opt/mnoc-jira/investigation/timeline/collect_timeline.sh",
                        issue_key,
                        interface,
                        str(start_epoch),
                        str(end_epoch),
                        "15"
                    ]

                    print("=== Collecting Final Incident Timeline ===")
                    print(f"Interface: {interface}")
                    print(f"Start epoch: {start_epoch}")
                    print(f"End epoch: {end_epoch}")

                    result = subprocess.run(
                        command,
                        capture_output=True,
                        text=True,
                        timeout=60
                    )

                    if result.returncode == 0:
                        if result.stdout:
                            print(result.stdout.strip())

                        print("Final incident timeline collected.")
                    else:
                        print("Final incident timeline collection failed.")
                        print(result.stderr)
                else:
                    print("Final timeline skipped: missing interface or invalid time range.")

            except subprocess.TimeoutExpired:
                print("Final timeline collection timed out.")

            except Exception as e:
                print(f"Final timeline collection error: {e}")

        else:
            print("Final timeline skipped: startsAt or endsAt unavailable.")

        print("=== Running Investigation Pipeline After Final Timeline ===")
        run_investigation_pipeline(issue_key)

        comment = (
            "NOC monitoring has confirmed that the alert condition has cleared.\n\n"
            f"Alert: {labels.get('alertname', 'UnknownAlert')}\n"
            f"Device: {labels.get('instance', 'unknown')}\n"
            f"Interface: {labels.get('ifName', 'unknown')}\n\n"
            "The affected interface is reporting UP, and the monitoring alert "
            "is no longer active. Recovery has been processed automatically "
            "and the incident has been transitioned to Completed."
        )

        comment_added = add_jira_comment(issue_key, comment)

        if comment_added:
            resolved = resolve_jira_ticket(issue_key)

            if resolved:
                state[fingerprint]["status"] = "resolved"
                save_state(state)
                print("Incident state updated to resolved.")
            else:
                print("Recovery comment added, but Jira ticket was not resolved.")


class AlertmanagerHandler(BaseHTTPRequestHandler):

    def do_POST(self):

        content_length = int(
            self.headers.get("Content-Length", 0)
        )

        body = self.rfile.read(content_length)

        try:
            payload = json.loads(body.decode("utf-8"))

            print("\n=== Alertmanager Event Received ===")
            print(f"Status: {payload.get('status')}")

            for alert in payload.get("alerts", []):
                process_alert(alert)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"processed"}')

        except Exception as e:

            print(f"Error processing Alertmanager event: {e}")

            self.send_response(400)
            self.end_headers()

    def log_message(self, format, *args):
        print(f"[Webhook] {format % args}")


if __name__ == "__main__":

    print(f"MNOC Jira Webhook listening on {HOST}:{PORT}")

    server = HTTPServer(
        (HOST, PORT),
        AlertmanagerHandler
    )

    server.serve_forever()
