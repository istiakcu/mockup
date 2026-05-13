# Benchmark Spec

## Goal

Benchmark commercial believability rather than strict photorealism.

## Tiers

### Tier 1: Synthetic

Deterministic regression cases used to catch implementation drift in:

- geometry
- masking
- luminance transfer
- texture transfer
- blend math

The synthetic harness should run procedurally generated cases through the real
`/api/composite` endpoint, compare blend modes, sweep key parameters, save
diagnostics, and emit machine-readable metrics and HTML reports.

### Tier 2: Real-world

Commercial evaluation cases grouped by:

- architecture
- consumer
- materials
- lighting
- perspective

## Per-case files

- `surface.jpg`
- `artwork.png`
- `expected.json`
- `review.json`
- `notes.md`

## Unsupported cases

Unsupported or future-target cases stay in the benchmark set and must be marked
explicitly instead of removed.

## Competitive baseline

The benchmark tree includes a fixed comparison structure for manually prepared
Photoshop references versus Projecraft outputs. Photoshop generation itself is
not automated by the repository.
