from __future__ import annotations

import cv2
import numpy as np


def extract_surface_texture(surface_rgb: np.ndarray, sigma: float = 3.0) -> np.ndarray:
    """Extract high-frequency grayscale texture from the surface image."""

    gray = cv2.cvtColor(surface_rgb.astype(np.float32), cv2.COLOR_RGB2GRAY)
    blur = cv2.GaussianBlur(gray, (0, 0), sigmaX=sigma, sigmaY=sigma)
    return gray - blur


def apply_micro_texture(
    surface_rgb: np.ndarray,
    lit_artwork_rgba: np.ndarray,
    texture_strength: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Inject grayscale high-frequency texture into the lit artwork."""

    texture_map = extract_surface_texture(surface_rgb, sigma=3.0)
    textured_rgb = lit_artwork_rgba[:, :, :3] + (
        texture_map[:, :, None] * np.float32(texture_strength)
    )

    textured_rgba = lit_artwork_rgba.copy()
    textured_rgba[:, :, :3] = np.clip(textured_rgb, 0.0, 1.0)

    return textured_rgba, texture_map
