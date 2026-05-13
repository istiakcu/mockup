from __future__ import annotations

import numpy as np

from app.schemas.composite import IntermediateAssetMap
from app.services.image_io.encoder import encode_png_data_url


def _as_rgb_preview(image: np.ndarray) -> np.ndarray:
    if image.ndim == 3 and image.shape[2] in {3, 4}:
        return image

    if image.ndim != 2:
        raise ValueError("Diagnostic previews expect a 2D or 3D image array.")

    preview = np.clip(image.astype(np.float32), 0.0, 1.0)
    return np.repeat(preview[:, :, None], 3, axis=2)


def _visualize_luminance_map(luminance_map: np.ndarray) -> np.ndarray:
    return _as_rgb_preview(np.clip(luminance_map / 2.0, 0.0, 1.0))


def _visualize_texture_map(texture_map: np.ndarray) -> np.ndarray:
    return _as_rgb_preview(np.clip(0.5 + texture_map, 0.0, 1.0))


def build_intermediate_asset_map(
    *,
    warped_artwork: np.ndarray | None = None,
    mask: np.ndarray | None = None,
    luminance_map: np.ndarray | None = None,
    texture_map: np.ndarray | None = None,
) -> IntermediateAssetMap:
    """Encode intermediate artifacts into a diagnostic payload."""

    return IntermediateAssetMap(
        warped_artwork=(
            encode_png_data_url(warped_artwork) if warped_artwork is not None else None
        ),
        mask=encode_png_data_url(_as_rgb_preview(mask)) if mask is not None else None,
        luminance_map=(
            encode_png_data_url(_visualize_luminance_map(luminance_map))
            if luminance_map is not None
            else None
        ),
        texture_map=(
            encode_png_data_url(_visualize_texture_map(texture_map))
            if texture_map is not None
            else None
        ),
    )
