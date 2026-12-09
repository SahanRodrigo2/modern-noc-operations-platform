# Modern NOC Operations & Intelligent Incident Monitoring Platform

An end-to-end virtual NOC environment built to monitor infrastructure, detect incidents, collect evidence, investigate alerts and manage incident recovery through Jira Service Management.

I developed this project to gain practical experience with infrastructure monitoring and NOC operations. Rather than building isolated dashboards, I connected monitoring, centralized logging, alert management, incident automation and AI-assisted investigation into one workflow.

# Project Architecture

<img width="1562" height="884" alt="00-noc-platform-architecture" src="https://github.com/user-attachments/assets/3f81299d-5acc-41dd-8809-39416ec2b7c4" />



Incident workflow:

Infrastructure Monitoring → Alert Detection → Alertmanager → Python Webhook → Jira Incident → Evidence Collection → Investigation → AI-Assisted Assessment → Human Validation → Recovery Verification

## Technical Documentation

The complete technical project documentation is available below.

**[View Technical Project Documentation (PDF)](docs/technical-documentation/Modern_NOC_Operations_Technical_Documentation.pdf)**

The 82-page document covers:

- Project architecture and virtual lab environment.
- Ubuntu and Windows Server configuration.
- Prometheus monitoring and SNMP-based network monitoring.
- Grafana dashboards, Alertmanager and centralized logging.
- Jira incident automation and evidence collection.
- Deterministic and AI-assisted incident investigation.
- End-to-end testing, recovery verification and practical evidence.

# Key Capabilities

- **Infrastructure monitoring:** Monitor Ubuntu Server, Windows Server and VyOS network interfaces.
- **Performance dashboards:** Visualize Linux and Windows performance metrics using Grafana.
- **Centralized logging:** Collect Ubuntu system logs and Windows Event Logs using Grafana Alloy and Loki.
- **Alert management:** Use Prometheus alert rules and Alertmanager to detect and route infrastructure alerts.
- **Jira integration:** Automatically create incidents, handle duplicate notifications and process resolved alerts.
- **Evidence collection:** Preserve alert information, monitoring results, SNMP data and incident timelines.
- **Deterministic investigation:** Use Python to analyse collected evidence and historical monitoring data.
- **AI-assisted investigation:** Use a locally hosted Qwen model through Ollama to provide an additional evidence-based assessment.
- **Network troubleshooting:** Capture and inspect network traffic using TShark.

## Technology Stack

| Area | Technologies |
|---|---|
| Virtualization | VMware Workstation Pro, EVE-NG |
| Operating Systems | Ubuntu Server 24.04, Windows Server 2022 |
| Network Infrastructure | VyOS, SNMP |
| Monitoring | Prometheus, Node Exporter, Windows Exporter, SNMP Exporter |
| Visualization | Grafana |
| Alert Management | Alertmanager |
| Logging | Grafana Alloy, Loki |
| Incident Management | Jira Service Management |
| Automation | Python, Bash, Webhooks |
| AI Investigation | Ollama, Qwen 2.5 1.5B Instruct |
| Network Analysis | TShark | Wireshark |

## Lab Environment

The project runs in a virtualized environment with the following systems:

| System | Hostname | IP Address |
|---|---|---|
| Ubuntu Monitoring Server | noc-mon-01 | 192.168.211.150 |
| Windows Server 2022 | NOC-WIN-SRV01 | 192.168.211.141 |
| EVE-NG | EVE-NG | 192.168.211.151 |
| VyOS Router | NOC-CORE-R1 | 192.168.211.152 |

- Windows domain: noclab.local
- Virtualization platform: VMware Workstation Pro

## Incident Automation and Investigation

I developed a Python integration between Alertmanager and Jira Service Management.

The integration uses alert fingerprints to associate notifications with incidents. It can identify duplicate notifications for an active incident and handle a later recurrence as a new incident after the previous occurrence has been resolved.

For investigation, I implemented two complementary stages:

1. Deterministic investigation - Python analyses the collected incident evidence and historical monitoring data to establish what the available information confirms.

2. AI-assisted assessment - Ollama runs qwen2.5:1.5b-instruct locally. The model receives the deterministic findings and produces an additional assessment, including possible explanations and further verification steps.

The AI output is not treated as confirmed root cause. Human review remains necessary.

## Practical Testing

I tested the platform using controlled integration tests, duplicate-alert scenarios, synthetic evidence collection and network interface events.

