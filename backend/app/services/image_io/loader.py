from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from fastapi import UploadFile

from app.utils.errors import InvalidImageError, UnsupportedImageError

SUPPORTED_CONTENT_TYPES = {"image/png", "image/jpeg", "image/jpg"}
SUPPORTED_SUFFIXES = {".png", ".jpg", ".jpeg"}


def _validate_declared_image_type(upload: UploadFile) -> None:
    content_type = (upload.content_type or "").lower()
    suffix = Path(upload.filename or "").suffix.lower()

    if content_type and content_type != "application/octet-stream":
        if content_type not in SUPPORTED_CONTENT_TYPES:
            raise UnsupportedImageError(
                f"Unsupported image content type: {upload.content_type!r}. "
                "Only PNG and JPEG uploads are supported in V1."
            )

    if suffix and suffix not in SUPPORTED_SUFFIXES:
        raise UnsupportedImageError(
            f"Unsupported image extension: {suffix!r}. "
            "Only .png, .jpg, and .jpeg uploads are supported in V1."
        )


def _read_upload_bytes(upload: UploadFile) -> bytes:
    _validate_declared_image_type(upload)

    try:
        upload.file.seek(0)
        payload = upload.file.read()
    except OSError as exc:
        raise InvalidImageError("Failed to read the uploaded image stream.") from exc

    if not payload:
        raise InvalidImageError("Uploaded image is empty.")

    return payload


def _decode_upload(upload: UploadFile) -> np.ndarray:
    payload = _read_upload_bytes(upload)
    buffer = np.frombuffer(payload, dtype=np.uint8)
    decoded = cv2.imdecode(buffer, cv2.IMREAD_UNCHANGED)

    if decoded is None:
        raise InvalidImageError(
            "Uploaded image could not be decoded. Ensure the file is a valid PNG or JPEG."
        )

    if decoded.ndim == 2:
        return decoded

    if decoded.ndim == 3 and decoded.shape[2] in {3, 4}:
        return decoded

    raise InvalidImageError(
        f"Decoded image has unsupported channel layout: {decoded.shape!r}."
    )


def _to_float32(image: np.ndarray) -> np.ndarray:
    return image.astype(np.float32) / 255.0


def load_upload_as_rgb(upload: UploadFile) -> np.ndarray:
    """Decode an uploaded image into an RGB float32 array in [0, 1].

    Internal backend convention:
    - RGB or RGBA channel order only
    - float32 arrays only
    - normalized into the inclusive [0, 1] range
    """

    decoded = _decode_upload(upload)

    if decoded.ndim == 2:
        rgb = cv2.cvtColor(decoded, cv2.COLOR_GRAY2RGB)
    elif decoded.shape[2] == 4:
        rgb = cv2.cvtColor(decoded, cv2.COLOR_BGRA2RGB)
    else:
        rgb = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)

    return _to_float32(rgb)


def load_upload_as_rgba(upload: UploadFile) -> np.ndarray:
    """Decode an uploaded image into an RGBA float32 array in [0, 1]."""

    decoded = _decode_upload(upload)

    if decoded.ndim == 2:
        rgba = cv2.cvtColor(decoded, cv2.COLOR_GRAY2RGBA)
    elif decoded.shape[2] == 4:
        rgba = cv2.cvtColor(decoded, cv2.COLOR_BGRA2RGBA)
    else:
        rgba = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGBA)

    return _to_float32(rgba)
