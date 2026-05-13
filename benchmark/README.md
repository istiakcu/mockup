# Benchmark Layout

Two benchmark tiers are reserved in this scaffold:

- `synthetic/` for deterministic regression cases
- `realworld/` for commercial believability evaluation

Each real-world case should eventually contain:

- `surface.jpg`
- `artwork.png`
- `expected.json`
- `review.json`
- `notes.md`

Unsupported cases should remain in the corpus and be marked in metadata rather
than deleted.
