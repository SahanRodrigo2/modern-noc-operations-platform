#!/bin/bash

set -euo pipefail

ISSUE_KEY="${1:-}"

if [ -z "$ISSUE_KEY" ]; then
    echo "Usage: $0 <JIRA-KEY>"
    exit 1
fi

EVIDENCE_DIR="/opt/mnoc-jira/evidence/$ISSUE_KEY"
PROMETHEUS="http://localhost:9090"

mkdir -p "$EVIDENCE_DIR"

collect_metric() {
    local filename="$1"
    local query="$2"

    echo "Collecting $filename"

    curl -fsSG "$PROMETHEUS/api/v1/query" \
        --data-urlencode "query=$query" \
        -o "$EVIDENCE_DIR/$filename"
}

collect_metric "windows_cpu_usage.json" \
'100 - (avg by(instance) (rate(windows_cpu_time_seconds_total{job="windows_server",mode="idle"}[5m])) * 100)'

collect_metric "windows_memory_available.json" \
'windows_memory_available_bytes{job="windows_server"}'

collect_metric "windows_disk_free.json" \
'windows_logical_disk_free_bytes{job="windows_server",volume="C:"}'

collect_metric "windows_disk_size.json" \
'windows_logical_disk_size_bytes{job="windows_server",volume="C:"}'

collect_metric "windows_os_info.json" \
'windows_os_info{job="windows_server"}'

collect_metric "windows_ad_dns_services.json" \
'windows_service_state{job="windows_server",service=~"NTDS|DNS"}'

collect_metric "windows_prometheus_alerts.json" \
'ALERTS{job="windows_server"}'

echo "Windows evidence collection completed: $EVIDENCE_DIR"
