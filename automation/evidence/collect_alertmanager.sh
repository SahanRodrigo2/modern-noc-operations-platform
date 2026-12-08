#!/bin/bash

set -e

ISSUE_KEY="$1"
FINGERPRINT="$2"

if [ -z "$ISSUE_KEY" ] || [ -z "$FINGERPRINT" ]; then
    echo "Usage: $0 <JIRA-KEY> <fingerprint>"
    exit 1
fi

EVIDENCE_DIR="/opt/mnoc-jira/evidence/$ISSUE_KEY"
mkdir -p "$EVIDENCE_DIR"

echo "Collecting Alertmanager evidence for $ISSUE_KEY"

curl -s 'http://localhost:9093/api/v2/alerts' \
  | jq --arg fp "$FINGERPRINT" \
    '[.[] | select(.fingerprint == $fp)]' \
  > "$EVIDENCE_DIR/alertmanager_alert.json"

curl -s 'http://localhost:9093/api/v2/status' \
  | jq '{cluster,status,versionInfo}' \
  > "$EVIDENCE_DIR/alertmanager_status.json"

cat > "$EVIDENCE_DIR/alertmanager_metadata.json" <<META
{
  "issue_key": "$ISSUE_KEY",
  "fingerprint": "$FINGERPRINT",
  "collected_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
META

echo "Alertmanager evidence collected."
