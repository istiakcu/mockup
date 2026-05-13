from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from fastapi import UploadFile

from app.schemas.composite import CompositeRenderMetadata, CompositeRequestParams
from app.services.compositor.compose import composite_surface_and_artwork
from app.services.compositor.geometry import warp_artwork_to_quad
from app.services.compositor.lighting import apply_macro_lighting
from app.services.compositor.texture import apply_micro_texture
from app.services.image_io.encoder import encode_png
from app.services.image_io.loader import load_upload_as_rgba
from app.services.masks.feather import build_polygon_mask, feather_mask


@dataclass(slots=True)
class CompositePipelineResult:
    png_bytes: bytes
    final_rgba: np.ndarray
    warped_artwork_rgba: np.ndarray
    mask: np.ndarray
    luminance_map: np.ndarray
    texture_map: np.ndarray
    metadata: CompositeRenderMetadata


def _adjust_brightness_contrast(
    warped_artwork_rgba: np.ndarray, brightness: float, contrast: float
) -> np.ndarray:
    """Apply stable image-domain brightness and contrast around scene mid-gray."""

    adjusted_rgb = ((warped_artwork_rgba[:, :, :3] - 0.5) * np.float32(contrast)) + 0.5
    adjusted_rgb = adjusted_rgb + np.float32(brightness)

    adjusted = warped_artwork_rgba.copy()
    adjusted[:, :, :3] = np.clip(adjusted_rgb, 0.0, 1.0)
    return adjusted


def run_composite_pipeline(
    *,
    surface_image: UploadFile,
    artwork_image: UploadFile,
    params: CompositeRequestParams,
) -> CompositePipelineResult:
    """Execute the V1 planar compositing pipeline end to end."""

    surface_rgba = load_upload_as_rgba(surface_image)
    artwork_rgba = load_upload_as_rgba(artwork_image)
    surface_rgb = surface_rgba[:, :, :3]

    output_height, output_width = surface_rgba.shape[:2]
    output_size = (output_width, output_height)
    quad = np.array([[point.x, point.y] for point in params.quad], dtype=np.float32)

    warped_artwork_rgba, _ = warp_artwork_to_quad(artwork_rgba, quad, output_size)
    adjusted_artwork_rgba = _adjust_brightness_contrast(
        warped_artwork_rgba,
        brightness=params.brightness,
        contrast=params.contrast,
    )
    lit_artwork_rgba, luminance_map = apply_macro_lighting(
        surface_rgb,
        adjusted_artwork_rgba,
        shadow_strength=params.shadow_strength,
    )
    textured_artwork_rgba, texture_map = apply_micro_texture(
        surface_rgb,
        lit_artwork_rgba,
        texture_strength=params.texture_strength,
    )

    hard_mask = build_polygon_mask(quad, output_size)
    feathered_mask = feather_mask(hard_mask, params.feather_radius)

    final_rgba = composite_surface_and_artwork(
        surface_rgba,
        textured_artwork_rgba,
        feathered_mask,
        params.blend_mode,
        params.opacity,
    )
    png_bytes = encode_png(final_rgba)

    metadata = CompositeRenderMetadata(
        width=output_width,
        height=output_height,
    )

    return CompositePipelineResult(
        png_bytes=png_bytes,
        final_rgba=final_rgba,
        warped_artwork_rgba=warped_artwork_rgba,
        mask=feathered_mask,
        luminance_map=luminance_map,
        texture_map=texture_map,
        metadata=metadata,
    )
