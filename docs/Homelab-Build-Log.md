# Homelab Infrastructure — Build Log

## December 22, 2026 — Raspberry Pi Deployment

### Objective

Build a headless Linux server for DNS filtering, secure
remote access, and infrastructure monitoring while developing
hands-on networking and Linux administration skills.

### Network Topology

```mermaid
flowchart TD
    Internet --> R[GL.iNet Flint 2]
    R --> S[Ethernet Switch]
    S --> PC[Windows PC]
    S --> PI[Raspberry Pi 3 Model B+]
```

### Hardware and Software

| Component | Configuration |
|---|---|
| Router | GL.iNet Flint 2 |
| Server | Raspberry Pi 3 Model B+ |
| Revision | 1.4 |
| OS | Raspberry Pi OS Lite (Debian-based) |
| Architecture | ARM64 |
| Storage | 64 GB microSD |
| Memory | 904 MiB usable |
| Network | Ethernet |
| Remote administration | SSH |

### Completed Tasks

- Installed Raspberry Pi OS Lite.
- Integrated the network switch.
- Connected the Raspberry Pi and PC via Ethernet.
- Resolved intermittent undervoltage warnings.
- Troubleshot SSH connection refusal.
- Established remote SSH access.
- Verified hardware and software specifications.

### Validation Results

| Test | Result |
|---|---|
| ICMP connectivity | Passed |
| Packet loss | 0% |
| Average latency | 1 ms |
| SSH connection | Successful |
| Power stability | throttled=0x0 |

### Upcoming Tasks

- [ ] Secure user credentials
- [ ] Update operating system
- [ ] Configure DHCP reservation
- [ ] Configure SSH key authentication
- [ ] Install Pi-hole
- [ ] Install Tailscale
- [ ] Install Uptime Kuma
- [ ] Validate and monitor services
