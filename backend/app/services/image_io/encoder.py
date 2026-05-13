from __future__ import annotations

import base64

import cv2
import numpy as np

from app.utils.errors import InvalidImageError


def _normalize_for_encoding(image: np.ndarray) -> np.ndarray:
    if image.ndim != 3 or image.shape[2] not in {3, 4}:
        raise InvalidImageError(
            "Only RGB or RGBA images can be encoded to PNG."
        )

    if np.issubdtype(image.dtype, np.floating):
        return np.clip(np.round(image * 255.0), 0, 255).astype(np.uint8)

    if image.dtype == np.uint8:
        return image

    raise InvalidImageError(
        f"Unsupported image dtype for PNG encoding: {image.dtype!r}."
    )


def encode_png(image: np.ndarray) -> bytes:
    """Encode an RGB or RGBA image into PNG bytes."""

    normalized = _normalize_for_encoding(image)

    if normalized.shape[2] == 4:
        encoded_source = cv2.cvtColor(normalized, cv2.COLOR_RGBA2BGRA)
    else:
        encoded_source = cv2.cvtColor(normalized, cv2.COLOR_RGB2BGR)

    success, payload = cv2.imencode(".png", encoded_source)
    if not success:
        raise InvalidImageError("Failed to encode PNG output.")

    return payload.tobytes()


def encode_png_data_url(image: np.ndarray) -> str:
    """Encode an image as an inline data URL for diagnostic payloads."""

    payload = encode_png(image)
    encoded = base64.b64encode(payload).decode("ascii")
    return f"data:image/png;base64,{encoded}"
