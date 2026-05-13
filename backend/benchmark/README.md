# Backend Benchmark Tooling

This package contains the runnable local benchmark harness and supporting tools.

Run the synthetic harness from the backend directory:

```powershell
python run_benchmark.py
```

By default it calls the current FastAPI app locally via the `/api/composite`
route. A remote base URL may be provided with `--base-url`.
