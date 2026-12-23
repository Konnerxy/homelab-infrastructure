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
