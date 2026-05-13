from __future__ import annotations

import cv2
import numpy as np

from app.utils.errors import InvalidQuadError


def _as_quad_array(destination_quad: np.ndarray) -> np.ndarray:
    quad = np.asarray(destination_quad, dtype=np.float32)
    if quad.shape != (4, 2):
        raise InvalidQuadError(
            "Quad must contain exactly four [x, y] points ordered TL -> TR -> BR -> BL."
        )
    if not np.isfinite(quad).all():
        raise InvalidQuadError("Quad contains non-finite coordinates.")
    return quad


def _ordered_tl_tr_br_bl(points: np.ndarray) -> np.ndarray:
    x_sorted = points[np.argsort(points[:, 0])]
    left = x_sorted[:2]
    right = x_sorted[2:]

    tl, bl = left[np.argsort(left[:, 1])]
    tr, br = right[np.argsort(right[:, 1])]

    return np.array([tl, tr, br, bl], dtype=np.float32)


def _orientation(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    return float((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def _edge_cross(a: np.ndarray, b: np.ndarray) -> float:
    return float((a[0] * b[1]) - (a[1] * b[0]))


def _segments_intersect(
    a1: np.ndarray, a2: np.ndarray, b1: np.ndarray, b2: np.ndarray
) -> bool:
    o1 = _orientation(a1, a2, b1)
    o2 = _orientation(a1, a2, b2)
    o3 = _orientation(b1, b2, a1)
    o4 = _orientation(b1, b2, a2)

    return (o1 * o2 < 0.0) and (o3 * o4 < 0.0)


def validate_destination_quad(
    destination_quad: np.ndarray, output_size: tuple[int, int]
) -> np.ndarray:
    """Validate a planar quad with explicit TL -> TR -> BR -> BL ordering."""

    quad = _as_quad_array(destination_quad)
    width, height = output_size

    if width <= 0 or height <= 0:
        raise InvalidQuadError("Output canvas size must be positive.")

    if np.any(quad[:, 0] < 0.0) or np.any(quad[:, 0] > width - 1):
        raise InvalidQuadError("Quad x-coordinates must stay within the surface bounds.")

    if np.any(quad[:, 1] < 0.0) or np.any(quad[:, 1] > height - 1):
        raise InvalidQuadError("Quad y-coordinates must stay within the surface bounds.")

    canonical = _ordered_tl_tr_br_bl(quad)
    if not np.allclose(quad, canonical, atol=1e-3):
        raise InvalidQuadError("Quad points must be ordered TL -> TR -> BR -> BL.")

    if _segments_intersect(quad[0], quad[1], quad[2], quad[3]) or _segments_intersect(
        quad[1], quad[2], quad[3], quad[0]
    ):
        raise InvalidQuadError("Quad edges self-intersect.")

    edges = np.roll(quad, -1, axis=0) - quad
    turns = []
    for index in range(4):
        cross = _edge_cross(edges[index], edges[(index + 1) % 4])
        if np.isclose(cross, 0.0, atol=1e-6):
            raise InvalidQuadError("Quad edges must not be collinear.")
        turns.append(cross)

    if not (all(value > 0.0 for value in turns) or all(value < 0.0 for value in turns)):
        raise InvalidQuadError("Quad must be convex.")

    area = 0.5 * abs(
        np.dot(quad[:, 0], np.roll(quad[:, 1], -1))
        - np.dot(quad[:, 1], np.roll(quad[:, 0], -1))
    )
    if area < 1.0:
        raise InvalidQuadError("Quad area is too small for stable perspective warping.")

    return quad


def warp_artwork_to_quad(
    artwork_rgba: np.ndarray,
    destination_quad: np.ndarray,
    output_size: tuple[int, int],
) -> tuple[np.ndarray, np.ndarray]:
    """Perspective-warp artwork onto a validated planar quadrilateral.

    `output_size` is expressed in OpenCV order: `(width, height)`.
    """

    if artwork_rgba.ndim != 3 or artwork_rgba.shape[2] != 4:
        raise InvalidQuadError("Artwork warp expects an RGBA image.")

    quad = validate_destination_quad(destination_quad, output_size)
    artwork_height, artwork_width = artwork_rgba.shape[:2]

    source_quad = np.array(
        [
            [0.0, 0.0],
            [artwork_width - 1.0, 0.0],
            [artwork_width - 1.0, artwork_height - 1.0],
            [0.0, artwork_height - 1.0],
        ],
        dtype=np.float32,
    )

    transform = cv2.getPerspectiveTransform(source_quad, quad)
    warped_rgba = cv2.warpPerspective(
        artwork_rgba,
        transform,
        output_size,
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0.0, 0.0, 0.0, 0.0),
    )
    warped_alpha = cv2.warpPerspective(
        artwork_rgba[:, :, 3],
        transform,
        output_size,
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0.0,
    )

    warped_alpha = np.clip(warped_alpha.astype(np.float32), 0.0, 1.0)
    warped_rgba = warped_rgba.astype(np.float32)
    warped_rgba[:, :, 3] = warped_alpha

    return warped_rgba, warped_alpha
