import numpy as np

from app.schemas.composite import BlendMode
from app.services.blend_modes.blend import apply_blend_mode


def composite_surface_and_artwork(
    surface_rgba: np.ndarray,
    textured_artwork_rgba: np.ndarray,
    mask: np.ndarray,
    blend_mode: BlendMode,
    opacity: float,
) -> np.ndarray:
    """Blend processed artwork over the surface and return the final RGBA image."""

    base_rgb = surface_rgba[:, :, :3]
    base_alpha = np.clip(surface_rgba[:, :, 3:4], 0.0, 1.0)
    artwork_rgb = textured_artwork_rgba[:, :, :3]
    artwork_alpha = np.clip(textured_artwork_rgba[:, :, 3:4], 0.0, 1.0)

    feather_alpha = np.clip(mask[:, :, None], 0.0, 1.0)
    effective_alpha = np.clip(artwork_alpha * feather_alpha * np.float32(opacity), 0.0, 1.0)

    blended_rgb = apply_blend_mode(base_rgb, artwork_rgb, blend_mode)

    out_alpha = effective_alpha + (base_alpha * (1.0 - effective_alpha))
    base_premult = base_rgb * base_alpha
    artwork_premult = blended_rgb * effective_alpha
    out_premult = artwork_premult + (base_premult * (1.0 - effective_alpha))

    safe_alpha = np.where(out_alpha > 1e-6, out_alpha, 1.0)
    out_rgb = np.where(out_alpha > 1e-6, out_premult / safe_alpha, 0.0)

    return np.concatenate([np.clip(out_rgb, 0.0, 1.0), np.clip(out_alpha, 0.0, 1.0)], axis=2)
