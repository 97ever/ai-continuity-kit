# Decisions

## D-001 — Separate implementation and review
Date: 2026-12-12
Status: ACCEPTED
Decision: The builder can request independent verification but cannot approve its own work.
Reason: Author testing alone cannot establish independent acceptance.
Impact: Pin requests to a revision and require a separate evidence report.
Source: Project verification requirements

## D-002 — Portable implementation
Date: 2026-12-12
Status: PROPOSED
Decision: Use Python standard library commands with PowerShell and Bash entry points.
Reason: Share validation and file handling across shells.
Impact: Require Python locally.
Source: Implementation proposal

## D-003 — Distribute v1.0.0 under MIT
Date: 2026-12-12
Status: ACCEPTED
Decision: Publish the kit under MIT with Creative LD as maintainer.
Reason: Allow developers to use, adapt and redistribute the kit and templates.
Impact: Preserve the copyright and permission notices as required by LICENSE.
Source: Release authorization for v1.0.0
