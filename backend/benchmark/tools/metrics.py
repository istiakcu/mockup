from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

import cv2
import numpy as np


@dataclass(slots=True)
class MetricResult:
    luminance_ssim: float
    clipping_ratio: float
    histogram_drift: float
    edge_continuity: float
    runtime_ms: float
    failure_flags: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def _luminance(image_rgba: np.ndarray) -> np.ndarray:
    rgb = np.clip(image_rgba[:, :, :3], 0.0, 1.0).astype(np.float32)
    return (rgb[:, :, 0] * 0.2126) + (rgb[:, :, 1] * 0.7152) + (rgb[:, :, 2] * 0.0722)


def _crop_to_mask(*arrays: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, ...]:
    ys, xs = np.where(mask > 0.05)
    if ys.size == 0 or xs.size == 0:
        return arrays
    top, bottom = ys.min(), ys.max() + 1
    left, right = xs.min(), xs.max() + 1
    return tuple(array[top:bottom, left:right] for array in arrays)


def compute_luminance_ssim(reference: np.ndarray, candidate: np.ndarray) -> float:
    c1 = 0.01**2
    c2 = 0.03**2
    ref = reference.astype(np.float32)
    cand = candidate.astype(np.float32)

    mu_ref = cv2.GaussianBlur(ref, (11, 11), 1.5)
    mu_cand = cv2.GaussianBlur(cand, (11, 11), 1.5)

    mu_ref_sq = mu_ref * mu_ref
    mu_cand_sq = mu_cand * mu_cand
    mu_ref_cand = mu_ref * mu_cand

    sigma_ref_sq = cv2.GaussianBlur(ref * ref, (11, 11), 1.5) - mu_ref_sq
    sigma_cand_sq = cv2.GaussianBlur(cand * cand, (11, 11), 1.5) - mu_cand_sq
    sigma_ref_cand = cv2.GaussianBlur(ref * cand, (11, 11), 1.5) - mu_ref_cand

    numerator = (2.0 * mu_ref_cand + c1) * (2.0 * sigma_ref_cand + c2)
    denominator = (mu_ref_sq + mu_cand_sq + c1) * (sigma_ref_sq + sigma_cand_sq + c2)
    ssim_map = numerator / np.maximum(denominator, 1e-6)
    return float(np.clip(ssim_map.mean(), 0.0, 1.0))


def compute_histogram_drift(reference_luma: np.ndarray, candidate_luma: np.ndarray) -> float:
    ref_hist, _ = np.histogram(reference_luma, bins=32, range=(0.0, 1.0), density=True)
    cand_hist, _ = np.histogram(candidate_luma, bins=32, range=(0.0, 1.0), density=True)
    return float(0.5 * np.abs(ref_hist - cand_hist).sum() / 32.0)


def compute_edge_continuity(reference_luma: np.ndarray, candidate_luma: np.ndarray, mask: np.ndarray) -> float:
    hard_mask = (mask > 0.5).astype(np.uint8)
    edge_band = cv2.dilate(hard_mask, np.ones((5, 5), dtype=np.uint8), iterations=1) - cv2.erode(
        hard_mask, np.ones((5, 5), dtype=np.uint8), iterations=1
    )
    if edge_band.sum() == 0:
        return 1.0

    ref_grad_x = cv2.Sobel(reference_luma, cv2.CV_32F, 1, 0, ksize=3)
    ref_grad_y = cv2.Sobel(reference_luma, cv2.CV_32F, 0, 1, ksize=3)
    cand_grad_x = cv2.Sobel(candidate_luma, cv2.CV_32F, 1, 0, ksize=3)
    cand_grad_y = cv2.Sobel(candidate_luma, cv2.CV_32F, 0, 1, ksize=3)
    ref_mag = np.sqrt(ref_grad_x**2 + ref_grad_y**2)
    cand_mag = np.sqrt(cand_grad_x**2 + cand_grad_y**2)

    band = edge_band.astype(bool)
    diff = np.abs(ref_mag[band] - cand_mag[band]).mean()
    score = 1.0 - np.clip(diff / 0.35, 0.0, 1.0)
    return float(score)


def compute_clipping_ratio(candidate_rgba: np.ndarray, mask: np.ndarray) -> float:
    region = candidate_rgba[:, :, :3][mask > 0.05]
    if region.size == 0:
        return 0.0
    clipped = np.logical_or(region <= 0.005, region >= 0.995)
    return float(clipped.mean())


def evaluate_output(
    *,
    surface_rgba: np.ndarray,
    output_rgba: np.ndarray,
    mask_rgba_or_rgb: np.ndarray | None,
    runtime_ms: float,
    known_failures: tuple[str, ...],
) -> MetricResult:
    if mask_rgba_or_rgb is None:
        mask = np.ones(surface_rgba.shape[:2], dtype=np.float32)
    else:
        mask_source = mask_rgba_or_rgb[:, :, 0] if mask_rgba_or_rgb.ndim == 3 else mask_rgba_or_rgb
        mask = np.clip(mask_source.astype(np.float32), 0.0, 1.0)

    surface_luma = _luminance(surface_rgba)
    output_luma = _luminance(output_rgba)
    cropped_surface, cropped_output, cropped_mask = _crop_to_mask(surface_luma, output_luma, mask, mask=mask)

    ssim = compute_luminance_ssim(cropped_surface, cropped_output)
    clipping_ratio = compute_clipping_ratio(output_rgba, mask)
    histogram_drift = compute_histogram_drift(cropped_surface[cropped_mask > 0.05], cropped_output[cropped_mask > 0.05])
    edge_continuity = compute_edge_continuity(cropped_surface, cropped_output, cropped_mask)

    flags: list[str] = []
    if clipping_ratio > 0.3:
        flags.append("clipping_risk")
    if histogram_drift > 0.12:
        flags.append("histogram_drift")
    if edge_continuity < 0.55:
        flags.append("edge_discontinuity")
    if runtime_ms > 350.0:
        flags.append("slow_runtime")
    if known_failures:
        flags.extend(f"known:{failure}" for failure in known_failures)

    return MetricResult(
        luminance_ssim=ssim,
        clipping_ratio=clipping_ratio,
        histogram_drift=histogram_drift,
        edge_continuity=edge_continuity,
        runtime_ms=runtime_ms,
        failure_flags=flags,
    )


def write_metrics_json(path: Path, metrics: MetricResult) -> None:
    path.write_text(json.dumps(metrics.to_dict(), indent=2), encoding="utf-8")
