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

- [x] Secure user credentials
- [x] Update operating system
- [x] Configure DHCP reservation
- [x] Configure SSH key authentication
- [x] Enforce key-only SSH authentication on the server
- [x] Install Pi-hole
- [x] Verify Pi-hole DNS resolution and blocking from the server
- [x] Verify Pi-hole from a LAN client
- [x] Integrate Pi-hole with main LAN router DHCP DNS settings
- [x] Enroll Raspberry Pi in Tailscale
- [x] Verify key-authenticated SSH over Tailscale from the management workstation (terminal output supplied)
- [ ] Perform additional remote-access validation
- [ ] Install Uptime Kuma
- [ ] Validate and monitor services

## December 22, 2026 — Initial system maintenance

- Completed the initial user password change and operating system package update (user-confirmed).
- Refreshed package metadata with `sudo apt update` and applied updates with `sudo apt full-upgrade -y`.
- Next: reserve a stable DHCP address, reboot to apply any pending updates, and verify SSH and power stability before deploying services.

Credentials and local network identifiers are maintained privately.

## December 22, 2026 — DHCP reservation

- Configured a DHCP reservation on the router for the Raspberry Pi's wired network interface, retaining its assigned local address (user-confirmed).
- Completed the post-update reboot workflow (user-confirmed). Exact post-reboot command output has not been supplied.
- A reserved address provides a consistent destination for SSH administration and future DNS service configuration.
- Next: deploy and verify SSH public-key authentication before changing server authentication policy.

## December 22, 2026 — SSH key authentication

- Generated an Ed25519 key pair on the Windows management workstation.
- Installed the public key in the Raspberry Pi user's authorized keys file; the private key remains on the workstation.
- Verified a successful remote shell connection using public-key authentication with password authentication disabled in the client command.
- Server-side enforcement of key-only authentication is not yet verified. The existing authenticated session remains available for recovery during the configuration change.

Key material, fingerprints, usernames and internal addresses are omitted from this public log.

## December 22, 2026 — SSH hardening and client configuration

- Created a dedicated OpenSSH client alias to simplify administration.
- Diagnosed a client configuration issue where a text editor saved the configuration with a `.txt` extension. Renaming it to `config` corrected the username and key selection, and the user confirmed the alias worked.
- Configured server-side public-key authentication, disabled password and keyboard-interactive SSH authentication, and disabled direct root SSH login. Retained an existing session while checking the configuration and reloading SSH; the user confirmed the new connection worked.
- The user confirmed completion of the hardening workflow; exact final effective-configuration output was not supplied.
- Next: install Pi-hole, verify independent DNS resolution and blocking, then consider network-wide integration.

No credentials, private keys, fingerprints, or internal addresses are published.

## December 22, 2026 — Pi-hole installation

- Checked listening sockets with `sudo ss -tulpn` before deployment. SSH and multicast DNS (Avahi) were active; DNS and HTTP/HTTPS ports showed no apparent conflicts.
- Downloaded the official Pi-hole installer and ran it directly on Raspberry Pi OS without a container.
- The installation wizard reported successful completion and provided the IPv4 web administration endpoint.
- The existing DHCP reservation supplies Pi-hole with a stable address. Router-wide DNS has not yet been changed.
- Next: rotate the generated administrator credential, verify service status and installed versions, test DNS resolution and blocking from a client, and then integrate with the router.

The installation screenshot contained an initial admin credential and is not included. Exact upstream DNS settings and runtime validation remain to be confirmed.

## December 22, 2026 — Pi-hole initial validation and DNS troubleshooting

### Verified installation configuration

- Verified the installed Pi-hole Core, Web and FTL components and checked for updates. Exact deployed versions are maintained privately.
- Configured the wired network interface, upstream DNS filtering and a public blocklist. Checked logging and privacy settings locally.
- Verified the gravity database loaded the public blocklist successfully.
- Installer reported FTL service enabled on reboot, and a subsequent status check showed DNS port 53 listening on IPv4 and IPv6 TCP/UDP. The unprivileged status command produced configuration-file permission warnings, so privileged confirmation remains pending.

### Initial DNS tests

| Test | Result |
| --- | --- |
| `doubleclick.net` queried through Pi-hole | Blocked; returned `0.0.0.0` and `::` |
| `example.com` queried through Pi-hole | DNS REFUSED |
| `google.com` queried through Pi-hole | DNS REFUSED |

Blocking worked for the tested advertising domain, but ordinary DNS resolution failed. The root cause is not yet established. The next step is to compare direct Quad9 and alternative upstream queries, verify effective FTL configuration, and review relevant errors. Network-wide DNS integration is intentionally pending until normal resolution is validated.

The administrator credential was changed during setup; credential management is documented privately. No credentials, raw terminal transcripts, internal addresses, or DNS history are included in the public log.

### Direct upstream DNS comparison

| Resolver queried directly from the Raspberry Pi | Test domain | Result |
| --- | --- | --- |
| Quad9 primary (`9.9.9.9`) | `example.com` | IPv4 and IPv6 records returned |
| Quad9 secondary (`149.112.112.112`) | `example.com` | IPv4 and IPv6 records returned |
| Cloudflare (`1.1.1.1`) | `example.com` | IPv4 and IPv6 records returned |

The direct queries succeeded, whereas the earlier queries for ordinary domains through Pi-hole returned REFUSED. This makes a general loss of upstream DNS connectivity less likely and narrows troubleshooting to the Pi-hole forwarding path, its effective configuration, or query handling. This comparison does not yet establish the root cause. Next: inspect the effective upstream resolver and listening-mode configuration, verify FTL status with elevated privileges, and compare loopback and LAN DNS queries. Router-wide DNS integration remains pending until ordinary resolution and blocking are both verified.

