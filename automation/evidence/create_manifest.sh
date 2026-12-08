#!/bin/bash

set -e

ISSUE_KEY="$1"
IFACE="$2"
FINGERPRINT="$3"
ALERTNAME="$4"

if [ -z "$ISSUE_KEY" ] || [ -z "$IFACE" ] || [ -z "$FINGERPRINT" ] || [ -z "$ALERTNAME" ]; then
    echo "Usage: $0 <JIRA-KEY> <interface> <fingerprint> <alertname>"
    exit 1
fi

EVIDENCE_DIR="/opt/mnoc-jira/evidence/$ISSUE_KEY"

if [ ! -d "$EVIDENCE_DIR" ]; then
    echo "Evidence directory not found: $EVIDENCE_DIR"
    exit 1
fi

cat > "$EVIDENCE_DIR/incident_manifest.json" <<META
{
  "issue_key": "$ISSUE_KEY",
  "alert": {
    "alertname": "$ALERTNAME",
    "fingerprint": "$FINGERPRINT",
    "interface": "$IFACE",
    "device": "192.168.211.137"
  },
  "evidence_sources": {
    "prometheus": [
      "prometheus_interface_status.json",
      "prometheus_in_octets.json",
      "prometheus_out_octets.json",
      "prometheus_alert.json"
    ],
    "alertmanager": [
      "alertmanager_alert.json",
      "alertmanager_status.json",
      "alertmanager_metadata.json"
    ],
    "snmp": [
      "snmp_raw.txt",
      "snmp_interface_evidence.txt",
      "snmp_metadata.json"
    ]
  },
  "created_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
META

echo "Incident evidence manifest created."
