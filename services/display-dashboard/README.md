# Homelab display dashboard

A native, low-overhead Python/Pygame dashboard designed for an 800 × 480 touchscreen on a Raspberry Pi. It scales the logical canvas for other display sizes, displays live host metrics, and obtains monitor status from Uptime Kuma's authenticated Prometheus endpoint. No web browser or full desktop environment is required when the SDL KMSDRM video backend is available.

## Status

The hardware-stat collection and Prometheus parser self-tests pass. Rendering and resource usage on the target Pi have not yet been validated. The Workstation tab is a placeholder for a future PC collector; it does not display simulated workstation metrics.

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

## Connect real monitor data

Create a metrics API key in Uptime Kuma's settings. The API key is sensitive; creating the first key disables the older username/password authentication for the metrics endpoint. Put your local endpoint and key into an untracked `config.json` file in this directory, using the following shape:

```json
{
  "kuma_metrics_url": "http://YOUR_KUMA_HOST:3001/metrics",
  "kuma_api_key": "YOUR_PRIVATE_METRICS_KEY"
}
```

Restrict file permissions to the dashboard user's account (`chmod 600 config.json`). Never commit the actual file. Use the host address at which Kuma is listening. Prefer loopback when both services are on the same host and the endpoint is available there. For requests crossing a network, use a trusted HTTPS endpoint or an encrypted tunnel; HTTP Basic credentials are not encrypted by plain HTTP. Never expose the metrics endpoint or management interface directly to the public internet. The dashboard polls the endpoint every 30 seconds, does not expose an HTTP server of its own, and explicitly marks failed or stale monitor readings. The display refreshes at four frames per second to reduce unnecessary rendering overhead.

Run `SDL_VIDEODRIVER=kmsdrm python3 dashboard.py` when ready. Automatic boot launch and PC telemetry will be configured after a successful manual display test.

Reference: [Uptime Kuma Prometheus integration](https://github.com/louislam/uptime-kuma/wiki/Prometheus-Integration) and [metrics API keys](https://github.com/louislam/uptime-kuma/wiki/Prometheus-API-Keys).
