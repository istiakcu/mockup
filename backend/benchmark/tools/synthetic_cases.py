from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Literal

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.schemas.composite import BlendMode

SurfaceStyle = Literal[
    "billboard",
    "clean_wall",
    "storefront",
    "poster",
    "concrete",
    "brick",
    "fabric",
    "packaging",
    "harsh_shadows",
    "blown_highlights",
    "warm_indoor",
    "low_contrast",
    "mixed_lighting",
    "anisotropic",
]
ArtworkStyle = Literal[
    "color_logo",
    "transparent_logo",
    "white_logo",
    "black_logo",
    "typography",
    "gradient",
]


@dataclass(frozen=True, slots=True)
class BenchmarkParams:
    recommended_blend: BlendMode
    opacity: float
    brightness: float
    contrast: float
    shadow_strength: float
    texture_strength: float
    feather_radius: int


@dataclass(frozen=True, slots=True)
class SyntheticCase:
    case_id: str
    title: str
    category: str
    surface_type: str
    difficulty: str
    surface_style: SurfaceStyle
    artwork_style: ArtworkStyle
    resolution: tuple[int, int]
    normalized_quad: tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]]
    params: BenchmarkParams
    tags: tuple[str, ...]
    known_failures: tuple[str, ...] = ()
    supported_in_v1: bool = True


@dataclass(slots=True)
class GeneratedSyntheticCase:
    definition: SyntheticCase
    surface_rgba: np.ndarray
    artwork_rgba: np.ndarray
    quad: list[list[float]]


def _seed_from_case(case_id: str) -> int:
    digest = hashlib.sha256(case_id.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def _smooth_noise(height: int, width: int, seed: int, sigma: float) -> np.ndarray:
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, 1.0, size=(height, width)).astype(np.float32)
    return cv2.GaussianBlur(noise, (0, 0), sigmaX=sigma, sigmaY=sigma)


def _normalize_rgb(image: np.ndarray) -> np.ndarray:
    return np.clip(image.astype(np.float32), 0.0, 1.0)


def _base_gradient(width: int, height: int, top: tuple[float, float, float], bottom: tuple[float, float, float]) -> np.ndarray:
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top_arr = np.array(top, dtype=np.float32)[None, None, :]
    bottom_arr = np.array(bottom, dtype=np.float32)[None, None, :]
    gradient = top_arr * (1.0 - y) + bottom_arr * y
    return np.repeat(gradient, width, axis=1)


def _add_vignette(image: np.ndarray, strength: float) -> np.ndarray:
    height, width = image.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    cx = (width - 1) / 2.0
    cy = (height - 1) / 2.0
    radius = np.sqrt(((xx - cx) / max(width, 1)) ** 2 + ((yy - cy) / max(height, 1)) ** 2)
    vignette = 1.0 - np.clip(radius * strength, 0.0, 0.45)
    return np.clip(image * vignette[:, :, None], 0.0, 1.0)


def _overlay_plane_hint(image: np.ndarray, quad: np.ndarray, fill: tuple[float, float, float], opacity: float) -> np.ndarray:
    overlay = image.copy()
    mask = np.zeros(image.shape[:2], dtype=np.float32)
    cv2.fillConvexPoly(mask, np.round(quad).astype(np.int32), 1.0)
    fill_arr = np.array(fill, dtype=np.float32)[None, None, :]
    overlay = overlay * (1.0 - mask[:, :, None] * opacity) + fill_arr * (mask[:, :, None] * opacity)
    cv2.polylines(
        overlay,
        [np.round(quad).astype(np.int32)],
        isClosed=True,
        color=(0.15, 0.15, 0.15),
        thickness=2,
        lineType=cv2.LINE_AA,
    )
    return np.clip(overlay, 0.0, 1.0)


