# Privacy-conscious public homelab metrics

**Milestone: December 27, 2026**

Extended the existing private touchscreen monitoring system with a separate publishing workflow for the portfolio. The public site consumes a sanitized status document rather than connecting to the management network or exposing the monitoring dashboards.

```mermaid
flowchart LR
    Collection[Private collection] --> Summary[Sanitized summary]
    Summary --> Relay[Validated relay]
    Relay --> Receiver[Website status document]
    Receiver --> Public[Public portfolio]
```

## Design choices

- Use separate, restricted, authenticated identities for the publishing workflow and validate peer identity before trusting connections.
- Validate the data schema at each boundary and publish a complete status document atomically.
- Collect observations locally and publish delayed, rounded hardware averages and aggregate trends.
- Use generic labels for selected availability checks. Exclude administrative monitors and workstation telemetry from public data.
- Keep credentials, raw monitoring records, identifying details, and detailed configuration private.
- Retain private monitoring as the primary operational source. Public availability history is derived from newly collected samples; it does not import earlier monitoring history or represent an independent service-level measurement.

## Validation

| Milestone | Status |
| --- | --- |
| Dedicated restricted publishing identities | Configured |
| Peer identity verification | Passed |
| Both publishing connections | Verified; invalid input rejected as intended |
| Private monitoring data retrieval | Verified |
| Periodic collector and timer | User-confirmed working |
| First public status document and graphs | Pending observation |
| Long-running operation and missing-data behavior | Pending follow-up |

A local-only monitoring service initially rejected requests to its former address. Correcting the local collector's configuration restored monitoring without reopening unnecessary network access.

This public record documents the design goals and verified milestones, not live service identifiers, credentials, addresses, or deployment configuration.
