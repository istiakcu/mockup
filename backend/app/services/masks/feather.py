from __future__ import annotations

import cv2
import numpy as np


def build_polygon_mask(
    polygon: np.ndarray, output_size: tuple[int, int]
) -> np.ndarray:
    """Create a hard polygon mask for a validated planar quad."""

    width, height = output_size
    mask = np.zeros((height, width), dtype=np.float32)
    points = np.round(np.asarray(polygon, dtype=np.float32)).astype(np.int32)
    cv2.fillConvexPoly(mask, points, 1.0)
    return mask


def feather_mask(mask: np.ndarray, radius: int) -> np.ndarray:
    """Apply Gaussian edge feathering while preserving a solid interior."""

    if radius <= 0:
        return np.clip(mask.astype(np.float32), 0.0, 1.0)

    kernel_size = (radius * 2) + 1
    blurred = cv2.GaussianBlur(mask.astype(np.float32), (kernel_size, kernel_size), 0.0)

    peak = float(blurred.max())
    if peak > 0.0:
        blurred = blurred / peak

    return np.clip(blurred, 0.0, 1.0)