def _generate_surface(case: SyntheticCase, quad: np.ndarray) -> np.ndarray:
    width, height = case.resolution
    seed = _seed_from_case(case.case_id)
    base = _base_gradient(width, height, (0.78, 0.81, 0.86), (0.48, 0.5, 0.54))
    noise = _smooth_noise(height, width, seed, sigma=9.0)

    if case.surface_style == "billboard":
        surface = _base_gradient(width, height, (0.62, 0.76, 0.96), (0.83, 0.87, 0.92))
        surface = _overlay_plane_hint(surface, quad, (0.16, 0.18, 0.2), 0.7)
    elif case.surface_style == "clean_wall":
        surface = _base_gradient(width, height, (0.88, 0.87, 0.85), (0.72, 0.71, 0.69))
        surface += noise[:, :, None] * 0.02
        surface = _overlay_plane_hint(surface, quad, (0.79, 0.78, 0.74), 0.35)
    elif case.surface_style == "storefront":
        surface = _base_gradient(width, height, (0.18, 0.22, 0.27), (0.1, 0.12, 0.15))
        for x in range(40, width, 80):
            cv2.line(surface, (x, 0), (x, height), (0.26, 0.31, 0.36), 3)
        surface = _overlay_plane_hint(surface, quad, (0.12, 0.16, 0.2), 0.5)
    elif case.surface_style == "poster":
        surface = _base_gradient(width, height, (0.76, 0.72, 0.68), (0.64, 0.61, 0.58))
        surface = _overlay_plane_hint(surface, quad, (0.93, 0.92, 0.9), 0.7)
    elif case.surface_style == "concrete":
        surface = _base_gradient(width, height, (0.66, 0.67, 0.69), (0.48, 0.49, 0.5))
        surface += noise[:, :, None] * 0.05
        surface = _overlay_plane_hint(surface, quad, (0.58, 0.59, 0.6), 0.25)
    elif case.surface_style == "brick":
        surface = _base_gradient(width, height, (0.63, 0.38, 0.31), (0.47, 0.28, 0.24))
        mortar = np.zeros_like(surface)
        brick_h, brick_w = 28, 54
        for y in range(0, height, brick_h):
            offset = (y // brick_h) % 2 * (brick_w // 2)
            for x in range(-offset, width, brick_w):
                cv2.rectangle(
                    mortar,
                    (x, y),
                    (x + brick_w - 4, y + brick_h - 4),
                    (0.02, 0.02, 0.02),
                    1,
                )
        surface = np.clip(surface + mortar, 0.0, 1.0)
        surface += noise[:, :, None] * 0.02
        surface = _overlay_plane_hint(surface, quad, (0.58, 0.33, 0.27), 0.18)
    elif case.surface_style == "fabric":
        yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
        weave = (np.sin(xx / 6.0) + np.cos(yy / 7.0)) * 0.03
        surface = _base_gradient(width, height, (0.52, 0.56, 0.61), (0.36, 0.39, 0.43))
        surface += weave[:, :, None]
        surface = _overlay_plane_hint(surface, quad, (0.49, 0.52, 0.56), 0.22)
    elif case.surface_style == "packaging":
        surface = _base_gradient(width, height, (0.91, 0.89, 0.84), (0.8, 0.77, 0.73))
        surface = _overlay_plane_hint(surface, quad, (0.85, 0.82, 0.77), 0.62)
    elif case.surface_style == "harsh_shadows":
        surface = _base_gradient(width, height, (0.9, 0.88, 0.84), (0.68, 0.66, 0.62))
        shadow_mask = np.zeros((height, width), dtype=np.float32)
        shadow_poly = np.array(
            [[0, int(height * 0.24)], [int(width * 0.7), 0], [width - 1, int(height * 0.35)], [0, int(height * 0.78)]],
            dtype=np.int32,
        )
        cv2.fillConvexPoly(shadow_mask, shadow_poly, 1.0)
        surface *= 1.0 - shadow_mask[:, :, None] * 0.52
        surface = _overlay_plane_hint(surface, quad, (0.8, 0.77, 0.72), 0.35)
    elif case.surface_style == "blown_highlights":
        surface = _base_gradient(width, height, (0.86, 0.84, 0.8), (0.68, 0.66, 0.62))
        yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
        hotspot = np.exp(-(((xx - width * 0.65) ** 2) + ((yy - height * 0.28) ** 2)) / (2 * (width * 0.12) ** 2))
        surface += hotspot[:, :, None] * 0.42
        surface = _overlay_plane_hint(surface, quad, (0.79, 0.77, 0.73), 0.3)
    elif case.surface_style == "warm_indoor":
        surface = _base_gradient(width, height, (0.83, 0.72, 0.59), (0.5, 0.38, 0.26))
        surface += noise[:, :, None] * 0.02
        surface = _overlay_plane_hint(surface, quad, (0.76, 0.61, 0.47), 0.33)
    elif case.surface_style == "low_contrast":
        surface = _base_gradient(width, height, (0.62, 0.64, 0.66), (0.56, 0.58, 0.6))
        surface += noise[:, :, None] * 0.01
        surface = _overlay_plane_hint(surface, quad, (0.6, 0.61, 0.63), 0.2)
    elif case.surface_style == "mixed_lighting":
        x_grad = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :, None]
        left = np.array((0.38, 0.48, 0.7), dtype=np.float32)[None, None, :]
        right = np.array((0.8, 0.58, 0.34), dtype=np.float32)[None, None, :]
        surface = left * (1.0 - x_grad) + right * x_grad
        surface = np.repeat(surface, height, axis=0)
        surface += noise[:, :, None] * 0.02
        surface = _overlay_plane_hint(surface, quad, (0.55, 0.53, 0.51), 0.28)
    elif case.surface_style == "anisotropic":
        yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
        streaks = np.sin((xx * 0.12) + (yy * 0.015)) * 0.08
        surface = _base_gradient(width, height, (0.76, 0.77, 0.79), (0.52, 0.54, 0.57))
        surface += streaks[:, :, None]
        surface = _overlay_plane_hint(surface, quad, (0.71, 0.72, 0.75), 0.25)
    else:
        surface = base

    return np.concatenate([_normalize_rgb(_add_vignette(surface, 0.85)), np.ones((height, width, 1), dtype=np.float32)], axis=2)


