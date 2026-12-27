# Self-hosted portfolio deployment

**Milestone: December 27, 2026**

Deployed a personal portfolio using a dedicated Ubuntu Server virtual machine on the homelab's virtualization host. The objective was to learn application hosting and network isolation without giving the public application administrative access to the underlying lab.

## Architecture

```mermaid
flowchart LR
    Visitor[Public visitor] --> Edge[HTTPS edge]
    Edge --> Guest[Isolated website VM]
    Guest --> Site[Static portfolio]
    Guest --> Contact[Contact feature]
    Guest --> Analytics[Privacy-conscious analytics]
```

This is a conceptual service diagram, not a live network map.

## Implementation

- Verified hardware virtualization support, provisioned a separate Linux guest using KVM/libvirt, and validated its isolation from selected private resources.
- Deployed the web application and supporting services using Docker Compose.
- Configured restricted container privileges, read-only application data, resource limits, and separated credential storage.
- Published the portfolio over an outbound reverse tunnel without adding inbound web port forwarding on the home router.
- Configured DNS and HTTPS and checked the public response's security headers.
- Retained consent-based visitor analytics and a dedicated contact feature while keeping administrative interfaces private.

## Validation

| Check | Result |
| --- | --- |
| Virtualization and guest provisioning | Passed |
| Guest connectivity and sampled isolation checks | Passed |
| Production application/security suite before launch | 122 of 122 checks passed |
| Container health and credential permission checks | Passed |
| Public HTTPS response | HTTP 200 observed |
| Public security headers | Observed |
| Normal browser access | User-confirmed |

The automated suite tests intended pages, denial of private resources, malformed contact requests, throttling, analytics privacy signals, routing, and container properties. It is not an independent penetration test.

## Troubleshooting lessons

- Test actual container port mappings rather than interpreting display metadata as public exposure.
- Clear a test's temporary rate-limit state before repeating the suite; do not weaken protections to obtain a passing result.
- Compare public and local DNS resolution and separate DNS failures from application connectivity problems. An explicit test resolution proved that the HTTPS site was working, and changing the filtered upstream resolver restored normal browsing.

## Privacy policy maintenance — December 27, 2026

- Reviewed and staged the updated privacy policy, clarifying analytics consent, browser privacy signals, aggregate data retention, contact-message handling, and third-party processing.
- The user confirmed configuring a one-year analytics retention period. The updated policy documents aggregate statistics rather than individual pageview records.
- Chose a static-page-only rollout: back up the previous page, replace the policy HTML, preserve the existing favicon reference, and refresh the affected cache entry if necessary. No container rebuild, credential change, or network reconfiguration is required for this text-only update.
- Deployment was acknowledged by the user; a fresh public response and actual retention behavior were not independently verified. Publishing policy text does not implement or validate backend retention controls.

## Follow-up

Verify the alternate-hostname redirect, real contact delivery, consent-based analytics, independent external security checks, and sustained monitoring. Continue dependency maintenance and plan backup/restoration testing. See the [security review](Security-Hardening.md) and [public metrics milestone](Public-Metrics.md).

Private network details, account data, credentials, exact versions, and operational logs are excluded.
