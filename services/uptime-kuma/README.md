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

The startup measurement is not a steady-state memory benchmark.

## Post-reboot health and resource check

A subsequent check approximately one minute after container recreation verified the monitoring container was healthy, and the DNS, remote-access, and container-runtime services were active.

| Metric | Observed value |
| --- | --- |
| Container memory usage | 112 MiB / 384 MiB (29.17%) |
| Container CPU usage | 0.34% |
| Available host memory | 557 MiB / 904 MiB |
| Swap usage | 0 B |

This is a point-in-time measurement, not a long-duration load test. The monitoring dashboard and individual monitor states should be checked after service restarts. Independent monitoring remains a future improvement.

For reproducibility, use the [Compose template](compose.yaml) and keep deployment-specific environment values out of version control.

## Alert delivery

- Configured Discord notifications in Uptime Kuma and confirmed the setup/test workflow succeeded (user-confirmed; no raw notification transcript supplied).
- The webhook credential and notification destination are kept private and are not stored in this repository.
- The user confirmed the subsequent controlled alert test worked. Exact notification timestamps and messages were not supplied. The test procedure used a disposable service rather than interrupting critical DNS or remote administration services.
