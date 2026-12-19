# Architecture and decision records / Arquitetura e decisões

## Business case / Caso empresarial

An IT support team needs to show that a backup can actually be restored before a planned upgrade. RestoreProof demonstrates a file-level recovery drill on synthetic configuration and records. It cannot make a business continuity claim on production data; no customer interviews or commercial adoption were conducted.

## Requirements

- Copy files to a new directory, separating data and a manifest.
- Validate safe path names and reject links/reparse points, collision, special files, and relative traversal.
- SHA-256 each file with bounded buffers; re-read copied bytes.
- Compare declared and actual inventories, sizes, and digests.
- Refuse to restore a backup with missing, unexpected or changed files.
- Verify every restored file; expose structured output/exit code.
- Never overwrite, remove or rename a source or existing destination.

## ADR-001: standard library plus CLI
**Decision:** no framework or dependency, for an offline support-lab baseline. CLI JSON integrates naturally with shell scripts or CI.
**Alternative:** REST API and dashboard. Rejected for the first prototype: they add web authorization, network exposure and deployment complexity.

## ADR-002: content integrity manifest
Manifest version 1 lists canonical relative path, exact byte size and lowercase SHA-256. Backup layout is `data/` plus `manifest.json`. SHA-256 is chosen for a deterministic, streaming check; the manifest is not signed. Untrusted manifests are rejected unless structural checks pass, but authenticating their origin is a different problem.

## ADR-003: create-only output
Reject existing or nested destinations and require an existing destination parent. Use exclusive creation (`xb` / `x`); do not delete partial results on failure. This favors predictable operator behavior over convenience. There is no atomic transaction across all files.

## Metrics and measurement

- File count and exact copied bytes are functional checks.
- `elapsed_seconds` is measured with a monotonic timer during each backup/restore procedure, including re-verification. It is a local drill duration, **not** an RTO guarantee.
- A backup timestamp is recorded in UTC, but without a schedule, application-consistent snapshots, or change-capture data it is **not** a measured RPO.
- To benchmark, create synthetic datasets of different sizes, use new directories for each run, capture JSON, and record hardware and filesystem. Compare median and range over repeated runs; do not extrapolate to production.

## Roadmap / Backlog

1. Windows CI and clean Docker smoke tests.
2. Transaction staging with explicit recovery of partial copies.
3. Authenticated manifest signing with an independently stored trust anchor.
4. Preserve required filesystem metadata under a declared policy.
5. Incremental, encrypted and versioned backup storage.
6. Isolated restore drill with monitoring and an explicit RTO/RPO model.
7. Evaluate a true enterprise deployment against backup tools and security controls.

## Commercial hypothesis

Target: small IT teams and consultancies that need evidence of recovery testing. Potential offer: installation/configuration service and a reporting wrapper around established backup tooling. This lab is independent of vendors, but mature tools offer encryption, retention, immutable storage and backups of live databases. No revenue, market fit or cost savings have been measured. Current prototype requires no paid service, only local compute/storage. Test with fictional data, then conduct interviews and a controlled non-production proof of concept.
