# Modern NOC Operations & Intelligent Incident Monitoring Platform

An end-to-end virtual NOC environment built to monitor infrastructure, detect incidents, collect evidence, investigate alerts and manage incident recovery through Jira Service Management.

I developed this project to gain practical experience with infrastructure monitoring and NOC operations. Rather than building isolated dashboards, I connected monitoring, centralized logging, alert management, incident automation and AI-assisted investigation into one workflow.

**Project Architecture**

<img width="1562" height="884" alt="00-noc-platform-architecture" src="https://github.com/user-attachments/assets/3f81299d-5acc-41dd-8809-39416ec2b7c4" />


Incident workflow:

Infrastructure Monitoring → Alert Detection → Alertmanager → Python Webhook → Jira Incident → Evidence Collection → Investigation → AI-Assisted Assessment → Human Validation → Recovery Verification

**Key Capabilities**

Infrastructure monitoring: Monitor Ubuntu Server, Windows Server and VyOS network interfaces.

Performance dashboards: Visualize Linux and Windows performance metrics using Grafana.

Centralized logging: Collect Ubuntu system logs and Windows Event Logs using Grafana Alloy and Loki.

Alert management: Use Prometheus alert rules and Alertmanager to detect and route infrastructure alerts.

Jira integration: Automatically create incidents, handle duplicate notifications and process resolved alerts.

Evidence collection: Preserve alert information, monitoring results, SNMP data and incident timelines.

Deterministic investigation: Use Python to analyse collected evidence and historical monitoring data.

AI-assisted investigation: Use a locally hosted Qwen model through Ollama to provide an additional evidence-based assessment.

Network troubleshooting: Capture and inspect network traffic using TShark.

## Technology Stack

| Area | Technologies |
|---|---|
| Virtualization | VMware Workstation Pro, EVE-NG |
| Operating Systems | Ubuntu Server 24.04, Windows Server 2022 |
| Network Infrastructure | VyOS, SNMP |
| Monitoring | Prometheus, Node Exporter, Windows Exporter, SNMP Exporter |
| Visualization | Grafana |
| Logging | Grafana Alloy, Loki |
| Alerting | Alertmanager |
| Incident Management | Jira Service Management |
| Automation | Python, Bash |
| AI Investigation | Ollama, Qwen 2.5 1.5B Instruct |
| Network Analysis | TShark | Wireshark |

Lab Environment

The project runs in a virtualized environment with the following systems:

System

Hostname

IP address

Ubuntu Monitoring Server

noc-mon-01

192.168.211.150

Windows Server 2022

NOC-WIN-SRV01

192.168.211.141

EVE-NG

EVE-NG

192.168.211.151

VyOS Router

NOC-CORE-R1

192.168.211.152

Windows domain: noclab.local

Virtualization platform: VMware Workstation Pro

Incident Automation and Investigation

I developed a Python integration between Alertmanager and Jira Service Management.

The integration uses alert fingerprints to associate notifications with incidents. It can identify duplicate notifications for an active incident and handle a later recurrence as a new incident after the previous occurrence has been resolved.

For investigation, I implemented two complementary stages:

1. Deterministic investigation

Python analyses the collected incident evidence and historical monitoring data to establish what the available information confirms.

2. AI-assisted assessment

Ollama runs qwen2.5:1.5b-instruct locally. The model receives the deterministic findings and produces an additional assessment, including possible explanations and further verification steps.

The AI output is not treated as confirmed root cause. Human review remains necessary.

Practical Testing

I tested the platform using controlled integration tests, duplicate-alert scenarios, synthetic evidence collection and network interface events.

Test

What it validated

MNOC-1

Manual integration test

MNOC-2

Webhook-to-Jira integration

MNOC-3

Duplicate alert handling

MNOC-4

Controlled VyOS eth2 interface-down alert

MNOC-5

Controlled eth3 interface-down and recovery workflow

MNOC-6

Synthetic evidence collection and incident automation

MNOC-7

Fresh recurrence of the eth3 alert and end-to-end incident processing

MNOC-7: End-to-End Test

MNOC-7 was an important validation of the complete incident workflow.

The controlled VyOS eth3 interface test demonstrated:

Alert detection through Prometheus and Alertmanager.

Automatic Jira incident creation.

Incident evidence collection and historical timeline generation.

Deterministic investigation and local AI-assisted assessment.

Publication of investigation findings to Jira.

Recovery verification using monitoring information.

Processing of the Jira incident's recovery stage.

The recorded timeline contained 75 interface-status samples at 15-second intervals and showed the interface returning to an operational state after approximately 18.5 minutes.

The evidence confirmed the observed interface behaviour, but it did not establish the underlying reason for the failure.

Project Screenshots

<details>
<summary><strong>Monitoring and dashboards</strong></summary>









</details>

<details>
<summary><strong>Logging and incident management</strong></summary>









</details>

<details>
<summary><strong>Investigation and network troubleshooting</strong></summary>









</details>

Repository Structure

modern-noc-operations-platform/
├── automation/
│   ├── ai-investigation/
│   ├── investigation/
│   ├── jira-integration/
│   └── scripts/
├── docs/
│   ├── architecture/
│   ├── lab-environment/
│   └── screenshots/
├── monitoring/
│   ├── alertmanager/
│   ├── alloy/
│   ├── loki/
│   └── prometheus/
├── .gitignore
└── README.md

The automation directory contains the Python investigation, Jira integration and timeline collection components. The monitoring directory contains the Prometheus, Alertmanager, Alloy and Loki configuration files.

Current Scope and Limitations

The project demonstrates a working monitoring and incident-management workflow in a virtual lab. Some capabilities remain limited:

Windows CPU, memory and disk metrics are collected and displayed, but equivalent Prometheus resource alert rules are not yet configured.

The Windows critical-service alert checks selected NTDS and DNS service states; it is not a complete Active Directory or DNS health assessment.

The local AI model can produce incomplete or inaccurate assessments and requires human validation.

The controlled network tests do not represent a complete production network.

The platform does not automatically repair infrastructure or independently confirm root causes.

Potential future improvements include expanded Windows health checks, additional security monitoring with Wazuh, broader network coverage, improved incident reporting and carefully controlled remediation workflows.

Skills Demonstrated

Linux and Windows Server administration

Active Directory, DNS, DHCP and Group Policy

Infrastructure and network monitoring

Prometheus alert configuration and Grafana dashboards

Centralized logging with Alloy and Loki

SNMP-based network monitoring

Python automation and REST API integration

Jira Service Management incident workflows

Incident evidence collection and investigation

Local AI integration and human-validated analysis

Network troubleshooting and packet analysis

Project Documentation

The repository includes the architecture diagram, lab topology, configuration files, screenshots and implementation code. The detailed technical documentation covers the environment, configurations, testing methodology, incident investigation and project limitations.
