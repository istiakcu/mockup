from __future__ import annotations

from dataclasses import dataclass
import html
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


@dataclass(slots=True)
class BlendReportItem:
    blend_mode: str
    output_path: Path
    metrics_path: Path
    metrics: dict


@dataclass(slots=True)
class CaseReportItem:
    case_id: str
    title: str
    category: str
    surface_path: Path
    artwork_path: Path
    sheet_path: Path
    blend_items: list[BlendReportItem]
    sweep_items: list[BlendReportItem]
    known_failures: list[str]
    supported_in_v1: bool


def _thumbnail(path: Path, size: tuple[int, int]) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    image.thumbnail(size)
    canvas = Image.new("RGBA", size, (12, 16, 22, 255))
    offset = ((size[0] - image.width) // 2, (size[1] - image.height) // 2)
    canvas.paste(image, offset, image)
    return canvas


def render_case_sheet(case: CaseReportItem) -> None:
    font = ImageFont.load_default()
    card_w, card_h = 300, 210
    margin = 18
    columns = 3
    rows = 3
    sheet = Image.new(
        "RGBA",
        (margin + columns * (card_w + margin), margin + rows * (card_h + 48) + margin),
        (8, 11, 16, 255),
    )
    draw = ImageDraw.Draw(sheet)

    panels = [
        ("Surface", case.surface_path),
        ("Artwork", case.artwork_path),
    ] + [(item.blend_mode, item.output_path) for item in case.blend_items[:7]]

    for index, (label, path) in enumerate(panels[:9]):
        col = index % columns
        row = index // columns
        x = margin + col * (card_w + margin)
        y = margin + row * (card_h + 48)
        draw.rounded_rectangle((x, y, x + card_w, y + card_h + 30), radius=16, fill=(17, 23, 34, 255), outline=(36, 50, 71, 255))
        thumb = _thumbnail(path, (card_w - 20, card_h - 20))
        sheet.paste(thumb, (x + 10, y + 10), thumb)
        draw.text((x + 12, y + card_h + 12), label, font=font, fill=(240, 244, 250, 255))

    case.sheet_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(case.sheet_path)


def write_html_report(report_path: Path, cases: list[CaseReportItem], summary: dict) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    cards: list[str] = []
    for case in cases:
        blend_rows = []
        for item in case.blend_items:
            metrics = item.metrics
            blend_rows.append(
                "<tr>"
                f"<td>{html.escape(item.blend_mode)}</td>"
                f"<td>{metrics['luminance_ssim']:.3f}</td>"
                f"<td>{metrics['clipping_ratio']:.3f}</td>"
                f"<td>{metrics['histogram_drift']:.3f}</td>"
                f"<td>{metrics['edge_continuity']:.3f}</td>"
                f"<td>{metrics['runtime_ms']:.1f}</td>"
                f"<td>{html.escape(', '.join(metrics['failure_flags']) or 'none')}</td>"
                "</tr>"
            )

        cards.append(
            "<section class='case-card'>"
            f"<h2>{html.escape(case.title)}</h2>"
            f"<p class='meta'>{html.escape(case.category)} | supported_in_v1={str(case.supported_in_v1).lower()} | known_failures={html.escape(', '.join(case.known_failures) or 'none')}</p>"
            f"<img class='sheet' src='{html.escape(case.sheet_path.relative_to(report_path.parent).as_posix())}' alt='{html.escape(case.title)} sheet' />"
            "<table>"
            "<thead><tr><th>Blend</th><th>L-SSIM</th><th>Clip</th><th>Hist Drift</th><th>Edge</th><th>Runtime ms</th><th>Flags</th></tr></thead>"
            f"<tbody>{''.join(blend_rows)}</tbody>"
            "</table>"
            "</section>"
        )

    html_body = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Projecraft Synthetic Benchmark Report</title>
  <style>
    body {{ background:#0a0f16; color:#eff3f8; font-family:Arial, sans-serif; margin:0; padding:32px; }}
    h1, h2 {{ margin:0 0 10px; }}
    .summary {{ background:#121926; border:1px solid #243247; border-radius:18px; padding:20px; margin-bottom:24px; }}
    .summary-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; }}
    .summary-card {{ background:#182131; border-radius:12px; padding:12px; }}
    .case-card {{ background:#121926; border:1px solid #243247; border-radius:18px; padding:20px; margin-bottom:24px; }}
    .meta {{ color:#9eb0c8; margin:0 0 12px; }}
    .sheet {{ width:100%; max-width:960px; border-radius:12px; border:1px solid #243247; margin-bottom:16px; }}
    table {{ width:100%; border-collapse:collapse; }}
    th, td {{ border-bottom:1px solid #243247; padding:8px 10px; text-align:left; font-size:14px; vertical-align:top; }}
    th {{ color:#9ed0ff; }}
  </style>
</head>
<body>
  <section class="summary">
    <h1>Projecraft Synthetic Benchmark Report</h1>
    <p>Generated locally against the current compositor API.</p>
    <div class="summary-grid">
      <div class="summary-card"><strong>Total cases</strong><br />{summary['total_cases']}</div>
      <div class="summary-card"><strong>Total renders</strong><br />{summary['total_renders']}</div>
      <div class="summary-card"><strong>Avg runtime</strong><br />{summary['avg_runtime_ms']:.1f} ms</div>
      <div class="summary-card"><strong>Avg L-SSIM</strong><br />{summary['avg_luminance_ssim']:.3f}</div>
      <div class="summary-card"><strong>Avg edge continuity</strong><br />{summary['avg_edge_continuity']:.3f}</div>
      <div class="summary-card"><strong>Flagged renders</strong><br />{summary['flagged_renders']}</div>
    </div>
  </section>
  {''.join(cards)}
</body>
</html>
"""
    report_path.write_text(html_body, encoding="utf-8")
    (report_path.parent / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