def _draw_artwork(case: SyntheticCase) -> np.ndarray:
    width = 420
    height = 260
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()

    if case.artwork_style == "color_logo":
        draw.rounded_rectangle((26, 36, width - 30, height - 42), radius=22, fill=(14, 18, 24, 30))
        draw.rectangle((42, 48, 154, 210), fill=(255, 87, 51, 255))
        draw.ellipse((130, 60, 314, 220), fill=(45, 196, 255, 220))
        draw.polygon([(280, 44), (376, 142), (280, 236), (236, 142)], fill=(255, 215, 75, 230))
    elif case.artwork_style == "transparent_logo":
        draw.rounded_rectangle((36, 42, width - 36, height - 42), radius=28, outline=(255, 255, 255, 180), width=8)
        draw.ellipse((104, 48, 312, 256), fill=(86, 159, 255, 150))
        draw.polygon([(210, 56), (344, 208), (126, 208)], fill=(255, 120, 67, 150))
    elif case.artwork_style == "white_logo":
        draw.rounded_rectangle((48, 58, width - 48, height - 58), radius=24, fill=(255, 255, 255, 255))
        draw.rectangle((116, 92, width - 116, height - 92), fill=(255, 255, 255, 0))
    elif case.artwork_style == "black_logo":
        draw.rounded_rectangle((50, 62, width - 50, height - 62), radius=24, fill=(18, 20, 24, 255))
        draw.ellipse((126, 74, 294, 242), fill=(0, 0, 0, 255))
    elif case.artwork_style == "typography":
        draw.text((42, 60), "PROJECRAFT", font=font, fill=(255, 255, 255, 255))
        draw.text((42, 128), "COMMERCIAL MOCKUP", font=font, fill=(255, 196, 98, 255))
        draw.text((42, 180), "BELIEVABILITY FIRST", font=font, fill=(87, 190, 255, 255))
        draw.rectangle((32, 44, width - 32, height - 44), outline=(255, 255, 255, 90), width=3)
    elif case.artwork_style == "gradient":
        grad = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :, None]
        left = np.array((255, 72, 92, 255), dtype=np.float32)[None, None, :]
        right = np.array((56, 185, 255, 180), dtype=np.float32)[None, None, :]
        rgba = left * (1.0 - grad) + right * grad
        rgba = np.repeat(rgba, height, axis=0).astype(np.uint8)
        image = Image.fromarray(rgba, mode="RGBA")
        draw = ImageDraw.Draw(image)
        draw.rectangle((28, 34, width - 28, height - 34), outline=(255, 255, 255, 120), width=4)
    else:
        draw.rectangle((32, 32, width - 32, height - 32), fill=(255, 255, 255, 255))

    return np.asarray(image).astype(np.float32) / 255.0


