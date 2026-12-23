# Homelab Infrastructure

A personal homelab documenting hands-on experience in network infrastructure, Linux administration, cybersecurity, remote access, and service monitoring.

## Project objectives

- Build and maintain reliable home network infrastructure.
- Practice Linux server administration and SSH-based management.
- Deploy DNS filtering, secure remote access, and infrastructure monitoring.
- Document configuration decisions, troubleshooting, and validation results.

## Current infrastructure

| Component | Role |
| --- | --- |
| GL.iNet Flint 2 | Router, firewall, and DHCP |
| Ethernet switch | Wired connectivity |
| Raspberry Pi 3 Model B+ | Headless Linux server |
| Windows PC | Management workstation |

```mermaid
flowchart TD
    Internet --> Router[GL.iNet Flint 2]
    Router --> Switch[Ethernet switch]
    Switch --> PC[Windows workstation]
    Switch --> Pi[Raspberry Pi 3 Model B+]
```

## Deployment status

- [x] Raspberry Pi OS Lite installation
- [x] Physical network integration and connectivity testing
- [x] Undervoltage troubleshooting
- [x] SSH connectivity verification
- [x] Secure credentials and update system
- [x] DHCP reservation
- [x] SSH key authentication
- [x] Enforce key-only SSH authentication on the server
- [x] Pi-hole installation
- [x] Pi-hole DNS resolution and blocking validation from the server
- [x] Pi-hole LAN-client DNS validation
- [x] Pi-hole main LAN DHCP DNS integration
- [x] Tailscale Raspberry Pi enrollment
- [x] Tailscale SSH from management workstation (terminal-verified)
- [ ] Additional remote-access validation
- [x] Docker Engine and Docker Compose installation
- [x] Docker container execution validated via healthy Uptime Kuma container
- [x] Uptime Kuma container deployment
- [x] Uptime Kuma dashboard setup and five healthy monitors (user-confirmed)
- [x] Uptime Kuma memory-limit validation
- [x] Discord notification setup and test (user-confirmed)
- [x] Controlled outage and recovery notification test (user-confirmed)

- [x] Custom touchscreen dashboard demo (X11, user-confirmed)
- [x] Live Uptime Kuma metrics on physical dashboard (user-confirmed)
- [x] Automatic dashboard startup after reboot (user-confirmed)
- [x] Synchronize deployment checkout with sanitized repository history (user-confirmed)
- [ ] Workstation telemetry integration and live display validation

## Monitoring coverage

| Monitor | Check |
| --- | --- |
| Router | ICMP reachability |
| DNS filtering service | DNS resolution |
| DNS administration dashboard | HTTP availability |
| Remote administration | TCP service availability |
| Internet connectivity | ICMP reachability |

All five monitors reported healthy according to the user. Monitor targets and credentials are intentionally omitted. Independent monitoring remains a future resilience improvement.

## Documentation

- [Build log and validation results](docs/Homelab-Build-Log.md)
- [Uptime Kuma Compose template](services/uptime-kuma/compose.yaml)
- [Uptime Kuma deployment and memory troubleshooting](services/uptime-kuma/README.md)
- [Custom touchscreen dashboard](services/display-dashboard/README.md)

This project is in active development. Completed work is distinguished from planned changes, and sensitive operational details are omitted from public documentation.

## Public documentation safety

This repository contains reusable examples and learning milestones, not a live network inventory. Keep credentials, actual addresses, device identifiers, exact deployed software or firmware versions, provider details, raw logs, screenshots with sensitive information, and local service data in private notes. Review staged changes before committing; ignored files that were already tracked must be removed from the index separately. Use GitHub secret scanning and push protection when available. If a secret is accidentally published, revoke or rotate it promptly and review repository history separately.