| Test | What it validated |
|---|---|
| MNOC-1 | Manual integration test |
| MNOC-2 | Webhook-to-Jira integration |
| MNOC-3 | Duplicate alert handling |
| MNOC-4 | Controlled VyOS eth2 interface-down alert |
| MNOC-5 | Controlled eth3 interface-down and recovery workflow |
| MNOC-6 | Synthetic evidence collection and incident automation |
| MNOC-7 | Fresh recurrence of the eth3 alert and end-to-end incident processing |



## MNOC-7: End-to-End Test

MNOC-7 was an important validation of the complete incident workflow.

The controlled VyOS eth3 interface test demonstrated:

- Alert detection through Prometheus and Alertmanager.
- Automatic Jira incident creation.
- Incident evidence collection and historical timeline generation.
- Deterministic investigation and local AI-assisted assessment.
- Publication of investigation findings to Jira.
- Recovery verification using monitoring information.
- Processing of the Jira incident's recovery stage.

The recorded timeline contained 75 interface-status samples at 15-second intervals and showed the interface returning to an operational state after approximately 18.5 minutes.

The evidence confirmed the observed interface behaviour, but it did not establish the underlying reason for the failure.

## Project Screenshots

01-prometheus-targets

<img width="1910" height="875" alt="01-prometheus-targets" src="https://github.com/user-attachments/assets/5f8f7055-fe10-4758-b8fb-af8555989ad6" />


02-prometheus-alert-rules

<img width="1891" height="864" alt="02-prometheus-alert-rules" src="https://github.com/user-attachments/assets/050be6fa-f777-4577-8f83-981bce1f1bec" />


03-grafana-noc-dashboard

<img width="1873" height="849" alt="03-grafana-noc-dashboard" src="https://github.com/user-attachments/assets/5cc43637-d9a4-4d89-8658-38c9d00a70df" />


04-windows-server-monitoring

<img width="1913" height="870" alt="04-windows-server-monitoring" src="https://github.com/user-attachments/assets/5cda3de1-f9a8-4449-a71f-c30e0461397a" />


05-centralized-logging

<img width="1641" height="867" alt="05-centralized-logging" src="https://github.com/user-attachments/assets/66b5e844-36dc-4892-8881-c4651c04efd3" />


06-windows-event-monitoring

<img width="1912" height="824" alt="06-windows-event-monitoring" src="https://github.com/user-attachments/assets/8940fd12-4553-40e8-bb8b-bb67b054d09c" />


07-alertmanager-notifications

<img width="1896" height="861" alt="07-alertmanager-notifications" src="https://github.com/user-attachments/assets/c8d1c1f6-3ce1-40d8-9c6c-a1a1ba8bb345" />


08-jira-incident-management

<img width="1913" height="804" alt="08-jira-incident-management" src="https://github.com/user-attachments/assets/65d2ec0c-af72-49df-8f63-1047e8fe197d" />


09-mnoc-7-incident

<img width="1916" height="867" alt="09-mnoc-7-incident" src="https://github.com/user-attachments/assets/456a333c-136a-4bae-b196-f0433958ecc8" />


10-incident-evidence

<img width="1898" height="864" alt="10-incident-evidence" src="https://github.com/user-attachments/assets/6d9e1f22-d301-4510-8448-cf0de3bfbc57" />


11-ai-investigation-report

<img width="1910" height="866" alt="11-ai-investigation-report" src="https://github.com/user-attachments/assets/997055db-b78c-445e-96f5-f858a89086be" />


12-tshark-packet-analysis

<img width="1901" height="1015" alt="12-tshark-packet-analysis" src="https://github.com/user-attachments/assets/7631db11-24f9-43cc-93a5-2bb13d5596f6" />


## Current Scope and Limitations

The project demonstrates a working monitoring and incident-management workflow in a virtual lab. Some capabilities remain limited:

- The local AI model can produce incomplete or inaccurate assessments and requires human validation.
- The controlled network tests do not represent a complete production network.
- The platform does not automatically repair infrastructure or independently confirm root causes.

Potential future improvements include expanded Windows health checks, additional security monitoring with Wazuh, broader network coverage, improved incident reporting and carefully controlled remediation workflows.

## Skills Demonstrated

- Linux and Windows Server administration
- Active Directory, DNS, DHCP and Group Policy
- Infrastructure and network monitoring
- Prometheus alert configuration and Grafana dashboards
- Centralized logging with Alloy and Loki
- SNMP-based network monitoring
- Python automation and REST API integration
- Jira Service Management incident workflows
- Incident evidence collection and investigation
- Local AI integration and human-validated analysis
- Network troubleshooting and packet analysis

## Project Documentation

The repository includes the architecture diagram, lab topology, configuration files, screenshots and implementation code. The detailed technical documentation covers the environment, configurations, testing methodology, incident investigation and project limitations.
