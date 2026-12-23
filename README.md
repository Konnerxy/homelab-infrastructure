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
- [ ] Uptime Kuma dashboard, monitors, and memory-limit validation

## Documentation

- [Build log and validation results](docs/Homelab-Build-Log.md)
- [Uptime Kuma Compose template](services/uptime-kuma/compose.yaml)

This project is in active development. Completed work is distinguished from planned changes, and sensitive operational details are omitted from public documentation.
