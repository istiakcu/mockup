from __future__ import annotations

import json
from io import BytesIO

import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _png_bytes_from_rgba(image: np.ndarray) -> bytes:
    bgra = cv2.cvtColor(image, cv2.COLOR_RGBA2BGRA)
    success, buffer = cv2.imencode(".png", bgra)
    assert success
    return buffer.tobytes()


def test_healthcheck() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_composite_endpoint_returns_png() -> None:
    surface = np.full((80, 120, 4), 255, dtype=np.uint8)
    artwork = np.zeros((32, 32, 4), dtype=np.uint8)
    artwork[:, :, 0] = 255
    artwork[:, :, 3] = 255

    response = client.post(
        "/api/composite",
        files={
            "surface_image": ("surface.png", BytesIO(_png_bytes_from_rgba(surface)), "image/png"),
            "artwork_image": ("artwork.png", BytesIO(_png_bytes_from_rgba(artwork)), "image/png"),
        },
        data={
            "quad": json.dumps([[20, 20], [100, 20], [100, 60], [20, 60]]),
            "blend_mode": "multiply",
            "opacity": "0.9",
            "brightness": "0.0",
            "contrast": "1.0",
            "shadow_strength": "0.8",
            "texture_strength": "0.35",
            "feather_radius": "4",
            "return_intermediates": "false",
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"

    decoded = cv2.imdecode(np.frombuffer(response.content, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    assert decoded is not None
    assert decoded.shape[0] == 80
    assert decoded.shape[1] == 120


def test_composite_endpoint_returns_diagnostics_when_requested() -> None:
    surface = np.full((64, 64, 4), 255, dtype=np.uint8)
    artwork = np.zeros((24, 24, 4), dtype=np.uint8)
    artwork[:, :, 1] = 255
    artwork[:, :, 3] = 255

    response = client.post(
        "/api/composite",
        files={
            "surface_image": ("surface.png", BytesIO(_png_bytes_from_rgba(surface)), "image/png"),
            "artwork_image": ("artwork.png", BytesIO(_png_bytes_from_rgba(artwork)), "image/png"),
        },
        data={
            "quad": json.dumps([[10, 10], [54, 10], [54, 54], [10, 54]]),
            "blend_mode": "screen",
            "opacity": "1.0",
            "brightness": "0.0",
            "contrast": "1.0",
            "shadow_strength": "0.5",
            "texture_strength": "0.2",
            "feather_radius": "3",
            "return_intermediates": "true",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["image"].startswith("data:image/png;base64,")
    assert payload["intermediates"]["warped_artwork"].startswith("data:image/png;base64,")
    assert payload["intermediates"]["mask"].startswith("data:image/png;base64,")
    assert payload["metadata"]["planar_only"] is True


def test_composite_endpoint_rejects_invalid_quad() -> None:
    surface = np.full((64, 64, 4), 255, dtype=np.uint8)
    artwork = np.full((24, 24, 4), 255, dtype=np.uint8)

    response = client.post(
        "/api/composite",
        files={
            "surface_image": ("surface.png", BytesIO(_png_bytes_from_rgba(surface)), "image/png"),
            "artwork_image": ("artwork.png", BytesIO(_png_bytes_from_rgba(artwork)), "image/png"),
        },
        data={
            "quad": json.dumps([[10, 10], [54, 54], [54, 10], [10, 54]]),
            "blend_mode": "multiply",
            "opacity": "1.0",
            "brightness": "0.0",
            "contrast": "1.0",
            "shadow_strength": "0.5",
            "texture_strength": "0.2",
            "feather_radius": "3",
            "return_intermediates": "false",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "invalid_quad"
