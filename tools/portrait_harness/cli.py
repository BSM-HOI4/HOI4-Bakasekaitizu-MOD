#!/usr/bin/env python3
"""Command-line interface for the HOI4 portrait creation harness."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

_TOOLS_DIR = Path(__file__).resolve().parent.parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

from portrait_harness.cache import atomic_write_bytes  # noqa: E402
from portrait_harness.genspark_client import GensparkClient  # noqa: E402
from portrait_harness.image_ops import load_image_rgba  # noqa: E402
from portrait_harness.mod_apply import (  # noqa: E402
    apply_run,
    rollback_apply,
    scan_generic_characters,
)
from portrait_harness.models import (  # noqa: E402
    FramingSpec,
    GradingSpec,
    PortraitJob,
    VALID_BACKENDS,
    VALID_BG_PRESETS,
    VALID_ORDERS,
    VALID_PRIMARY_VARIANTS,
    VALID_REMATTE_MODES,
    VALID_STAGE_NAMES,
    VALID_STYLE_PRESETS,
    VALID_UPSCALE_MODES,
)
from portrait_harness.pipeline import (  # noqa: E402
    DEFAULT_CACHE_DIR,
    DEFAULT_OUT_DIR,
    REPO_ROOT,
    compare_orders,
    run_batch,
    run_job,
)
from portrait_harness.presets import (  # noqa: E402
    GENSPARK_GENERATION_MODELS,
    GENSPARK_UTILITY_MODELS,
)
from portrait_harness.qa import evaluate_portrait_run  # noqa: E402


def _add_common_job_args(parser: argparse.ArgumentParser, *, default_backend: str = "genspark") -> None:
    parser.add_argument("--input", required=True, help="Source portrait path (PNG/JPG/DDS/TGA)")
    parser.add_argument("--job-id", required=True, help="Unique safe job identifier")
    parser.add_argument("--character-name", default="", help="Character display/ID name")
    parser.add_argument("--tag", default="", help="HOI4 3-letter country tag (e.g. JPN, UTP)")
    parser.add_argument("--basename", default="", help="Output filename stem (without extension)")
    parser.add_argument("--backend", choices=VALID_BACKENDS, default=default_backend)
    parser.add_argument("--order", choices=VALID_ORDERS, default="cutout_first")
    parser.add_argument("--style", choices=VALID_STYLE_PRESETS, default="hoi4_vanilla")
    parser.add_argument("--background", choices=VALID_BG_PRESETS, default="hoi4_classic")
    parser.add_argument("--background-file", default=None, help="Custom background image path")
    parser.add_argument("--style-ref", action="append", default=[], help="Additional style reference image(s)")
    parser.add_argument("--no-default-style-ref", action="store_true", help="Do not auto-attach default Kido style ref")
    parser.add_argument(
        "--crop-box",
        type=float,
        nargs=4,
        metavar=("X0", "Y0", "X1", "Y1"),
        default=None,
        help="Optional normalized crop rectangle in [0, 1]",
    )
    parser.add_argument("--bbox-prompt", default=None, help="Optional target description for Genspark bbox-segment")
    parser.add_argument("--upscale", choices=VALID_UPSCALE_MODES, default="auto")
    parser.add_argument("--rematte", choices=VALID_REMATTE_MODES, default="auto")
    parser.add_argument("--cutout-file", default=None, help="Inject pre-made cutout PNG/RGBA (manual/hybrid)")
    parser.add_argument("--stylized-file", default=None, help="Inject pre-made stylized PNG (Genspark Web UI handoff)")
    parser.add_argument("--from-stage", choices=VALID_STAGE_NAMES, default=None, help="Resume from stage using existing PNGs")
    parser.add_argument("--force-stage", action="append", default=[], choices=VALID_STAGE_NAMES, help="Bypass cache for stage")
    parser.add_argument("--model", default="gpt-image-2.5", help="Genspark stylize model")
    parser.add_argument("--tier", default="sunburst", help="Tier for gpt-image-2.5 (flare|sunburst)")
    parser.add_argument("--thinking-level", default=None, help="Thinking level for nano-banana-2.1 (minimal|medium|high)")
    parser.add_argument("--image-size", default="1k", help="Genspark image_size (auto|0.5k|1k|2k|3k|4k)")
    parser.add_argument("--aspect-ratio", default="3:4", help="Genspark aspect_ratio (default 3:4)")
    parser.add_argument("--prompt", default="", help="Extra prompt instructions or full prompt if --style custom")
    parser.add_argument("--notes", default="", help="Historical uniform/hair/skin color notes")
    parser.add_argument("--headroom", type=float, default=0.09)
    parser.add_argument("--zoom", type=float, default=1.0)
    parser.add_argument("--offset-x", type=float, default=0.0)
    parser.add_argument("--offset-y", type=float, default=0.0)
    parser.add_argument("--no-anchor-bottom", action="store_true")
    parser.add_argument("--light-wrap", type=float, default=0.18)
    parser.add_argument("--drop-shadow", type=float, default=0.22)
    parser.add_argument("--no-grading", action="store_true")
    parser.add_argument("--formats", default="png,dds", help="Comma-separated export formats: png,dds,tga")
    parser.add_argument("--no-bsm", action="store_true", help="Skip BSM 104x140 256c FS retro export")
    parser.add_argument("--primary-variant", choices=VALID_PRIMARY_VARIANTS, default="bsm")
    parser.add_argument("--no-small", action="store_true", help="Skip 65x67 small advisor icon")
    parser.add_argument("--advisor-tilt", type=float, default=-4.5)
    parser.add_argument("--vlm-qa", action="store_true", help="Run optional Genspark analyze VLM QA")
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="Output directory")
    parser.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR), help="Stage cache directory")


def _job_from_args(args: argparse.Namespace, *, force_dry_run: bool | None = None) -> PortraitJob:
    formats = [x.strip() for x in args.formats.split(",") if x.strip()]
    dry = force_dry_run if force_dry_run is not None else bool(getattr(args, "dry_run", False))
    return PortraitJob(
        job_id=args.job_id,
        input_path=args.input,
        character_name=args.character_name,
        country_tag=args.tag,
        output_basename=args.basename,
        backend=args.backend,
        pipeline_order=args.order,
        style_preset=args.style,
        background_preset=args.background,
        background_file=args.background_file,
        style_ref_files=list(args.style_ref),
        use_default_style_ref=not args.no_default_style_ref,
        crop_box=tuple(args.crop_box) if args.crop_box else None,
        bbox_prompt=args.bbox_prompt,
        upscale=args.upscale,
        rematte_mode=args.rematte,
        cutout_override=args.cutout_file,
        stylized_override=args.stylized_file,
        from_stage=args.from_stage,
        force_stages=list(args.force_stage),
        genspark_model=args.model,
        genspark_tier=args.tier,
        genspark_thinking_level=args.thinking_level,
        genspark_image_size=args.image_size,
        genspark_aspect_ratio=args.aspect_ratio,
        custom_prompt=args.prompt,
        subject_notes=args.notes,
        framing=FramingSpec(
            headroom=args.headroom,
            zoom=args.zoom,
            offset_x=args.offset_x,
            offset_y=args.offset_y,
            anchor_bottom=not args.no_anchor_bottom,
            light_wrap=args.light_wrap,
            drop_shadow=args.drop_shadow,
        ),
        grading=GradingSpec(enabled=not args.no_grading),
        export_formats=formats,
        apply_bsm_retro=not args.no_bsm,
        primary_variant=args.primary_variant,
        generate_small_advisor=not args.no_small,
        advisor_tilt_deg=args.advisor_tilt,
        vlm_qa=args.vlm_qa,
        dry_run=dry,
    )


def _cmd_doctor(_args: argparse.Namespace) -> int:
    import PIL
    import numpy as np

    client = GensparkClient()
    gsk_info = client.doctor()
    payload = {
        "python": sys.version.split()[0],
        "pillow": PIL.__version__,
        "numpy": np.__version__,
        "genspark": gsk_info,
        "supported_generation_models": list(GENSPARK_GENERATION_MODELS.keys()),
        "supported_utility_models": list(GENSPARK_UTILITY_MODELS.keys()),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _cmd_plan(args: argparse.Namespace) -> int:
    job = _job_from_args(args, force_dry_run=True)
    manifest = run_job(job, out_dir=Path(args.out), cache_dir=Path(args.cache_dir))
    print(
        json.dumps(
            {
                "job_id": job.job_id,
                "run_dir": manifest.run_dir,
                "paid_calls_planned": manifest.paid_calls_planned_or_executed,
                "stages": [s.to_dict() for s in manifest.stages],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    job = _job_from_args(args)
    manifest = run_job(job, out_dir=Path(args.out), cache_dir=Path(args.cache_dir))
    print(
        json.dumps(
            {
                "job_id": job.job_id,
                "run_dir": manifest.run_dir,
                "qa_status": manifest.qa.overall_status if manifest.qa else "PLANNED",
                "paid_calls": manifest.paid_calls_planned_or_executed,
                "exports": manifest.exports,
                "stage_strip": str(Path(manifest.run_dir) / "review/stage_strip.png"),
                "review_html": str(Path(manifest.run_dir) / "review/review.html"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if manifest.qa and manifest.qa.overall_status == "FAIL":
        return 2
    return 0


def _cmd_compare_orders(args: argparse.Namespace) -> int:
    job = _job_from_args(args)
    res = compare_orders(job, out_dir=Path(args.out), cache_dir=Path(args.cache_dir))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def _cmd_batch(args: argparse.Namespace) -> int:
    res = run_batch(
        Path(args.manifest),
        out_dir=Path(args.out),
        cache_dir=Path(args.cache_dir),
        dry_run=bool(args.dry_run),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def _cmd_qa(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    manifest_file = run_dir / "manifest.json"
    if not manifest_file.is_file():
        raise FileNotFoundError(f"manifest.json not found in {run_dir}")
    manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
    job = PortraitJob.from_dict(manifest_data["job"])
    if args.vlm_qa:
        job.vlm_qa = True

    exports = manifest_data.get("exports", {})
    clean_img = load_image_rgba(exports["clean_png"])
    bsm_img = load_image_rgba(exports["bsm_png"]) if "bsm_png" in exports else None
    small_img = load_image_rgba(exports["small_png"]) if "small_png" in exports else None
    source_img = load_image_rgba(run_dir / "stages/00_source.png")
    cutout_img = load_image_rgba(run_dir / "stages/05_rematted.png")
    existing_qa = manifest_data.get("qa") or {}
    existing_metrics = existing_qa.get("metrics", {})
    compose_meta = {
        "foreground_coverage": existing_metrics.get("foreground_coverage", 0.5),
        "headroom_ratio": existing_metrics.get("headroom_ratio", 0.09),
        "bottom_gap_px_master": existing_metrics.get("bottom_gap_px_master", 0),
    }

    report = evaluate_portrait_run(
        job=job,
        source_img=source_img,
        source_info=manifest_data["source_inspection"],
        cutout_img=cutout_img,
        clean_img=clean_img,
        bsm_img=bsm_img,
        small_img=small_img,
        compose_meta=compose_meta,
        export_paths=exports,
        genspark_client=GensparkClient() if job.vlm_qa else None,
    )
    atomic_write_bytes(
        run_dir / "qa_report.json",
        (json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    return 2 if report.overall_status == "FAIL" else 0


def _cmd_apply(args: argparse.Namespace) -> int:
    res = apply_run(
        run_dir=Path(args.run_dir).resolve(),
        mod_root=Path(args.mod_root).resolve(),
        country_tag=args.tag,
        basename=args.basename,
        variant=args.variant,
        ext=args.ext,
        include_small=bool(args.include_small),
        allow_overwrite=bool(args.allow_overwrite),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def _cmd_rollback(args: argparse.Namespace) -> int:
    res = rollback_apply(Path(args.apply_manifest).resolve(), force=bool(args.force))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def _cmd_init_manifest(args: argparse.Namespace) -> int:
    char_file = Path(args.characters_file)
    jobs = scan_generic_characters(char_file, country_tag=args.tag)
    manifest = {
        "defaults": {
            "backend": args.backend,
            "pipeline_order": "cutout_first",
            "style_preset": "hoi4_vanilla",
            "background_preset": "hoi4_classic",
            "apply_bsm_retro": True,
            "export_formats": ["png", "dds"],
            "generate_small_advisor": True,
        },
        "jobs": jobs,
    }
    text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        atomic_write_bytes(Path(args.out), text.encode("utf-8"))
        print(json.dumps({"written": args.out, "characters_found": len(jobs)}, ensure_ascii=False, indent=2))
    else:
        print(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hoi4-portrait",
        description="HOI4 BSM Portrait Creation Harness (Genspark CLI + Local Deterministic Engine)",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_doc = sub.add_parser("doctor", help="Check Python/Pillow/NumPy and @genspark/cli status")
    p_doc.set_defaults(func=_cmd_doctor)

    p_plan = sub.add_parser("plan", help="Dry-run plan and print exact Genspark commands & cache hits")
    _add_common_job_args(p_plan, default_backend="genspark")
    p_plan.set_defaults(func=_cmd_plan)

    p_run = sub.add_parser("run", help="Run portrait pipeline end-to-end")
    _add_common_job_args(p_run, default_backend="genspark")
    p_run.add_argument("--dry-run", action="store_true", help="Plan without calling Genspark API")
    p_run.set_defaults(func=_cmd_run)

    p_cmp = sub.add_parser("compare-orders", help="Run both cutout_first and colorize_first side-by-side")
    _add_common_job_args(p_cmp, default_backend="local")
    p_cmp.add_argument("--dry-run", action="store_true")
    p_cmp.set_defaults(func=_cmd_compare_orders)

    p_batch = sub.add_parser("batch", help="Execute a batch JSON manifest")
    p_batch.add_argument("--manifest", required=True, help="Path to batch JSON manifest")
    p_batch.add_argument("--dry-run", action="store_true")
    p_batch.add_argument("--out", default=str(DEFAULT_OUT_DIR))
    p_batch.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    p_batch.set_defaults(func=_cmd_batch)

    p_qa = sub.add_parser("qa", help="Re-evaluate QA checks on an existing run directory")
    p_qa.add_argument("--run-dir", required=True)
    p_qa.add_argument("--vlm-qa", action="store_true")
    p_qa.set_defaults(func=_cmd_qa)

    p_apply = sub.add_parser("apply", help="Safely deploy portrait outputs into mod tree with backup")
    p_apply.add_argument("--run-dir", required=True)
    p_apply.add_argument("--mod-root", default=str(REPO_ROOT / "bakasekai"))
    p_apply.add_argument("--tag", required=True, help="3-letter country tag (e.g. UTP, JPN)")
    p_apply.add_argument("--basename", required=True, help="Target file stem without extension")
    p_apply.add_argument("--variant", choices=VALID_PRIMARY_VARIANTS, default="bsm")
    p_apply.add_argument("--ext", choices=("png", "dds", "tga"), default="png")
    p_apply.add_argument("--include-small", action="store_true")
    p_apply.add_argument("--allow-overwrite", action="store_true")
    p_apply.set_defaults(func=_cmd_apply)

    p_rb = sub.add_parser("rollback", help="Undo an apply operation from apply_manifest.json")
    p_rb.add_argument("--apply-manifest", required=True)
    p_rb.add_argument("--force", action="store_true")
    p_rb.set_defaults(func=_cmd_rollback)

    p_init = sub.add_parser("init-manifest", help="Scan a characters/*.txt file for generic portraits and emit a batch manifest")
    p_init.add_argument("--characters-file", required=True)
    p_init.add_argument("--tag", default="")
    p_init.add_argument("--backend", choices=VALID_BACKENDS, default="genspark")
    p_init.add_argument("--out", default=None, help="Optional output JSON path")
    p_init.set_defaults(func=_cmd_init_manifest)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
