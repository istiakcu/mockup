from __future__ import annotations

import cv2
import numpy as np


def extract_surface_luminance_map(surface_rgb: np.ndarray) -> np.ndarray:
    """Extract a LAB luminance map using the V1 `L / 128.0` normalization rule."""

    surface_uint8 = np.clip(np.round(surface_rgb * 255.0), 0, 255).astype(np.uint8)
    lab_image = cv2.cvtColor(surface_uint8, cv2.COLOR_RGB2LAB)
    return lab_image[:, :, 0].astype(np.float32) / 128.0


def apply_macro_lighting(
    surface_rgb: np.ndarray,
    warped_artwork_rgba: np.ndarray,
    shadow_strength: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Transfer surface luminance onto the warped artwork in a vectorized pass."""

    luminance_map = extract_surface_luminance_map(surface_rgb)
    modulation = warped_artwork_rgba[:, :, :3] * luminance_map[:, :, None]
    lit_rgb = warped_artwork_rgba[:, :, :3] + (
        modulation - warped_artwork_rgba[:, :, :3]
    ) * np.float32(shadow_strength)

    lit_rgba = warped_artwork_rgba.copy()
    lit_rgba[:, :, :3] = np.clip(lit_rgb, 0.0, 1.0)

    return lit_rgba, luminance_map
