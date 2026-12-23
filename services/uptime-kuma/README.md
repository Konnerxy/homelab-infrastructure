# Uptime Kuma deployment notes

## Capacity and configuration

- Containerization is used for the monitoring application, with a local persistent volume for application data.
- The host has limited physical memory; the Compose configuration requests a 384 MiB memory ceiling.
- The five initial monitors were confirmed healthy before the resource-control repair.

## Troubleshooting memory accounting

Docker initially reported zero memory usage and zero memory limit, with an explicit warning that the memory controller was unavailable. The configured limit was discarded during container creation.

The Raspberry Pi OS kernel command line was updated to enable the memory controller (`cgroup_enable=memory`), with the original configuration backed up before reboot. After reboot, `memory` appeared in the cgroup v2 controller list. The monitoring container was then recreated using Compose without deleting its persistent volume.

| Verification | Result |
| --- | --- |
| Memory cgroup available | Passed |
| Container startup | Passed |
| Reported container memory limit | 384 MiB |
| Initial container memory usage | 17.29 MiB (startup snapshot only) |

The startup measurement is not a steady-state memory benchmark. Verify service health and observe resource use after initialization. Alert delivery and an independent monitoring host are still future tasks.

For reproducibility, use the [Compose template](compose.yaml) and keep deployment-specific environment values out of version control.
