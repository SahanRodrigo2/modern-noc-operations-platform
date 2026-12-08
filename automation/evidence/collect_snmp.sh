#!/bin/bash

set -e

ISSUE_KEY="$1"
IFACE="$2"
TARGET="192.168.211.137"

if [ -z "$ISSUE_KEY" ] || [ -z "$IFACE" ]; then
    echo "Usage: $0 <JIRA-KEY> <interface>"
    exit 1
fi

EVIDENCE_DIR="/opt/mnoc-jira/evidence/$ISSUE_KEY"
mkdir -p "$EVIDENCE_DIR"

echo "Collecting SNMP evidence for $ISSUE_KEY / $IFACE"

curl -s \
  "http://localhost:9116/snmp?target=$TARGET&module=if_mib&auth=noc_v2" \
  > "$EVIDENCE_DIR/snmp_raw.txt"

grep -E "^(ifName|ifAlias|ifOperStatus|ifHCInOctets|ifHCOutOctets)" \
  "$EVIDENCE_DIR/snmp_raw.txt" \
  | grep "ifName=\"$IFACE\"" \
  > "$EVIDENCE_DIR/snmp_interface_evidence.txt" || true

cat > "$EVIDENCE_DIR/snmp_metadata.json" <<META
{
  "issue_key": "$ISSUE_KEY",
  "target": "$TARGET",
  "interface": "$IFACE",
  "module": "if_mib",
  "auth": "noc_v2",
  "collected_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
META

echo "SNMP evidence collected."
