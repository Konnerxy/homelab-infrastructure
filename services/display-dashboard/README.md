# Homelab display dashboard

A native, low-overhead Python/Pygame dashboard designed for an 800 × 480 touchscreen on a Raspberry Pi. It scales the logical canvas for other display sizes, displays live host metrics, and obtains monitor status from Uptime Kuma's authenticated Prometheus endpoint. The display uses a lightweight native graphics application; a minimal X11 session is the verified approach on the target display. No full desktop environment or browser is needed.

## Status

The hardware-stat collection and Prometheus parser self-tests pass. The user confirmed that the demo rendered successfully on the physical touchscreen through a minimal X11 session. The user subsequently confirmed live Uptime Kuma monitor readings on the physical dashboard. Extended resource observation remains pending. The Workstation tab supports schema-validated Windows telemetry received over SSH. Live rendering on the target touchscreen remains to be confirmed; demo mode does not display simulated workstation metrics.

## First display test

Install the system packages on Debian-based Raspberry Pi OS:

```bash
sudo apt update
sudo apt install --no-install-recommends python3-pygame fonts-dejavu-core
```

From this directory:

```bash
python3 dashboard.py --self-test
SDL_VIDEODRIVER=kmsdrm python3 dashboard.py --demo
```

Demo service readings are explicitly labeled; host resource readings are live. Press Escape or Q on the attached keyboard, or Ctrl+C in the launching SSH session, to exit. Do not force a browser or desktop installation if KMSDRM fails; check the available DRM connectors and device permissions first. A desktop can also run the dashboard with `python3 dashboard.py --demo --windowed`.

## Verified X11 fallback

The initial direct KMSDRM attempt reported an EGL initialization error. Missing Mesa EGL and DRI libraries were installed; the next launch no longer reported that initialization error but produced a black display. The console was recovered without rebooting, and a minimal X11 session successfully displayed the demo (user-confirmed).

Install the graphics dependencies and minimal X server (no desktop environment):

```bash
sudo apt install --no-install-recommends libegl1 libegl-mesa0 libgl1-mesa-dri libgles2
sudo apt install --no-install-recommends xserver-xorg-core xserver-xorg-input-libinput xinit xauth fontconfig
```

From the dashboard directory in a logged-in **physical console** session:

```bash
bash start-dashboard.sh --demo
```

Press Escape to exit the dashboard. Inspect memory headroom before enabling automatic startup.

## Connect real monitor data

Create a metrics API key in Uptime Kuma's settings. The API key is sensitive; creating the first key disables the older username/password authentication for the metrics endpoint. Put your local endpoint and key into an untracked `config.json` file in this directory, using the following shape:

```json
{
  "kuma_metrics_url": "http://YOUR_KUMA_HOST:3001/metrics",
  "kuma_api_key": "YOUR_PRIVATE_METRICS_KEY"
}
```

Restrict file permissions to the dashboard user's account (`chmod 600 config.json`). Never commit the actual file. Use the host address at which Kuma is listening. Prefer loopback when both services are on the same host and the endpoint is available there. For requests crossing a network, use a trusted HTTPS endpoint or an encrypted tunnel; HTTP Basic credentials are not encrypted by plain HTTP. Never expose the metrics endpoint or management interface directly to the public internet. The dashboard polls the endpoint every 30 seconds, does not expose an HTTP server of its own, and explicitly marks failed or stale monitor readings. The display refreshes at four frames per second to reduce unnecessary rendering overhead.

Run `bash start-dashboard.sh` from the physical console when ready. The user confirmed live monitor status on the actual screen. An invalid JSON configuration initially prevented launch; regenerating it with Python's JSON serializer resolved the problem without revealing the key.

## Automatic startup (reboot verified)

The included systemd template starts the unprivileged dashboard user and an X11 session on a dedicated virtual console (TTY 7), preserving normal login consoles and SSH.

