# Projecraft V1 Scaffold

Production-oriented repository scaffold for a planar mockup compositing MVP.

## Principles

- Backend rendering is the source of truth.
- Frontend collects inputs, supports manual placement, and displays backend output.
- V1 is explicitly planar-only.
- `/api/analyze` and AI-assisted detection are out of scope for this scaffold.

## Repository Layout

```text
frontend/   Next.js editor shell and upload/preview scaffolding
backend/    FastAPI compositing API and rendering pipeline module boundaries
benchmark/  Synthetic and real-world benchmark structure
docs/       Product, API, benchmark, and rubric documentation
```

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

PowerShell note: if `npm` is blocked by execution policy, use `npm.cmd` instead.

The frontend expects the backend at `http://127.0.0.1:8000` by default.

## Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Swagger docs are exposed at:

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/redoc`

## Benchmark Run

```bash
cd backend
.\.venv\Scripts\python run_benchmark.py
```

Outputs are written under `benchmark/results/synthetic/`, including:

- per-case blend outputs
- parameter sweep outputs
- diagnostic intermediates
- machine-readable metrics
- comparison sheets
- an HTML report

## Current State

- `/api/composite` runs the real V1 planar compositing pipeline end to end.
- Backend processing uses a single internal convention: normalized `RGB/RGBA float32` arrays in the inclusive `[0, 1]` range.
- `return_intermediates=false` returns a binary `image/png` response.
- `return_intermediates=true` returns a JSON diagnostic payload containing the final PNG and intermediate artifacts as data URLs.

## Next Implementation Step

Populate the benchmark corpus and tune the rendering stages against commercial
believability review.