### Root cause and corrective action

- A privileged status check verified that FTL was listening on TCP and UDP port 53 and that blocking was enabled.
- The effective listening mode was `LOCAL`, as expected for the wired LAN.
- Ordinary DNS queries were also refused over the loopback interface, ruling out a problem limited to the LAN-facing address.
- The effective upstream DNS array was empty (`[]`), despite the installation wizard reporting the selected Quad9 provider. This explains why FTL could block known advertising domains but could not resolve ordinary external domains.
- The corrective procedure was to configure both Quad9 resolvers using the FTL configuration CLI and restart the service:

  ```bash
  sudo pihole-FTL --config dns.upstreams '["9.9.9.9","149.112.112.112"]'
  sudo systemctl restart pihole-FTL
  ```

### Post-remediation verification

| DNS test from the Raspberry Pi via Pi-hole | Result |
| --- | --- |
| `example.com` | Passed; valid IPv4 and IPv6 records returned |
| `google.com` | Passed; valid IPv4 and IPv6 records returned |
| `doubleclick.net` | Passed; blocked with `0.0.0.0` and `::` |

The user supplied the successful DNS results following the corrective procedure. The final upstream array readback and restart output were not included. The resolution and blocking tests confirm the service now responds as intended from the server; independent LAN-client validation and router integration remain pending.

Reference: [Pi-hole FTL upstream DNS configuration](https://docs.pi-hole.net/ftldns/configfile/#upstreams).

### Independent LAN-client verification

From the Windows management workstation, explicitly queried the Raspberry Pi's DNS service using `nslookup` over the wired LAN.

| Test | Result |
| --- | --- |
| Resolve `google.com` through Pi-hole | Passed; valid IPv4 and IPv6 records returned |
| Resolve `doubleclick.net` through Pi-hole | Passed; returned blocking addresses `0.0.0.0` and `::` |

Both tests passed on a separate network device, confirming that Pi-hole can resolve allowed domains and block the tested advertising domain over the LAN. These were explicit DNS queries, not yet proof that DHCP clients use Pi-hole automatically. Next: advertise Pi-hole via the router's LAN DHCP configuration, renew a test client's DHCP lease, verify its default DNS server and query behavior, and check for DNS bypass before claiming network-wide filtering. Preserve a documented rollback path and plan for DNS resilience.

## December 22, 2026 — Main LAN DHCP DNS integration

- Confirmed the wired Raspberry Pi's DHCP reservation in the Flint 2 admin panel.
- Checked the router firmware locally and configured DHCP to advertise Pi-hole as the DNS server (user-confirmed). The router continues to provide DHCP and routing.
- Renewed the workstation's DHCP lease and verified that it received the intended DNS configuration.
- An attempted Windows DNS cache flush required elevated privileges; direct DNS lookup tests were used instead.

| Default client DNS test (no explicit resolver argument) | Result |
| --- | --- |
| Resolve `google.com` | Passed; Pi-hole identified as the DNS server and valid address records returned |
| Resolve `doubleclick.net` | Passed; Pi-hole identified as the DNS server and blocking addresses returned |

This validates automatic DNS assignment and filtering on the tested client. Additional client and resilience testing remains planned. The rollback procedure restores the prior DHCP DNS settings and renews client leases. Deployment-specific network details are maintained privately.

Next: install Tailscale for secure remote administration while preserving the Pi's local DNS settings. Do not enable subnet routing, exit-node traffic, or tailnet-wide Pi-hole DNS without separate testing.

## December 22, 2026 — Tailscale node enrollment

- Began secure remote-access deployment on the headless Raspberry Pi using the official Tailscale installation workflow.
- The deployment procedure specified `sudo tailscale up --accept-dns=false` to preserve the server's local DNS configuration, rather than allow tailnet DNS settings to change the host's resolver configuration.
- The user confirmed successful access to the Tailscale admin console and that the Raspberry Pi is visible as an enrolled device. Exact installation version and runtime configuration output were not supplied.
- Next: enroll the Windows management workstation, verify the Raspberry Pi's Tailscale service and IP assignment, test the existing key-authenticated OpenSSH server over the private overlay, and recheck Pi-hole DNS operation. A console listing alone does not verify end-to-end remote access.
- The initial remote administration workflow requires no public port forwarding. Optional advanced connectivity features should be evaluated separately.

Tailnet identifiers, device IPs, authentication URLs, and credentials are not published.

### Tailscale workstation connection

- Following the Windows Tailscale enrollment and existing OpenSSH key connection instructions, the user confirmed that the workflow was complete. No command transcript was supplied for this test, so this milestone is user-confirmed rather than independently verified from terminal output.
- The management workstation connects to the Raspberry Pi via the private Tailscale overlay using the existing SSH key; no separate Tailscale SSH server is needed for this workflow.
- Next: perform additional remote-access tests and recheck DNS service health.

### Tailscale SSH validation

- A Windows PowerShell session connected successfully to the Raspberry Pi's Tailscale IPv4 address using the established Ed25519 SSH identity. The resulting Linux shell and login source address in the Tailscale address range confirm overlay connectivity.
- The supplied SSH transcript confirms private-overlay connectivity; details of the upstream connection and local network boundary are maintained privately.
- Additional remote-access validation across independent network connections remains planned.
- Next: verify Pi-hole and Tailscale service health together, check resource headroom and port availability, then deploy Uptime Kuma if the Raspberry Pi has sufficient capacity.

No Tailscale addresses, private keys, account details, or raw terminal transcripts are published.
