# Decisions

## D-001 — Separate implementation and review
Date: 2026-12-12
Status: ACCEPTED
Decision: The builder can request independent verification but cannot approve its own work.
Reason: Author testing alone cannot establish independent acceptance.
Impact: Pin requests to a revision and require a separate evidence report.
Source: Owner's candidate requirements

## D-002 — Portable implementation
Date: 2026-12-12
Status: PROPOSED
Decision: Use Python standard library commands with PowerShell and Bash entry points.
Reason: Share validation and file handling across shells.
Impact: Require Python locally.
Source: Implementation proposal
