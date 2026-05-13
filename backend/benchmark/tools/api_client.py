from __future__ import annotations

import base64
from dataclasses import dataclass
from io import BytesIO
import json
from time import perf_counter

import cv2
import httpx
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.composite import BlendMode


def _encode_rgba_png(image_rgba: np.ndarray) -> bytes:
    bgra = cv2.cvtColor(
        np.clip(np.round(image_rgba * 255.0), 0, 255).astype(np.uint8),
        cv2.COLOR_RGBA2BGRA,
    )
    success, buffer = cv2.imencode(".png", bgra)
    if not success:
        raise RuntimeError("Failed to encode benchmark asset to PNG.")
    return buffer.tobytes()


def _decode_png_bytes(payload: bytes) -> np.ndarray:
    decoded = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if decoded is None:
        raise RuntimeError("Failed to decode PNG response from compositor API.")

    if decoded.ndim == 2:
        rgba = cv2.cvtColor(decoded, cv2.COLOR_GRAY2RGBA)
    elif decoded.shape[2] == 4:
        rgba = cv2.cvtColor(decoded, cv2.COLOR_BGRA2RGBA)
    else:
        rgba = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGBA)

    return rgba.astype(np.float32) / 255.0


def _decode_data_url(data_url: str) -> np.ndarray:
    _, encoded = data_url.split(",", 1)
    return _decode_png_bytes(base64.b64decode(encoded))


@dataclass(slots=True)
class CompositeInvocation:
    surface_rgba: np.ndarray
    artwork_rgba: np.ndarray
    quad: list[list[float]]
    blend_mode: BlendMode
    opacity: float
    brightness: float
    contrast: float
    shadow_strength: float
    texture_strength: float
    feather_radius: int
    return_intermediates: bool


@dataclass(slots=True)
class CompositeInvocationResult:
    output_rgba: np.ndarray
    runtime_ms: float
    status_code: int
    diagnostics: dict[str, np.ndarray] | None = None
    error_payload: dict | None = None


class CompositeApiClient:
    """Invoke the compositor API either locally or through a remote base URL."""

    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = base_url
        self._local_client = TestClient(app) if base_url is None else None

    def invoke(self, invocation: CompositeInvocation) -> CompositeInvocationResult:
        files = {
            "surface_image": (
                "surface.png",
                BytesIO(_encode_rgba_png(invocation.surface_rgba)),
                "image/png",
            ),
            "artwork_image": (
                "artwork.png",
                BytesIO(_encode_rgba_png(invocation.artwork_rgba)),
                "image/png",
            ),
        }
        data = {
            "quad": json.dumps(invocation.quad),
            "blend_mode": invocation.blend_mode.value,
            "opacity": str(invocation.opacity),
            "brightness": str(invocation.brightness),
            "contrast": str(invocation.contrast),
            "shadow_strength": str(invocation.shadow_strength),
            "texture_strength": str(invocation.texture_strength),
            "feather_radius": str(invocation.feather_radius),
            "return_intermediates": str(invocation.return_intermediates).lower(),
        }

        started = perf_counter()
        if self._base_url is None:
            response = self._local_client.post("/api/composite", files=files, data=data)  # type: ignore[union-attr]
        else:
            with httpx.Client(base_url=self._base_url, timeout=30.0) as client:
                response = client.post("/api/composite", files=files, data=data)
        runtime_ms = (perf_counter() - started) * 1000.0

        if response.status_code != 200:
            return CompositeInvocationResult(
                output_rgba=np.zeros_like(invocation.surface_rgba),
                runtime_ms=runtime_ms,
                status_code=response.status_code,
                error_payload=response.json(),
            )

        content_type = response.headers.get("content-type", "")
        if content_type.startswith("image/png"):
            return CompositeInvocationResult(
                output_rgba=_decode_png_bytes(response.content),
                runtime_ms=runtime_ms,
                status_code=response.status_code,
            )

        payload = response.json()
        diagnostics = {
            "warped_artwork": _decode_data_url(payload["intermediates"]["warped_artwork"]),
            "mask": _decode_data_url(payload["intermediates"]["mask"]),
            "luminance_map": _decode_data_url(payload["intermediates"]["luminance_map"]),
            "texture_map": _decode_data_url(payload["intermediates"]["texture_map"]),
        }

        return CompositeInvocationResult(
            output_rgba=_decode_data_url(payload["image"]),
            runtime_ms=runtime_ms,
            status_code=response.status_code,
            diagnostics=diagnostics,
        )
