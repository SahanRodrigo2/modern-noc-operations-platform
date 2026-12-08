#!/bin/bash
set -e

ISSUE_KEY="$1"
IFACE="$2"
START="$3"
END="$4"
STEP="${5:-15}"

if [ -z "$ISSUE_KEY" ] || [ -z "$IFACE" ] || [ -z "$START" ] || [ -z "$END" ]; then
    echo "Usage: $0 <JIRA-KEY> <interface> <start-epoch> <end-epoch> [step]"
    exit 1
fi

EVIDENCE_DIR="/opt/mnoc-jira/evidence/$ISSUE_KEY"
TIMELINE_DIR="/opt/mnoc-jira/investigation/timeline/$ISSUE_KEY"

mkdir -p "$EVIDENCE_DIR" "$TIMELINE_DIR"

echo "Collecting historical Prometheus timeline..."
echo "Issue: $ISSUE_KEY"
echo "Interface: $IFACE"
echo "Start: $START"
echo "End:   $END"
echo "Step:  $STEP seconds"

curl -sG 'http://localhost:9090/api/v1/query_range' \
    --data-urlencode "query=ifOperStatus{job=\"snmp_vyos\",ifName=\"$IFACE\"}" \
    --data-urlencode "start=$START" \
    --data-urlencode "end=$END" \
    --data-urlencode "step=$STEP" \
    > "$TIMELINE_DIR/interface_status_range.json"

echo "Historical interface timeline collected."

curl -sG 'http://localhost:9090/api/v1/query_range' \
    --data-urlencode "query=ifHCInOctets{job=\"snmp_vyos\",ifName=\"$IFACE\"}" \
    --data-urlencode "start=$START" \
    --data-urlencode "end=$END" \
    --data-urlencode "step=$STEP" \
    > "$TIMELINE_DIR/in_octets_range.json"

curl -sG 'http://localhost:9090/api/v1/query_range' \
    --data-urlencode "query=ifHCOutOctets{job=\"snmp_vyos\",ifName=\"$IFACE\"}" \
    --data-urlencode "start=$START" \
    --data-urlencode "end=$END" \
    --data-urlencode "step=$STEP" \
    > "$TIMELINE_DIR/out_octets_range.json"

echo "Traffic timelines collected."
echo "Timeline evidence: $TIMELINE_DIR"
