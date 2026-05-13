from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np

from app.schemas.composite import BlendMode
from benchmark.tools.api_client import CompositeApiClient, CompositeInvocation
from benchmark.tools.metrics import evaluate_output, write_metrics_json
from benchmark.tools.reporting import BlendReportItem, CaseReportItem, render_case_sheet, write_html_report
from benchmark.tools.synthetic_cases import (
    BenchmarkParams,
    build_parameter_sweeps,
    build_synthetic_case_catalog,
    generate_synthetic_case,
)


BLEND_ORDER = [
    BlendMode.multiply,
    BlendMode.overlay,
    BlendMode.soft_light,
    BlendMode.screen,
    BlendMode.linear_burn,
]


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _save_rgba_png(path: Path, image: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    bgra = cv2.cvtColor(
        np.clip(np.round(image * 255.0), 0, 255).astype(np.uint8),
        cv2.COLOR_RGBA2BGRA,
    )
    cv2.imwrite(str(path), bgra)


def _save_rgb_png(path: Path, image: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if image.ndim == 2:
        rgb = np.repeat(image[:, :, None], 3, axis=2)
    else:
        rgb = image
    bgr = cv2.cvtColor(
        np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8),
        cv2.COLOR_RGB2BGR,
    )
    cv2.imwrite(str(path), bgr)


def _build_hard_mask(case) -> np.ndarray:
    width, height = case.definition.resolution
    mask = np.zeros((height, width), dtype=np.float32)
    cv2.fillConvexPoly(
        mask,
        np.round(np.asarray(case.quad, dtype=np.float32)).astype(np.int32),
        1.0,
    )
    return mask


def _serialize_case_manifest(case) -> dict:
    return {
        "benchmark_schema": "1.0",
        "case_id": case.definition.case_id,
        "title": case.definition.title,
        "category": case.definition.category,
        "supported_in_v1": case.definition.supported_in_v1,
        "difficulty": case.definition.difficulty,
        "surface_type": case.definition.surface_type,
        "recommended_blend": case.definition.params.recommended_blend.value,
        "default_shadow_strength": case.definition.params.shadow_strength,
        "default_texture_strength": case.definition.params.texture_strength,
        "manual_quad": case.quad,
        "failure_expectations": list(case.definition.known_failures),
        "tags": list(case.definition.tags),
    }


def _invoke_render(
    api_client: CompositeApiClient,
    *,
    surface_rgba: np.ndarray,
    artwork_rgba: np.ndarray,
    quad: list[list[float]],
    params: BenchmarkParams,
    blend_mode: BlendMode,
    diagnostics: bool,
):
    return api_client.invoke(
        CompositeInvocation(
            surface_rgba=surface_rgba,
            artwork_rgba=artwork_rgba,
            quad=quad,
            blend_mode=blend_mode,
            opacity=params.opacity,
            brightness=params.brightness,
            contrast=params.contrast,
            shadow_strength=params.shadow_strength,
            texture_strength=params.texture_strength,
            feather_radius=params.feather_radius,
            return_intermediates=diagnostics,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Projecraft synthetic benchmark harness.")
    parser.add_argument("--base-url", default=None, help="Optional remote compositor API base URL.")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit on synthetic case count.")
    args = parser.parse_args()

    repo_root = _repo_root()
    results_root = repo_root / "benchmark" / "results" / "synthetic"
    sheets_root = results_root / "sheets"
    metrics_root = results_root / "metrics"
    metrics_root.mkdir(parents=True, exist_ok=True)
    sheets_root.mkdir(parents=True, exist_ok=True)

    api_client = CompositeApiClient(base_url=args.base_url)
    catalog = build_synthetic_case_catalog()
    if args.limit is not None:
        catalog = catalog[: args.limit]

    case_reports: list[CaseReportItem] = []
    aggregate_rows: list[dict] = []

    for definition in catalog:
        case = generate_synthetic_case(definition)
        case_root = results_root / case.definition.case_id
        case_root.mkdir(parents=True, exist_ok=True)
        surface_path = case_root / "surface.png"
        artwork_path = case_root / "artwork.png"
        _save_rgba_png(surface_path, case.surface_rgba)
        _save_rgba_png(artwork_path, case.artwork_rgba)
        (case_root / "manifest.json").write_text(
            json.dumps(_serialize_case_manifest(case), indent=2),
            encoding="utf-8",
        )
        hard_mask = _build_hard_mask(case)

        blend_items: list[BlendReportItem] = []

        for blend_mode in BLEND_ORDER:
            blend_dir = case_root / blend_mode.value
            response = _invoke_render(
                api_client,
                surface_rgba=case.surface_rgba,
                artwork_rgba=case.artwork_rgba,
                quad=case.quad,
                params=case.definition.params,
                blend_mode=blend_mode,
                diagnostics=blend_mode is case.definition.params.recommended_blend,
            )
            if response.status_code != 200:
                raise RuntimeError(
                    f"Benchmark render failed for {case.definition.case_id} / {blend_mode.value}: {response.error_payload}"
                )

            output_path = blend_dir / "output.png"
            _save_rgba_png(output_path, response.output_rgba)

            if response.diagnostics is not None:
                diag_dir = case_root / "diagnostics" / blend_mode.value
                diag_dir.mkdir(parents=True, exist_ok=True)
                for name, image in response.diagnostics.items():
                    image_path = diag_dir / f"{name}.png"
                    if image.ndim == 3 and image.shape[2] == 4:
                        _save_rgba_png(image_path, image)
                    else:
                        _save_rgb_png(image_path, image)

            metrics = evaluate_output(
                surface_rgba=case.surface_rgba,
                output_rgba=response.output_rgba,
                mask_rgba_or_rgb=hard_mask,
                runtime_ms=response.runtime_ms,
                known_failures=case.definition.known_failures,
            )
            metrics_path = blend_dir / "metrics.json"
            write_metrics_json(metrics_path, metrics)

            aggregate_rows.append(
                {
                    "case_id": case.definition.case_id,
                    "kind": "blend",
                    "label": blend_mode.value,
                    **metrics.to_dict(),
                }
            )
            blend_items.append(
                BlendReportItem(
                    blend_mode=blend_mode.value,
                    output_path=output_path,
                    metrics_path=metrics_path,
                    metrics=metrics.to_dict(),
                )
            )

        sweep_items: list[BlendReportItem] = []
        for sweep_label, sweep_params in build_parameter_sweeps(case.definition):
            sweep_dir = case_root / "sweeps" / sweep_label
            response = _invoke_render(
                api_client,
                surface_rgba=case.surface_rgba,
                artwork_rgba=case.artwork_rgba,
                quad=case.quad,
                params=sweep_params,
                blend_mode=sweep_params.recommended_blend,
                diagnostics=False,
            )
            if response.status_code != 200:
                raise RuntimeError(
                    f"Benchmark sweep failed for {case.definition.case_id} / {sweep_label}: {response.error_payload}"
                )

            output_path = sweep_dir / "output.png"
            _save_rgba_png(output_path, response.output_rgba)
            metrics = evaluate_output(
                surface_rgba=case.surface_rgba,
                output_rgba=response.output_rgba,
                mask_rgba_or_rgb=hard_mask,
                runtime_ms=response.runtime_ms,
                known_failures=case.definition.known_failures,
            )
            metrics_path = sweep_dir / "metrics.json"
            write_metrics_json(metrics_path, metrics)
            aggregate_rows.append(
                {
                    "case_id": case.definition.case_id,
                    "kind": "sweep",
                    "label": sweep_label,
                    **metrics.to_dict(),
                }
            )
            sweep_items.append(
                BlendReportItem(
                    blend_mode=sweep_label,
                    output_path=output_path,
                    metrics_path=metrics_path,
                    metrics=metrics.to_dict(),
                )
            )

        sheet_path = sheets_root / f"{case.definition.case_id}.png"
        case_report = CaseReportItem(
            case_id=case.definition.case_id,
            title=case.definition.title,
            category=case.definition.category,
            surface_path=surface_path,
            artwork_path=artwork_path,
            sheet_path=sheet_path,
            blend_items=blend_items,
            sweep_items=sweep_items,
            known_failures=list(case.definition.known_failures),
            supported_in_v1=case.definition.supported_in_v1,
        )
        render_case_sheet(case_report)
        case_reports.append(case_report)

    csv_path = metrics_root / "summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "case_id",
                "kind",
                "label",
                "luminance_ssim",
                "clipping_ratio",
                "histogram_drift",
                "edge_continuity",
                "runtime_ms",
                "failure_flags",
            ],
        )
        writer.writeheader()
        for row in aggregate_rows:
            serializable = row.copy()
            serializable["failure_flags"] = ";".join(row["failure_flags"])
            writer.writerow(serializable)

    metrics_json_path = metrics_root / "summary.json"
    metrics_json_path.write_text(json.dumps(aggregate_rows, indent=2), encoding="utf-8")

    avg_runtime = float(np.mean([row["runtime_ms"] for row in aggregate_rows])) if aggregate_rows else 0.0
    avg_ssim = float(np.mean([row["luminance_ssim"] for row in aggregate_rows])) if aggregate_rows else 0.0
    avg_edge = float(np.mean([row["edge_continuity"] for row in aggregate_rows])) if aggregate_rows else 0.0
    flagged = sum(1 for row in aggregate_rows if row["failure_flags"])
    summary = {
        "total_cases": len(case_reports),
        "total_renders": len(aggregate_rows),
        "avg_runtime_ms": avg_runtime,
        "avg_luminance_ssim": avg_ssim,
        "avg_edge_continuity": avg_edge,
        "flagged_renders": flagged,
    }
    write_html_report(results_root / "report.html", case_reports, summary)
    print(f"Synthetic benchmark completed. Report: {results_root / 'report.html'}")


if __name__ == "__main__":
    main()
