# AI-Assisted Incident Investigation

## Overview

This module provides AI-assisted investigation capabilities for the Modern NOC Operations & Intelligent Incident Monitoring Platform.

It supports investigation of infrastructure alerts, analysis of collected monitoring evidence, and preparation of investigation findings for incident management.

AI-generated findings are intended to assist NOC engineers. They do not independently establish root cause or perform automated remediation.

## Components

| File | Purpose |
|---|---|
| `ai_investigator.py` | AI-assisted incident investigation |
| `windows_ai_investigator.py` | Windows incident investigation |
| `investigation_prompt.txt` | Investigation prompt and analysis guidance |
| `publish_investigation_to_jira.py` | Publishes investigation findings to Jira |
| `publish_windows_investigation.py` | Publishes Windows investigation findings |

## Investigation Workflow

1. Receive an infrastructure monitoring alert.
2. Collect relevant monitoring evidence.
3. Analyse the available evidence using the investigation scripts.
4. Generate AI-assisted investigation findings.
5. Review the findings before using them in incident management.
6. Publish the relevant investigation results to Jira.

## Integration

This module works alongside the platform's monitoring and incident-management components, including Prometheus, Grafana, Loki, Alertmanager, Python automation, and Jira Service Management.

## Important Notes

- AI-generated analysis should be reviewed by a NOC engineer.
- Findings must be supported by available monitoring evidence.
- Do not place API tokens, passwords, or private credentials in source files.
- Configure integrations using environment variables.