def _scale_quad(case: SyntheticCase) -> list[list[float]]:
    width, height = case.resolution
    return [[x * width, y * height] for x, y in case.normalized_quad]


def generate_synthetic_case(case: SyntheticCase) -> GeneratedSyntheticCase:
    quad = np.asarray(_scale_quad(case), dtype=np.float32)
    surface = _generate_surface(case, quad)
    artwork = _draw_artwork(case)
    return GeneratedSyntheticCase(
        definition=case,
        surface_rgba=surface,
        artwork_rgba=artwork,
        quad=quad.tolist(),
    )


def _default_params(blend: BlendMode) -> BenchmarkParams:
    return BenchmarkParams(
        recommended_blend=blend,
        opacity=0.9,
        brightness=0.0,
        contrast=1.0,
        shadow_strength=0.75,
        texture_strength=0.35,
        feather_radius=6,
    )


def build_synthetic_case_catalog() -> list[SyntheticCase]:
    return [
        SyntheticCase("flat_billboard", "Flat Billboard", "flat", "billboard", "easy", "billboard", "color_logo", (640, 400), ((0.18, 0.2), (0.82, 0.18), (0.84, 0.78), (0.2, 0.8)), _default_params(BlendMode.multiply), ("billboard", "flat")),
        SyntheticCase("clean_wall", "Clean Painted Wall", "flat", "painted_wall", "easy", "clean_wall", "color_logo", (640, 420), ((0.2, 0.18), (0.78, 0.16), (0.8, 0.76), (0.22, 0.78)), _default_params(BlendMode.overlay), ("clean_wall", "flat")),
        SyntheticCase("storefront_signage", "Storefront Signage", "flat", "storefront_signage", "medium", "storefront", "transparent_logo", (640, 420), ((0.14, 0.24), (0.84, 0.18), (0.8, 0.64), (0.18, 0.68)), _default_params(BlendMode.screen), ("storefront", "flat", "glass")),
        SyntheticCase("framed_poster", "Framed Poster", "flat", "framed_poster", "easy", "poster", "typography", (560, 760), ((0.22, 0.16), (0.78, 0.16), (0.78, 0.84), (0.22, 0.84)), _default_params(BlendMode.overlay), ("poster", "flat", "typography")),
        SyntheticCase("textured_concrete", "Textured Concrete", "textured", "painted_wall", "medium", "concrete", "color_logo", (640, 420), ((0.22, 0.18), (0.8, 0.2), (0.78, 0.76), (0.2, 0.78)), BenchmarkParams(BlendMode.multiply, 0.88, 0.0, 1.0, 0.8, 0.45, 8), ("concrete", "textured")),
        SyntheticCase("textured_brick", "Brick Surface", "textured", "painted_wall", "medium", "brick", "white_logo", (640, 420), ((0.18, 0.22), (0.82, 0.18), (0.8, 0.74), (0.2, 0.78)), BenchmarkParams(BlendMode.overlay, 0.92, 0.0, 1.0, 0.75, 0.4, 8), ("brick", "textured")),
        SyntheticCase("fabric_simulation", "Fabric Simulation", "textured", "flat_signage_board", "high", "fabric", "color_logo", (640, 420), ((0.18, 0.22), (0.82, 0.2), (0.78, 0.74), (0.22, 0.78)), BenchmarkParams(BlendMode.soft_light, 0.9, 0.0, 1.0, 0.7, 0.42, 8), ("fabric_simulation", "textured"), ("anisotropic-like weave weakness",)),
        SyntheticCase("packaging_face", "Packaging Face", "textured", "flat_packaging_face", "medium", "packaging", "gradient", (640, 420), ((0.24, 0.22), (0.74, 0.18), (0.78, 0.72), (0.28, 0.76)), BenchmarkParams(BlendMode.soft_light, 0.94, 0.0, 1.05, 0.68, 0.24, 5), ("packaging", "textured")),
        SyntheticCase("harsh_shadows", "Harsh Shadows", "lighting", "painted_wall", "high", "harsh_shadows", "white_logo", (640, 420), ((0.14, 0.26), (0.82, 0.14), (0.8, 0.72), (0.22, 0.82)), BenchmarkParams(BlendMode.multiply, 0.95, 0.0, 1.0, 1.0, 0.38, 8), ("harsh_shadows", "lighting")),
        SyntheticCase("blown_highlights", "Blown Highlights", "lighting", "billboard", "high", "blown_highlights", "color_logo", (640, 420), ((0.22, 0.12), (0.86, 0.18), (0.8, 0.74), (0.2, 0.68)), BenchmarkParams(BlendMode.overlay, 0.9, -0.05, 1.0, 0.85, 0.22, 7), ("blown_highlights", "lighting")),
        SyntheticCase("warm_indoor", "Warm Indoor", "lighting", "framed_poster", "medium", "warm_indoor", "typography", (620, 460), ((0.2, 0.2), (0.8, 0.2), (0.78, 0.78), (0.22, 0.8)), BenchmarkParams(BlendMode.soft_light, 0.92, 0.0, 1.0, 0.7, 0.25, 7), ("warm_indoor", "lighting")),
        SyntheticCase("low_contrast", "Low Contrast", "lighting", "painted_wall", "medium", "low_contrast", "color_logo", (640, 420), ((0.2, 0.18), (0.8, 0.18), (0.8, 0.76), (0.2, 0.76)), BenchmarkParams(BlendMode.overlay, 0.9, 0.05, 1.1, 0.6, 0.2, 6), ("low_contrast", "lighting")),
        SyntheticCase("mixed_lighting", "Mixed Lighting", "lighting", "storefront_signage", "high", "mixed_lighting", "transparent_logo", (640, 420), ((0.16, 0.2), (0.84, 0.18), (0.8, 0.68), (0.2, 0.7)), BenchmarkParams(BlendMode.screen, 0.9, 0.0, 1.0, 0.82, 0.22, 8), ("mixed_lighting", "lighting")),
        SyntheticCase("oblique_perspective", "Oblique Perspective", "edge", "billboard", "high", "billboard", "color_logo", (640, 420), ((0.08, 0.28), (0.9, 0.14), (0.82, 0.72), (0.18, 0.84)), BenchmarkParams(BlendMode.multiply, 0.9, 0.0, 1.0, 0.76, 0.3, 7), ("oblique_perspective", "edge")),
        SyntheticCase("tiny_placement_region", "Tiny Placement Region", "edge", "storefront_signage", "high", "storefront", "typography", (640, 420), ((0.54, 0.2), (0.72, 0.2), (0.72, 0.3), (0.54, 0.3)), BenchmarkParams(BlendMode.screen, 0.9, 0.0, 1.0, 0.72, 0.18, 3), ("tiny_placement_region", "edge")),
        SyntheticCase("low_resolution", "Low Resolution", "edge", "painted_wall", "high", "clean_wall", "color_logo", (256, 180), ((0.16, 0.2), (0.84, 0.18), (0.82, 0.8), (0.18, 0.82)), BenchmarkParams(BlendMode.overlay, 0.9, 0.0, 1.0, 0.72, 0.28, 4), ("low_resolution", "edge")),
        SyntheticCase("transparent_artwork", "Transparent Artwork", "edge", "glass_panel", "medium", "storefront", "transparent_logo", (640, 420), ((0.18, 0.2), (0.84, 0.2), (0.8, 0.68), (0.22, 0.7)), BenchmarkParams(BlendMode.screen, 0.84, 0.0, 1.0, 0.65, 0.16, 7), ("transparent_artwork", "edge")),
        SyntheticCase("white_artwork", "White Artwork", "edge", "painted_wall", "high", "clean_wall", "white_logo", (640, 420), ((0.2, 0.18), (0.82, 0.16), (0.8, 0.76), (0.22, 0.78)), BenchmarkParams(BlendMode.screen, 0.92, 0.0, 1.0, 0.72, 0.2, 7), ("white_artwork", "edge")),
        SyntheticCase("white_artwork_multiply", "White Artwork Multiply", "edge", "painted_wall", "high", "clean_wall", "white_logo", (640, 420), ((0.2, 0.18), (0.82, 0.16), (0.8, 0.76), (0.22, 0.78)), BenchmarkParams(BlendMode.multiply, 0.92, 0.0, 1.0, 0.72, 0.2, 7), ("white_artwork", "multiply", "known_failure"), ("white artwork + multiply collapse",)),
        SyntheticCase("black_artwork", "Black Artwork", "edge", "painted_wall", "medium", "concrete", "black_logo", (640, 420), ((0.2, 0.18), (0.82, 0.18), (0.8, 0.76), (0.22, 0.78)), BenchmarkParams(BlendMode.overlay, 0.9, 0.0, 1.0, 0.82, 0.32, 7), ("black_artwork", "edge")),
        SyntheticCase("typography", "Typography", "edge", "poster", "medium", "poster", "typography", (560, 760), ((0.22, 0.16), (0.78, 0.16), (0.78, 0.84), (0.22, 0.84)), BenchmarkParams(BlendMode.overlay, 0.9, 0.0, 1.0, 0.68, 0.18, 5), ("typography", "edge")),
        SyntheticCase("gradients", "Gradient Artwork", "edge", "billboard", "medium", "billboard", "gradient", (640, 420), ((0.18, 0.2), (0.82, 0.18), (0.84, 0.78), (0.2, 0.8)), BenchmarkParams(BlendMode.soft_light, 0.92, 0.0, 1.0, 0.72, 0.18, 6), ("gradients", "edge")),
        SyntheticCase("anisotropic_material", "Anisotropic Material", "edge", "metal_signage", "high", "anisotropic", "color_logo", (640, 420), ((0.18, 0.2), (0.82, 0.18), (0.8, 0.76), (0.2, 0.78)), BenchmarkParams(BlendMode.overlay, 0.9, 0.0, 1.0, 0.7, 0.3, 7), ("anisotropic_material", "known_failure"), ("anisotropic materials are intentionally weak in V1",), False),
    ]


def build_parameter_sweeps(case: SyntheticCase) -> list[tuple[str, BenchmarkParams]]:
    base = case.params

    def clamp(value: float, low: float, high: float) -> float:
        return max(low, min(high, value))

    return [
        (
            "low_texture_soft_shadow",
            BenchmarkParams(
                base.recommended_blend,
                base.opacity,
                base.brightness,
                base.contrast,
                clamp(base.shadow_strength - 0.18, 0.0, 2.0),
                clamp(base.texture_strength - 0.15, 0.0, 2.0),
                base.feather_radius,
            ),
        ),
        ("default", base),
        (
            "high_texture_strong_shadow",
            BenchmarkParams(
                base.recommended_blend,
                base.opacity,
                base.brightness,
                base.contrast,
                clamp(base.shadow_strength + 0.2, 0.0, 2.0),
                clamp(base.texture_strength + 0.15, 0.0, 2.0),
                base.feather_radius,
            ),
        ),
    ]
