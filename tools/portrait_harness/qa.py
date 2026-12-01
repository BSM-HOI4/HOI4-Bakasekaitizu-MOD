"""Deterministic QA checks, Win95-style stage comparison sheets, and offline HTML review galleries."""

from __future__ import annotations

import html
import io
import json
import os
import struct
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .cache import atomic_write_bytes, sha256_bytes
from .genspark_client import GensparkClient, GensparkError
from .image_ops import (
    ADVISOR_SIZE,
    NATIVE_SIZE,
    _flattened_pixels,
    apply_bsm_retro_profile,
    generate_background,
)
from .models import PortraitJob, QACheck, QAReport
from .presets import VLM_QA_PROMPT

GRAY = "#c0c0c0"
WHITE = "#ffffff"
NAVY = "#000080"
STATUS_COLORS = {"PASS": "#16794c", "WARN": "#9a6700", "FAIL": "#b42318"}


def _font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for candidate in (
        "/System/Library/Fonts/Geneva.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def _checkerboard(size: tuple[int, int], tile: int = 8) -> Image.Image:
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    grid = ((xx // tile) + (yy // tile)) % 2
    arr = np.where(grid[:, :, None] == 0, 210, 172).astype(np.uint8)
    rgb = np.repeat(arr, 3, axis=2)
    return Image.fromarray(rgb, mode="RGB")


def _composite_checker(img: Image.Image) -> Image.Image:
    rgba = img.convert("RGBA")
    bg = _checkerboard(rgba.size).convert("RGBA")
    return Image.alpha_composite(bg, rgba).convert("RGB")


def _color_count(img: Image.Image) -> int:
    return len({p[:3] for p in _flattened_pixels(img.convert("RGBA")) if p[3] > 0})


def evaluate_portrait_run(
    *,
    job: PortraitJob,
    source_img: Image.Image,
    source_info: dict[str, Any],
    cutout_img: Image.Image,
    clean_img: Image.Image,
    bsm_img: Image.Image | None,
    small_img: Image.Image | None,
    compose_meta: dict[str, Any],
    export_paths: dict[str, str],
    genspark_client: GensparkClient | None = None,
) -> QAReport:
    """Run all 12 deterministic QA checks (plus optional VLM check) on a portrait run."""
    checks: list[QACheck] = []

    # 1. Large portrait dimensions
    large_ok = clean_img.size == NATIVE_SIZE and (bsm_img is None or bsm_img.size == NATIVE_SIZE)
    checks.append(
        QACheck(
            name="dimensions_large",
            status="PASS" if large_ok else "FAIL",
            value=list(clean_img.size),
            expected="156x210",
            message="Large clean/bsm portraits are exact 156x210"
            if large_ok
            else f"Unexpected large size: {clean_img.size}",
        )
    )

    # 2. Small advisor dimensions
    if small_img is None:
        checks.append(
            QACheck(
                name="dimensions_small",
                status="PASS",
                value=None,
                expected="65x67 (disabled)",
                message="Small advisor generation disabled in job",
            )
        )
    else:
        sm_ok = small_img.size == ADVISOR_SIZE
        checks.append(
            QACheck(
                name="dimensions_small",
                status="PASS" if sm_ok else "FAIL",
                value=list(small_img.size),
                expected="65x67",
                message="Small advisor portrait is 65x67"
                if sm_ok
                else f"Unexpected small size: {small_img.size}",
            )
        )

    # 3. Export format roundtrip
    roundtrip_errors: list[str] = []
    verified_count = 0
    for key, path_str in export_paths.items():
        path = Path(path_str)
        if not path.is_file() or path.stat().st_size == 0:
            roundtrip_errors.append(f"missing:{key}")
            continue
        raw = path.read_bytes()
        try:
            with Image.open(io.BytesIO(raw)) as reopened:
                expected_size = ADVISOR_SIZE if "small" in key else NATIVE_SIZE
                if reopened.size != expected_size:
                    roundtrip_errors.append(f"size:{key}={reopened.size}")
            if path.suffix.lower() == ".dds":
                if raw[:4] != b"DDS " or struct.unpack_from("<I", raw, 88)[0] != 32:
                    roundtrip_errors.append(f"dds_header:{key}")
            verified_count += 1
        except Exception as exc:
            roundtrip_errors.append(f"decode:{key}:{exc}")

    checks.append(
        QACheck(
            name="format_roundtrip",
            status="PASS" if (not roundtrip_errors and verified_count > 0) else "FAIL",
            value={"verified_files": verified_count, "errors": roundtrip_errors},
            expected="All exported PNG/DDS/TGA decode cleanly with exact dimensions",
            message=f"Verified {verified_count} exported files"
            if not roundtrip_errors
            else f"Roundtrip errors: {roundtrip_errors}",
        )
    )

    # 4. Large alpha integrity
    clean_alpha = np.asarray(clean_img.convert("RGBA").getchannel("A"))
    min_large_alpha = int(clean_alpha.min())
    checks.append(
        QACheck(
            name="alpha_large",
            status="PASS" if min_large_alpha == 255 else "FAIL",
            value=min_large_alpha,
            expected="min_alpha == 255",
            message="Large portrait background/alpha is fully opaque"
            if min_large_alpha == 255
            else f"Unexpected transparency in large portrait: min_alpha={min_large_alpha}",
        )
    )

    # 5. Small advisor alpha corners & frame occupancy
    if small_img is None:
        checks.append(
            QACheck(
                name="alpha_small",
                status="PASS",
                value=None,
                expected="transparent corners (disabled)",
                message="Small advisor generation disabled in job",
            )
        )
    else:
        sm_alpha = np.asarray(small_img.convert("RGBA").getchannel("A"))
        corners = [
            int(sm_alpha[0, 0]),
            int(sm_alpha[0, -1]),
            int(sm_alpha[-1, 0]),
            int(sm_alpha[-1, -1]),
        ]
        opaque_ratio = float(np.mean(sm_alpha > 128))
        sm_alpha_ok = max(corners) == 0 and 0.35 <= opaque_ratio <= 0.90
        checks.append(
            QACheck(
                name="alpha_small",
                status="PASS" if sm_alpha_ok else "WARN",
                value={"corners": corners, "opaque_ratio": round(opaque_ratio, 3)},
                expected="corners==0 and 0.35<=opaque_ratio<=0.90",
                message=f"Small advisor transparent corners intact (opaque {opaque_ratio:.1%})"
                if sm_alpha_ok
                else f"Check small advisor alpha: corners={corners}, opaque={opaque_ratio:.1%}",
            )
        )

    # 6. Foreground coverage
    cov = float(compose_meta["foreground_coverage"])
    if 0.28 <= cov <= 0.90:
        cov_status = "PASS"
    elif 0.18 <= cov <= 0.95:
        cov_status = "WARN"
    else:
        cov_status = "FAIL"
    checks.append(
        QACheck(
            name="foreground_coverage",
            status=cov_status,
            value=cov,
            expected="0.28 <= coverage <= 0.90",
            message=f"Foreground occupies {cov:.1%} of portrait frame",
        )
    )

    # 7. Headroom
    headroom = float(compose_meta["headroom_ratio"])
    if 0.02 <= headroom <= 0.22:
        hr_status = "PASS"
    elif 0.005 <= headroom <= 0.30:
        hr_status = "WARN"
    else:
        hr_status = "FAIL"
    checks.append(
        QACheck(
            name="headroom",
            status=hr_status,
            value=headroom,
            expected="0.02 <= headroom_ratio <= 0.22",
            message=f"Top headroom ratio is {headroom:.3f}",
        )
    )

    # 8. Bottom anchor (no floating torso when anchor_bottom=True)
    bottom_gap = int(compose_meta["bottom_gap_px_master"])
    if job.framing.anchor_bottom:
        ba_status = "PASS" if bottom_gap <= 6 else ("WARN" if bottom_gap <= 24 else "FAIL")
    else:
        ba_status = "PASS"
    checks.append(
        QACheck(
            name="bottom_anchor",
            status=ba_status,
            value=bottom_gap,
            expected="bottom_gap_px_master <= 6 when anchor_bottom=True",
            message=f"Bottom gap at 4x master is {bottom_gap}px",
        )
    )

    # 9. Colorization chroma check
    clean_arr = np.asarray(clean_img.convert("RGB"), dtype=np.float32)
    cutout_small = cutout_img.convert("RGBA").resize(NATIVE_SIZE, Image.Resampling.BILINEAR)
    fg_mask = np.asarray(cutout_small.getchannel("A")) > 64
    if not np.any(fg_mask):
        fg_mask = np.ones((NATIVE_SIZE[1], NATIVE_SIZE[0]), dtype=bool)
    fg_rgb = clean_arr[fg_mask]
    fg_mean_chroma = float(np.mean(np.max(fg_rgb, axis=1) - np.min(fg_rgb, axis=1)))
    if job.style_preset == "passthrough":
        col_status = "PASS"
        col_msg = f"Passthrough style preserved (mean chroma {fg_mean_chroma:.1f})"
    elif source_info["is_grayscale"]:
        if fg_mean_chroma >= 10.0:
            col_status = "PASS"
        elif fg_mean_chroma >= 5.0:
            col_status = "WARN"
        else:
            col_status = "FAIL"
        col_msg = f"Grayscale input colorized to foreground mean chroma {fg_mean_chroma:.1f}"
    else:
        col_status = "PASS" if fg_mean_chroma >= 6.0 else "WARN"
        col_msg = f"Color input foreground mean chroma {fg_mean_chroma:.1f}"
    checks.append(
        QACheck(
            name="colorization_chroma",
            status=col_status,
            value=round(fg_mean_chroma, 2),
            expected=">= 10.0 for colorized portraits",
            message=col_msg,
        )
    )

    # 10. Edge halo check on cutout semi-transparent rim vs core
    cut_arr = np.asarray(cutout_img.convert("RGBA"), dtype=np.float32)
    cut_a = cut_arr[:, :, 3]
    rim = (cut_a >= 30) & (cut_a <= 190)
    core = cut_a >= 240
    if np.any(rim) and np.any(core):
        rim_lum = float(np.mean(0.299 * cut_arr[rim, 0] + 0.587 * cut_arr[rim, 1] + 0.114 * cut_arr[rim, 2]))
        core_lum = float(np.mean(0.299 * cut_arr[core, 0] + 0.587 * cut_arr[core, 1] + 0.114 * cut_arr[core, 2]))
        halo_delta = abs(rim_lum - core_lum)
        halo_status = "PASS" if halo_delta < 95.0 else "WARN"
    else:
        halo_delta = 0.0
        halo_status = "PASS"
    checks.append(
        QACheck(
            name="edge_halo",
            status=halo_status,
            value=round(halo_delta, 2),
            expected="rim vs core luminance delta < 95",
            message=f"Cutout rim-to-core luminance delta is {halo_delta:.1f}",
        )
    )

    # 11. Background match at upper corners
    if job.background_preset != "custom":
        ref_bg = np.asarray(
            generate_background(job.background_preset, size=NATIVE_SIZE).convert("RGB"),
            dtype=np.float32,
        )
        tl_diff = float(np.mean(np.abs(clean_arr[2:10, 2:10] - ref_bg[2:10, 2:10])))
        tr_diff = float(np.mean(np.abs(clean_arr[2:10, -10:-2] - ref_bg[2:10, -10:-2])))
        corner_diff = min(tl_diff, tr_diff)
        bg_status = "PASS" if corner_diff < 18.0 else ("WARN" if corner_diff < 35.0 else "FAIL")
        bg_msg = f"Upper corner diff vs {job.background_preset} reference is {corner_diff:.1f}"
    else:
        corner_diff = 0.0
        bg_status = "PASS"
        bg_msg = "Custom background used"
    checks.append(
        QACheck(
            name="background_match",
            status=bg_status,
            value=round(corner_diff, 2),
            expected="< 18.0 RGB MAE at upper corners",
            message=bg_msg,
        )
    )

    # 12. BSM retro quantization check
    if bsm_img is not None:
        colors_used = _color_count(bsm_img)
        expected_bsm = apply_bsm_retro_profile(clean_img)
        exact_match = sha256_bytes(bsm_img.tobytes()) == sha256_bytes(expected_bsm.tobytes())
        bsm_ok = colors_used <= 256 and exact_match
        checks.append(
            QACheck(
                name="bsm_retro_profile",
                status="PASS" if bsm_ok else "FAIL",
                value={"colors_used": colors_used, "exact_match": exact_match},
                expected="colors <= 256 and exact r104x140_c256_fs parity",
                message=f"BSM retro profile verified ({colors_used} RGB colors, exact={exact_match})"
                if bsm_ok
                else f"BSM mismatch: colors={colors_used}, exact={exact_match}",
            )
        )
    else:
        colors_used = _color_count(clean_img)
        checks.append(
            QACheck(
                name="bsm_retro_profile",
                status="PASS",
                value={"colors_used": colors_used, "enabled": False},
                expected="BSM retro disabled in job",
                message="BSM retro quantization disabled in job",
            )
        )

    # Optional VLM QA
    vlm_review: dict[str, Any] | None = None
    if job.vlm_qa and genspark_client is not None and not job.dry_run:
        primary_path_str = export_paths.get(f"{job.primary_variant}_png") or next(iter(export_paths.values()), None)
        if primary_path_str:
            try:
                res = genspark_client.analyze_qa(
                    source_path=Path(job.input_path),
                    final_path=Path(primary_path_str),
                    prompt=VLM_QA_PROMPT,
                    dry_run=False,
                )
                vlm_review = {"status": "ok", "payload": res.payload}
            except GensparkError as exc:
                vlm_review = {"status": "error", "message": str(exc)}
                checks.append(
                    QACheck(
                        name="vlm_qa",
                        status="WARN",
                        value="error",
                        expected="VLM JSON review",
                        message=f"VLM QA skipped/errored: {exc}",
                    )
                )

    statuses = {c.status for c in checks}
    overall = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    metrics = {
        "source_size": [source_info["width"], source_info["height"]],
        "source_is_grayscale": source_info["is_grayscale"],
        "source_mean_chroma": source_info["mean_chroma"],
        "final_fg_mean_chroma": round(fg_mean_chroma, 2),
        "foreground_coverage": cov,
        "headroom_ratio": headroom,
        "bottom_gap_px_master": bottom_gap,
        "bsm_colors_used": colors_used,
        "corner_bg_mae": round(corner_diff, 2),
        "halo_delta": round(halo_delta, 2),
    }
    return QAReport(
        overall_status=overall,
        checks=checks,
        metrics=metrics,
        vlm_review=vlm_review,
    )


def _draw_panel(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    *,
    x: int,
    y: int,
    label: str,
    image: Image.Image,
    box_w: int = 156,
    box_h: int = 210,
) -> None:
    f12 = _font(12)
    draw.text((x, y - 18), label, fill="black", font=f12)
    draw.rectangle((x - 2, y - 2, x + box_w + 1, y + box_h + 1), fill="white", outline="#808080")
    contained = image.copy()
    contained.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
    px = x + (box_w - contained.width) // 2
    py = y + (box_h - contained.height) // 2
    if contained.mode == "RGBA":
        canvas.paste(contained, (px, py), contained.getchannel("A"))
    else:
        canvas.paste(contained, (px, py))


def _crop_face_zoom(img: Image.Image, target_size: tuple[int, int] = (156, 156)) -> Image.Image:
    w, h = img.size
    crop = img.crop((int(w * 0.22), int(h * 0.05), int(w * 0.78), int(h * 0.52)))
    return crop.resize(target_size, Image.Resampling.NEAREST)


def build_stage_strip(
    *,
    output_path: Path,
    job: PortraitJob,
    source_img: Image.Image,
    ingested_img: Image.Image,
    cutout_img: Image.Image,
    stylized_img: Image.Image,
    clean_img: Image.Image,
    bsm_img: Image.Image | None,
    small_img: Image.Image | None,
    qa_report: QAReport,
    repo_root: Path,
) -> Path:
    """Render Win95/lab-style multi-stage visual review strip with BSM reference lineup."""
    width, height = 1280, 648
    canvas = Image.new("RGB", (width, height), GRAY)
    draw = ImageDraw.Draw(canvas)
    f14 = _font(14)
    f12 = _font(12)

    # Top Win95 bar
    draw.rectangle((2, 2, width - 3, 28), fill=NAVY)
    draw.text(
        (10, 6),
        f"PORTRAIT HARNESS / {job.job_id} / {job.pipeline_order} / {job.backend} / {job.style_preset}",
        fill=WHITE,
        font=f14,
    )

    badge_color = STATUS_COLORS.get(qa_report.overall_status, "#333333")
    draw.rectangle((width - 130, 34, width - 14, 58), fill=badge_color, outline="black")
    draw.text((width - 118, 39), f"QA: {qa_report.overall_status}", fill=WHITE, font=f14)
    draw.text(
        (12, 38),
        f"Subject: {job.character_name or job.output_basename} ({job.country_tag or 'N/A'})   Bg: {job.background_preset}",
        fill="black",
        font=f12,
    )

    # Row 1: 7 stages across
    row1_y = 84
    panels: list[tuple[str, Image.Image, int, int]] = [
        ("1. Source", source_img.convert("RGB"), 156, 210),
        ("2. Ingest", ingested_img.convert("RGB"), 156, 210),
        ("3. Cutout (matte)", _composite_checker(cutout_img), 156, 210),
        ("4. Stylized", _composite_checker(stylized_img), 156, 210),
        ("5. Clean 156x210", clean_img.convert("RGB"), 156, 210),
        ("6. BSM 104x140 256c", (bsm_img or clean_img).convert("RGB"), 156, 210),
    ]
    x_cursor = 14
    for label, img, bw, bh in panels:
        _draw_panel(canvas, draw, x=x_cursor, y=row1_y, label=label, image=img, box_w=bw, box_h=bh)
        x_cursor += bw + 14

    if small_img is not None:
        sm_preview = _composite_checker(
            small_img.resize((small_img.width * 2, small_img.height * 2), Image.Resampling.NEAREST)
        )
        _draw_panel(canvas, draw, x=x_cursor, y=row1_y, label="7. Small 65x67 (2x)", image=sm_preview, box_w=130, box_h=134)

    # Row 2 Left: 3x Face zoom (Source vs Clean vs BSM)
    row2_y = 358
    draw.text((14, row2_y - 42), "FACE DETAIL COMPARISON (NEAREST ZOOM)", fill="black", font=f12)
    face_items = [
        ("Source Face", _crop_face_zoom(ingested_img.convert("RGB"), (144, 144))),
        ("Clean Face", _crop_face_zoom(clean_img.convert("RGB"), (144, 144))),
        ("BSM Face", _crop_face_zoom((bsm_img or clean_img).convert("RGB"), (144, 144))),
    ]
    fx = 14
    for label, fimg in face_items:
        _draw_panel(canvas, draw, x=fx, y=row2_y, label=label, image=fimg, box_w=144, box_h=144)
        fx += 158

    # Row 2 Right: In-Mod BSM Context Lineup (neighbors from documents/portrait_experiment/originals/)
    lineup_x = 540
    draw.text((lineup_x, row2_y - 42), "BSM IN-MOD CONTEXT LINEUP (156x210)", fill="black", font=f12)
    ref_candidates = [
        ("Ref: Kido (BSM)", repo_root / "documents/portrait_experiment/originals/kido.decoded.png"),
        ("Generated (BSM)", None),
        ("Ref: Pavel (BSM)", repo_root / "documents/portrait_experiment/originals/pavel.decoded.png"),
        ("Ref: Napoleon (BSM)", repo_root / "documents/portrait_experiment/originals/napoleon.decoded.png"),
    ]
    lx = lineup_x
    for label, ref_path in ref_candidates:
        if ref_path is None:
            item_img = (bsm_img or clean_img).convert("RGB")
        elif ref_path.is_file():
            with Image.open(ref_path) as ref_src:
                item_img = apply_bsm_retro_profile(ref_src).convert("RGB")
        else:
            continue
        _draw_panel(canvas, draw, x=lx, y=row2_y, label=label, image=item_img, box_w=156, box_h=210)
        lx += 172

    # Bottom metrics summary
    m = qa_report.metrics
    summary_y = 524
    draw.rectangle((14, summary_y, 514, 628), fill="#dcdcdc", outline="#808080")
    lines = [
        f"Source: {m['source_size'][0]}x{m['source_size'][1]}  gray={m['source_is_grayscale']}  chroma={m['source_mean_chroma']} -> {m['final_fg_mean_chroma']}",
        f"Framing: cov={m['foreground_coverage']:.1%}  headroom={m['headroom_ratio']:.3f}  bottom_gap={m['bottom_gap_px_master']}px",
        f"Style: BSM colors={m['bsm_colors_used']}  bg_MAE={m['corner_bg_mae']}  halo_delta={m['halo_delta']}",
        "Checks: " + " | ".join(f"{c.name}:{c.status}" for c in qa_report.checks[:4]),
        "        " + " | ".join(f"{c.name}:{c.status}" for c in qa_report.checks[4:8]),
    ]
    for idx, line in enumerate(lines):
        draw.text((22, summary_y + 8 + idx * 18), line, fill="black", font=f12)

    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    atomic_write_bytes(output_path, buf.getvalue())
    return output_path


def build_order_comparison_sheet(
    *,
    output_path: Path,
    job_id: str,
    cutout_first_dir: Path,
    colorize_first_dir: Path,
) -> Path:
    """Create side-by-side comparison PNG between cutout_first and colorize_first orders."""
    width, height = 1080, 560
    canvas = Image.new("RGB", (width, height), GRAY)
    draw = ImageDraw.Draw(canvas)
    f14 = _font(14)
    f12 = _font(12)

    draw.rectangle((2, 2, width - 3, 28), fill=NAVY)
    draw.text((10, 6), f"PIPELINE ORDER COMPARISON / {job_id} / cutout_first vs colorize_first", fill=WHITE, font=f14)

    for row_idx, (order_label, run_dir) in enumerate(
        [("cutout_first", cutout_first_dir), ("colorize_first", colorize_first_dir)]
    ):
        y = 66 + row_idx * 244
        draw.text((14, y + 60), order_label, fill="black", font=f14)
        qa_path = run_dir / "qa_report.json"
        if qa_path.is_file():
            qa_data = json.loads(qa_path.read_text(encoding="utf-8"))
            draw.text((14, y + 84), f"QA: {qa_data.get('overall_status', '?')}", fill=STATUS_COLORS.get(qa_data.get("overall_status", ""), "black"), font=f12)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        exports = manifest.get("exports", {})
        items = [
            ("Cutout", run_dir / "stages/02_cutout.png", True),
            ("Stylized", run_dir / "stages/04_stylized.png", True),
            ("Clean 156x210", Path(exports["clean_png"]), False),
            ("BSM 156x210", Path(exports["bsm_png"]) if "bsm_png" in exports else Path(exports["clean_png"]), False),
        ]
        x = 170
        for cap, p, checker in items:
            if p.is_file():
                with Image.open(p) as im:
                    shown = _composite_checker(im) if checker else im.convert("RGB")
                _draw_panel(canvas, draw, x=x, y=y, label=cap, image=shown, box_w=156, box_h=210)
            x += 174
        sm_path = Path(exports["small_png"]) if "small_png" in exports else None
        if sm_path and sm_path.is_file():
            with Image.open(sm_path) as sm:
                sm_2x = _composite_checker(sm.resize((sm.width * 2, sm.height * 2), Image.Resampling.NEAREST))
            _draw_panel(canvas, draw, x=x, y=y, label="Small 2x", image=sm_2x, box_w=130, box_h=134)

    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    atomic_write_bytes(output_path, buf.getvalue())
    return output_path


def build_html_gallery(
    *,
    output_path: Path,
    title: str,
    runs: list[dict[str, Any]],
) -> Path:
    """Generate a self-contained offline HTML review gallery (no external network resources)."""
    cards_html: list[str] = []
    for run in runs:
        run_dir = Path(run["run_dir"])
        rel_prefix = Path(os.path.relpath(run_dir.resolve(), output_path.parent.resolve())).as_posix()
        qa = run.get("qa") or {}
        overall = qa.get("overall_status", "UNKNOWN")
        exports = run.get("exports", {})
        clean_rel = Path(exports.get("clean_png", "")).name
        bsm_rel = Path(exports.get("bsm_png", "")).name
        small_rel = Path(exports.get("small_png", "")).name
        strip_src = f"{rel_prefix}/review/stage_strip.png"
        clean_src = f"{rel_prefix}/exports/{clean_rel}" if clean_rel else ""
        bsm_src = f"{rel_prefix}/exports/{bsm_rel}" if bsm_rel else clean_src
        small_src = f"{rel_prefix}/exports/{small_rel}" if small_rel else ""

        checks_rows = "".join(
            f"<tr><td>{html.escape(c['name'])}</td>"
            f"<td class='st-{html.escape(c['status'])}'>{html.escape(c['status'])}</td>"
            f"<td>{html.escape(str(c['message']))}</td></tr>"
            for c in qa.get("checks", [])
        )
        snippets = run.get("snippets", {})
        gfx_snip = html.escape(snippets.get("gfx", ""))
        char_snip = html.escape(snippets.get("character", ""))

        cards_html.append(
            f"""
            <section class="card">
              <div class="card-head">
                <h2>{html.escape(run['job']['job_id'])} — {html.escape(run['job'].get('character_name') or run['job']['output_basename'])}</h2>
                <span class="badge st-{html.escape(overall)}">{html.escape(overall)}</span>
              </div>
              <div class="meta">
                Order: <code>{html.escape(run['job']['pipeline_order'])}</code> |
                Backend: <code>{html.escape(run['job']['backend'])}</code> |
                Style: <code>{html.escape(run['job']['style_preset'])}</code> |
                Background: <code>{html.escape(run['job']['background_preset'])}</code>
              </div>
              <div class="preview-row">
                <figure><img class="portrait-img" data-clean="{html.escape(clean_src)}" data-bsm="{html.escape(bsm_src)}" src="{html.escape(bsm_src)}" alt="portrait"><figcaption>Large 156x210</figcaption></figure>
                {f'<figure><img class="small-img" src="{html.escape(small_src)}" alt="small"><figcaption>Small 65x67</figcaption></figure>' if small_src else ''}
              </div>
              <div class="strip-wrap">
                <img class="strip-img" src="{html.escape(strip_src)}" alt="stage strip">
              </div>
              <details>
                <summary>QA Checks ({len(qa.get('checks', []))})</summary>
                <table><thead><tr><th>Check</th><th>Status</th><th>Detail</th></tr></thead><tbody>{checks_rows}</tbody></table>
              </details>
              <details>
                <summary>HOI4 Script Snippets (.gfx / character)</summary>
                <pre>{gfx_snip}</pre>
                <pre>{char_snip}</pre>
              </details>
            </section>
            """
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #c0c0c0; color: #111; margin: 16px; }}
  .topbar {{ background: #000080; color: #fff; padding: 10px 14px; font-weight: 700; display: flex; justify-content: space-between; align-items: center; }}
  .controls {{ background: #dcdcdc; border: 1px solid #808080; padding: 8px 12px; margin: 10px 0 16px; display: flex; gap: 16px; flex-wrap: wrap; align-items: center; }}
  .card {{ background: #e8e8e8; border: 2px solid #808080; padding: 14px; margin-bottom: 18px; }}
  .card-head {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #999; padding-bottom: 6px; }}
  .card-head h2 {{ margin: 0; font-size: 16px; }}
  .meta {{ font-size: 13px; color: #333; margin: 8px 0; }}
  .preview-row {{ display: flex; gap: 20px; align-items: flex-end; margin: 10px 0; }}
  figure {{ margin: 0; background: #fff; padding: 6px; border: 1px solid #808080; text-align: center; }}
  figcaption {{ font-size: 11px; margin-top: 4px; color: #444; }}
  .portrait-img {{ width: 156px; height: 210px; image-rendering: pixelated; }}
  .small-img {{ width: 65px; height: 67px; background: repeating-conic-gradient(#d4d4d4 0% 25%, #b4b4b4 0% 50%) 50% / 12px 12px; }}
  .strip-img {{ max-width: 100%; height: auto; border: 1px solid #808080; margin-top: 8px; }}
  .badge {{ padding: 3px 10px; font-weight: 700; color: #fff; font-size: 12px; }}
  .st-PASS {{ background: #16794c; color: #fff; font-weight: 700; }}
  .st-WARN {{ background: #9a6700; color: #fff; font-weight: 700; }}
  .st-FAIL {{ background: #b42318; color: #fff; font-weight: 700; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 12px; background: #fff; }}
  th, td {{ border: 1px solid #bbb; padding: 4px 8px; text-align: left; }}
  pre {{ background: #1b1b1b; color: #e5e5e5; padding: 8px; overflow-x: auto; font-size: 12px; }}
  details {{ margin-top: 10px; }}
</style>
</head>
<body>
<div class="topbar"><span>{html.escape(title)}</span><span>OFFLINE PORTRAIT HARNESS GALLERY</span></div>
<div class="controls">
  <label>Zoom:
    <select id="zoomSel">
      <option value="1" selected>1x (156x210)</option>
      <option value="2">2x (312x420)</option>
      <option value="4">4x (624x840)</option>
    </select>
  </label>
  <label>Rendering:
    <select id="renderSel">
      <option value="pixelated" selected>Nearest (Pixelated)</option>
      <option value="auto">Smooth (Browser)</option>
    </select>
  </label>
  <label>Variant:
    <select id="variantSel">
      <option value="bsm" selected>BSM (104x140 256c FS)</option>
      <option value="clean">Clean (156x210)</option>
    </select>
  </label>
</div>
{''.join(cards_html)}
<script>
const zoomSel = document.getElementById('zoomSel');
const renderSel = document.getElementById('renderSel');
const variantSel = document.getElementById('variantSel');
function updateView() {{
  const z = Number(zoomSel.value);
  const r = renderSel.value;
  const v = variantSel.value;
  document.querySelectorAll('.portrait-img').forEach(img => {{
    img.style.width = (156 * z) + 'px';
    img.style.height = (210 * z) + 'px';
    img.style.imageRendering = r;
    img.src = v === 'bsm' ? img.dataset.bsm : img.dataset.clean;
  }});
  document.querySelectorAll('.small-img').forEach(img => {{
    img.style.width = (65 * z) + 'px';
    img.style.height = (67 * z) + 'px';
    img.style.imageRendering = r;
  }});
}}
zoomSel.addEventListener('change', updateView);
renderSel.addEventListener('change', updateView);
variantSel.addEventListener('change', updateView);
</script>
</body>
</html>
"""
    atomic_write_bytes(output_path, doc.encode("utf-8"))
    return output_path