Install the template on the target host and manually start it before enabling boot startup. Replace the instance placeholder with the local dashboard username:

```bash
sudo install -m 0644 homelab-dashboard@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start homelab-dashboard@USERNAME.service
sudo systemctl status homelab-dashboard@USERNAME.service --no-pager
```

Exit any manually launched X11 session first. The manual service start was terminal-verified as active, and the user subsequently confirmed that the dashboard appeared automatically after a reboot. The systemd service can be enabled at boot after the manual test.

```bash
sudo systemctl enable homelab-dashboard@USERNAME.service
systemctl is-enabled homelab-dashboard@USERNAME.service
```

If necessary, stop or disable this dashboard service independently of the other infrastructure services and switch back to a normal console. Long-duration resource observation and workstation deployment verification remain planned.

Reference: [Uptime Kuma Prometheus integration](https://github.com/louislam/uptime-kuma/wiki/Prometheus-Integration) and [metrics API keys](https://github.com/louislam/uptime-kuma/wiki/Prometheus-API-Keys).

## Post-deployment health snapshot

After automatic dashboard startup was verified following a reboot, the host and container were checked with `free -h`, `docker stats --no-stream` and `systemctl is-active`.

| Measurement | Observed |
| --- | --- |
| Host RAM available | 457 MiB of 904 MiB (50.6%) |
| Swap used | 36 KiB |
| Uptime Kuma memory | 132.6 MiB of 384 MiB limit (34.54%) |
| Uptime Kuma CPU | 5.58% |
| Pi-hole, Tailscale, Docker, dashboard service | All active |

Available memory includes reclaimable cache and is more informative than immediately free memory alone. These results show no obvious memory pressure at the time of the check; they are a point-in-time snapshot, not a sustained load benchmark. Observe resource usage over time before adding more demanding workloads.

## Workstation telemetry (interactive test)

On a Windows workstation with PowerShell 7, the collector uses CIM and, when
available, NVIDIA's command-line utility. It reports processor utilization,
physical memory, GPU utilization/temperature/VRAM, volume space, and uptime.
The receiver stores a single validated sample atomically at
`~/.local/state/homelab/workstation.json` under the dashboard user's account.
The sample is not part of the repository. The reader checks for malformed,
oversized, future-dated, and expired samples; it marks samples older than 90
seconds as stale and hides stale values. Up to three lettered volumes are shown.

From a local Windows checkout, test the collector without sending anything:

```powershell
cd services/display-dashboard
pwsh -NoProfile -File .\collect-workstation.ps1
```

After both hosts have the updated checkout and the dashboard self-test passes,
send one sample using an existing verified OpenSSH client alias:

```powershell
pwsh -NoProfile -File .\collect-workstation.ps1 -SshTarget YOUR_SSH_ALIAS
```

For an interactive demonstration, repeat every 30 seconds:

```powershell
pwsh -NoProfile -File .\collect-workstation.ps1 -SshTarget YOUR_SSH_ALIAS -IntervalSeconds 30
```

Stop with Ctrl+C. Use only a trusted existing SSH connection; do not expose
a new network port, disable host verification, or add an unrestricted
management key to unattended tasks. A restricted telemetry identity is
recommended before enabling scheduled/background collection. No CPU
temperature is reported because the standard Windows collector has no
reliable CPU temperature sensor interface across hardware. The script and
receiver are intended for Windows-to-Pi testing; unattended startup,
end-to-end responsiveness and actual resource impact remain to be validated.

## Dual-Linux-host overview (live deployment verified)

The Overview now shows compact Raspberry Pi and HP ProDesk resource cards alongside
the existing authenticated Uptime Kuma monitor list. The Pi reads its own CPU,
memory, root filesystem, uptime, and available temperature sensor. A read-only
Linux collector on the ProDesk returns equivalent measurements over a dedicated
SSH connection every 10 seconds. The UI labels absent/failed/stale remote data
rather than substituting simulated readings. The Workstation tab is retained.
No Beszel or Portainer admin credentials are needed, and no new listening port
is created. The existing Kuma API key and local configuration are unchanged.

The collector and schema validation self-tests pass, and desktop-sized
800 × 480 development rendering was inspected with dummy SDL and test data.
On 2026-12-26, the collector returned valid live resource data on the ProDesk,
its restricted SSH key successfully returned a sample when tested from the Pi,
and the user confirmed both server cards display live statistics on the physical
dashboard. The repository self-test also passed on the Pi after the update.
A complete post-upgrade reboot/auto-start check, screenshots of the physical
layout, sustained resource observation, and alert delivery remain to be verified.

### Install the read-only collector on the monitored Linux server

Use a checked-out copy of this repository on that host, or transfer the
verified source file from the dashboard checkout. From `services/display-dashboard`:

```bash
sudo install -D -o root -g root -m 0755 server_metrics.py /usr/local/lib/homelab/server_metrics.py
python3 /usr/local/lib/homelab/server_metrics.py
```

Keep the installed collector and directory root-owned. It only reads OS
statistics and does not need root to run. The example uses the existing account
with an SSH forced command; a dedicated unprivileged telemetry account is also
appropriate. Do not give an unattended key interactive shell access.

### Create a dedicated SSH identity on the Pi

On the Pi, as the dashboard user:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/homelab-prodesk-metrics -N "" -C "homelab-pi-metrics"
cat ~/.ssh/homelab-prodesk-metrics.pub
```

Do not overwrite an existing key. The no-passphrase key is for unattended
polling only and must stay private and restricted. Transfer only the public
key to the monitored server through an already trusted administrative session.
Append it as a single new line to the monitored account's
`~/.ssh/authorized_keys` with these OpenSSH options (substitute the *entire*
public key on the same line):

```text
restrict,command="/usr/bin/python3 /usr/local/lib/homelab/server_metrics.py" ssh-ed25519 YOUR_PUBLIC_KEY homelab-pi-metrics
```

Preserve existing keys and file ownership; set `chmod 700 ~/.ssh` and
`chmod 600 ~/.ssh/authorized_keys`. An optional `from="PI_LAN_ADDRESS"`
restriction can further limit the key if the Pi has a reserved LAN address.
The forced command ignores the client's requested command, and `restrict`
disables interactive PTY, forwarding, and other SSH facilities for this key.
Do not forward SSH through the router or grant the key any sudo privileges.

From the Pi, verify the destination host fingerprint against the one printed
directly on the monitored machine before trusting it. Test one sample:

```bash
ssh -T -i ~/.ssh/homelab-prodesk-metrics -o IdentitiesOnly=yes USER@SERVER_LAN_ADDRESS metrics
```

Expected: one JSON record and then disconnect. Do not use host-key
verification bypass options.

### Enable the remote resource card

Edit the Pi's existing, ignored `config.json` (not a new file that overwrites
the Kuma settings). Add the following two properties to the existing JSON
object, retaining all current properties and proper commas:

```json
{
  "server_ssh_target": "USER@SERVER_LAN_ADDRESS",
  "server_ssh_key": "~/.ssh/homelab-prodesk-metrics"
}
```

The above snippet shows only the new properties, not a replacement
configuration. Keep file mode 0600. Never commit addresses, keys, or API
credentials. Run the self-test and restart the installed dashboard service:

```bash
python3 dashboard.py --self-test
sudo systemctl restart homelab-dashboard@USERNAME.service
sudo systemctl status homelab-dashboard@USERNAME.service --no-pager
```

Confirm that the ProDesk card switches to LIVE and shows sensible measurements,
that the Pi and Kuma values remain visible, and that the Workstation tab
remains available. A failed SSH connection should make the remote card unavailable, not show false
values. On failure, check the dedicated SSH connection manually. Restore the prior
checkout and restart the service if the display itself fails.

