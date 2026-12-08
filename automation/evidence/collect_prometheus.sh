#!/bin/bash

set -e

ISSUE_KEY="$1"
IFACE="$2"

if [ -z "$ISSUE_KEY" ] || [ -z "$IFACE" ]; then
    echo "Usage: $0 <JIRA-KEY> <interface>"
    exit 1
fi

EVIDENCE_DIR="/opt/mnoc-jira/evidence/$ISSUE_KEY"
mkdir -p "$EVIDENCE_DIR"

echo "Collecting Prometheus evidence for $ISSUE_KEY / $IFACE"

curl -sG 'http://localhost:9090/api/v1/query' \
  --data-urlencode "query=ifOperStatus{job=\"snmp_vyos\",ifName=\"$IFACE\"}" \
  > "$EVIDENCE_DIR/prometheus_interface_status.json"

curl -sG 'http://localhost:9090/api/v1/query' \
  --data-urlencode "query=ifHCInOctets{job=\"snmp_vyos\",ifName=\"$IFACE\"}" \
  > "$EVIDENCE_DIR/prometheus_in_octets.json"

curl -sG 'http://localhost:9090/api/v1/query' \
  --data-urlencode "query=ifHCOutOctets{job=\"snmp_vyos\",ifName=\"$IFACE\"}" \
  > "$EVIDENCE_DIR/prometheus_out_octets.json"

curl -sG 'http://localhost:9090/api/v1/query' \
  --data-urlencode "query=ALERTS{alertname=\"InterfaceDown\",ifName=\"$IFACE\"}" \
  > "$EVIDENCE_DIR/prometheus_alert.json"

echo "Prometheus evidence collected."
