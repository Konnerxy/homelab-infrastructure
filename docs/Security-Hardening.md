# Homelab security hardening

**Milestone: December 26–27, 2026**

A defensive configuration review was completed as the homelab expanded to a second Linux server and a self-hosted portfolio. The focus was reducing unnecessary exposure, applying least privilege, and documenting checks rather than assuming that a configuration is safe.

## Work completed

- Reviewed effective host authentication settings and verified key-based SSH administration.
- Enabled host firewalls with deny-by-default inbound policy and tested required services afterward.
- Reviewed router access controls and kept routine management on a private remote-access overlay.
- Restricted overlay access, enabled device approval, and enabled multifactor authentication for the associated identity account.
- Configured unattended system updates and reviewed host service inventories.
- Audited container privileges, mounts, networking, resource limits, and administrative interfaces.
- Reduced unnecessary Docker API access for monitoring, and validated that monitoring continued to function.
- Reviewed container images with a vulnerability scanner, applied available remediation, and retested services. Selected a smaller image after checking that the omitted optional features were not needed.

## Validation

| Area | Evidence |
| --- | --- |
| SSH and host firewall | Effective settings and successful authorized connectivity tests |
| Private administration | User-confirmed normal remote access |
| Automated updates | Configuration readback |
| Containers | Runtime privilege, mount and network checks |
| Image security | Scanner results and update verification |

One important lesson was that a port listed in container image metadata is not necessarily a published host port. Runtime binding inspection is a better way to establish actual exposure.

A vulnerability scan is not a guarantee of security. Third-party findings without available fixes remained at the time of review; their details and remediation tracking are retained privately. Continue to review upstream updates and repeat scans after changes.

## Follow-up

Independent external testing, periodic access reviews, patch maintenance, and eventual backup and restoration testing remain important. This public record intentionally omits live rules, connection details, identifiers, credentials, deployed versions, and detailed scanner findings.
