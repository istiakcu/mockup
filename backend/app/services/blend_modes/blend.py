import numpy as np

from app.schemas.composite import BlendMode


def _soft_light_d(base_rgb: np.ndarray) -> np.ndarray:
    lower = ((16.0 * base_rgb - 12.0) * base_rgb + 4.0) * base_rgb
    upper = np.sqrt(np.clip(base_rgb, 0.0, 1.0))
    return np.where(base_rgb <= 0.25, lower, upper)


def apply_blend_mode(
    base_rgb: np.ndarray,
    blend_rgb: np.ndarray,
    mode: BlendMode,
) -> np.ndarray:
    """Apply vectorized Photoshop-style blend formulas to normalized RGB arrays."""

    if base_rgb.shape != blend_rgb.shape:
        raise ValueError("Base and blend images must have identical shapes.")

    base = np.clip(base_rgb.astype(np.float32), 0.0, 1.0)
    blend = np.clip(blend_rgb.astype(np.float32), 0.0, 1.0)

    if mode is BlendMode.multiply:
        return base * blend

    if mode is BlendMode.screen:
        return base + blend - (base * blend)

    if mode is BlendMode.overlay:
        return np.where(
            base <= 0.5,
            2.0 * base * blend,
            1.0 - 2.0 * (1.0 - base) * (1.0 - blend),
        )

    if mode is BlendMode.linear_burn:
        return np.clip(base + blend - 1.0, 0.0, 1.0)

    if mode is BlendMode.soft_light:
        return np.where(
            blend <= 0.5,
            base - (1.0 - 2.0 * blend) * base * (1.0 - base),
            base + (2.0 * blend - 1.0) * (_soft_light_d(base) - base),
        )

    raise ValueError(f"Unsupported blend mode: {mode!r}.")
