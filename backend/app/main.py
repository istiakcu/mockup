from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.composite import router as composite_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Planar compositing API for Projecraft V1. "
        "Backend rendering is the source of truth."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(composite_router)
