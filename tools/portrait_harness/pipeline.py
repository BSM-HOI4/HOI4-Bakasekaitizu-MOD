"""Seven-stage HOI4 portrait creation orchestrator with cache, dry-run planning, order comparison, and batch runs."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

from .cache import StageCache, StageTimer, atomic_copy_file, atomic_write_bytes, compute_stage_key
from .genspark_client import GensparkClient
from .image_ops import (
    apply_bsm_retro_profile,
    compose_portrait,
    composite_on_neutral_matte,
    crop_portrait,
    decontaminate_edges,
    extract_matte_from_backdrop,
    generate_small_advisor,
    inspect_source,
    load_image_rgba,
    local_colorize_portrait,
    local_remove_background,
    save_portrait_formats,
    transfer_alpha_mask,
)
from .mod_apply import generate_snippets
from .models import (
    PortraitJob,
    RunManifest,
    StageResult,
    validate_within_dir,
)
from .presets import DEFAULT_STYLE_REF_REL, NEUTRAL_MATTE_RGB, build_stylize_prompt
from .qa import (
    build_html_gallery,
    build_order_comparison_sheet,
    build_stage_strip,
    evaluate_portrait_run,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = REPO_ROOT / "documents/portrait_harness"
DEFAULT_CACHE_DIR = DEFAULT_OUT_DIR / ".cache"

_STAGE_ORDER_CUTOUT_FIRST = ("ingest", "cutout", "stylize", "rematte", "compose", "export", "qa")
_STAGE_ORDER_COLORIZE_FIRST = ("ingest", "stylize", "cutout", "compose", "export", "qa")


def _save_png(image: Image.Image, path: Path) -> Path:
    import io

    buf = io.BytesIO()
    image.convert("RGBA").save(buf, format="PNG")
    atomic_write_bytes(path, buf.getvalue())
    return path


def _resolve_repo_path(path_str: str, base_dir: Path | None = None) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    if base_dir is not None and (base_dir / p).exists():
        return (base_dir / p).resolve()
    return (REPO_ROOT / p).resolve()


def _resolve_style_refs(job: PortraitJob, base_dir: Path | None = None) -> list[Path]:
    refs: list[Path] = []
    for raw in job.style_ref_files:
        p = _resolve_repo_path(raw, base_dir)
        if not p.is_file():
            raise FileNotFoundError(f"Style reference file not found: {p}")
        refs.append(p)
    if (
        not refs
        and job.use_default_style_ref
        and job.style_preset in ("hoi4_vanilla", "hoi4_kaiserreich", "hoi4_dark_command")
    ):
        default_ref = REPO_ROOT / DEFAULT_STYLE_REF_REL
        if default_ref.is_file():
            refs.append(default_ref)
    return refs


def _stage_reached(stage: str, from_stage: str | None, order_seq: tuple[str, ...]) -> bool:
    if not from_stage:
        return True
    if from_stage not in order_seq:
        return True
    return order_seq.index(stage) >= order_seq.index(from_stage)


def run_job(
    job: PortraitJob,
    *,
    out_dir: Path = DEFAULT_OUT_DIR,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    genspark_client: GensparkClient | None = None,
    manifest_base_dir: Path | None = None,
) -> RunManifest:
    """Execute or dry-run a single PortraitJob into `<out_dir>/<job_id>/`."""
    out_root = out_dir.resolve()
    run_dir = validate_within_dir(out_root / job.job_id, out_root, "run_dir")
    stages_dir = run_dir / "stages"
    exports_dir = run_dir / "exports"
    review_dir = run_dir / "review"
    for d in (stages_dir, exports_dir, review_dir):
        d.mkdir(parents=True, exist_ok=True)

    client = genspark_client or GensparkClient()
    cache = StageCache(cache_dir)

    input_path = _resolve_repo_path(job.input_path, manifest_base_dir)
    if not input_path.is_file():
        raise FileNotFoundError(f"Input portrait not found: {input_path}")

    bg_file_path: Path | None = None
    if job.background_file:
        bg_file_path = _resolve_repo_path(job.background_file, manifest_base_dir)
        if not bg_file_path.is_file():
            raise FileNotFoundError(f"Custom background file not found: {bg_file_path}")

    style_refs = _resolve_style_refs(job, manifest_base_dir)
    order_seq = (
        _STAGE_ORDER_CUTOUT_FIRST
        if job.pipeline_order == "cutout_first"
        else _STAGE_ORDER_COLORIZE_FIRST
    )

    stage_results: list[StageResult] = []
    paid_calls = 0

    src_copy_path = stages_dir / "00_source.png"
    ingested_path = stages_dir / "01_ingested.png"
    cutout_path = stages_dir / "02_cutout.png"
    matte_input_path = stages_dir / "03_matte_input.png"
    stylized_path = stages_dir / "04_stylized.png"
    rematted_path = stages_dir / "05_rematted.png"
    master_path = stages_dir / "06_master_624x840.png"

    # ------------------------------------------------------------------
    # Stage 1: INGEST
    # ------------------------------------------------------------------
    t = StageTimer()
    source_img = load_image_rgba(input_path)
    _save_png(source_img, src_copy_path)

    if not _stage_reached("ingest", job.from_stage, order_seq) and ingested_path.is_file():
        ingested_img = load_image_rgba(ingested_path)
        source_info = inspect_source(ingested_img)
        stage_results.append(
            StageResult(
                stage="ingest",
                status="skipped",
                backend="disk",
                output_path=str(ingested_path),
                notes="Reused existing 01_ingested.png via --from-stage",
                elapsed_ms=t.elapsed_ms(),
            )
        )
    else:
        working_img = crop_portrait(source_img, job.crop_box)
        _save_png(working_img, ingested_path)
        notes: list[str] = []

        if job.bbox_prompt and job.backend == "genspark":
            bbox_key = compute_stage_key(
                "bbox_segment",
                [ingested_path],
                {"prompt": job.bbox_prompt, "model": "bbox-segment"},
            )
            cached = None if "ingest" in job.force_stages else cache.lookup("bbox_segment", bbox_key)
            if cached:
                atomic_copy_file(cached.output_path, ingested_path)
                working_img = load_image_rgba(ingested_path)
                notes.append("bbox-segment cache hit")
            elif job.dry_run:
                res = client.segment_bbox(ingested_path, job.bbox_prompt, ingested_path, dry_run=True)
                paid_calls += 1
                notes.append(f"planned bbox-segment: {' '.join(res.argv)}")
            else:
                res = client.segment_bbox(ingested_path, job.bbox_prompt, ingested_path, dry_run=False)
                paid_calls += 1
                cache.store(
                    "bbox_segment",
                    bbox_key,
                    ingested_path,
                    backend="genspark",
                    params={"prompt": job.bbox_prompt},
                    model="bbox-segment",
                    task_id=res.task_id,
                    remote_url=res.remote_url,
                )
                working_img = load_image_rgba(ingested_path)
                notes.append("bbox-segment ok")

        needs_upscale = job.upscale == "always" or (
            job.upscale == "auto" and min(working_img.size) < 280
        )
        if needs_upscale:
            if job.backend == "genspark":
                up_key = compute_stage_key(
                    "upscale",
                    [ingested_path],
                    {"model": "fal-ai/recraft-clarity-upscale"},
                )
                cached = None if "ingest" in job.force_stages else cache.lookup("upscale", up_key)
                if cached:
                    atomic_copy_file(cached.output_path, ingested_path)
                    working_img = load_image_rgba(ingested_path)
                    notes.append("upscale cache hit")
                elif job.dry_run:
                    res = client.upscale(ingested_path, ingested_path, dry_run=True)
                    paid_calls += 1
                    notes.append(f"planned upscale: {' '.join(res.argv)}")
                else:
                    res = client.upscale(ingested_path, ingested_path, dry_run=False)
                    paid_calls += 1
                    cache.store(
                        "upscale",
                        up_key,
                        ingested_path,
                        backend="genspark",
                        params={},
                        model="fal-ai/recraft-clarity-upscale",
                        task_id=res.task_id,
                        remote_url=res.remote_url,
                    )
                    working_img = load_image_rgba(ingested_path)
                    notes.append("genspark upscale ok")
            else:
                target_min = 420
                scale = max(2.0, target_min / max(1, min(working_img.size)))
                nw = int(round(working_img.width * scale))
                nh = int(round(working_img.height * scale))
                working_img = working_img.resize((nw, nh), Image.Resampling.LANCZOS)
                _save_png(working_img, ingested_path)
                notes.append(f"local Lanczos upscale to {nw}x{nh}")

        ingested_img = working_img
        source_info = inspect_source(ingested_img)
        stage_results.append(
            StageResult(
                stage="ingest",
                status="ok",
                backend=job.backend,
                output_path=str(ingested_path),
                notes="; ".join(notes) if notes else "ingested",
                elapsed_ms=t.elapsed_ms(),
            )
        )

    # Helper closures for cutout & stylize stages so order branching stays DRY.
    def run_cutout_stage(input_img_path: Path) -> tuple[Image.Image | None, StageResult]:
        st = StageTimer()
        if job.cutout_override:
            ov = _resolve_repo_path(job.cutout_override, manifest_base_dir)
            if not ov.is_file():
                raise FileNotFoundError(f"cutout_override not found: {ov}")
            ov_img = load_image_rgba(ov)
            ov_info = inspect_source(ov_img)
            if ov_info["has_meaningful_alpha"]:
                cut_img = decontaminate_edges(ov_img, radius=5)
                note = f"injected cutout override ({ov.name})"
            else:
                cut_img, meth = local_remove_background(ov_img)
                note = f"cutout override matted via {meth}"
            _save_png(cut_img, cutout_path)
            return cut_img, StageResult(
                stage="cutout",
                status="ok",
                backend="manual_override",
                output_path=str(cutout_path),
                notes=note,
                elapsed_ms=st.elapsed_ms(),
            )

        if not _stage_reached("cutout", job.from_stage, order_seq) and cutout_path.is_file():
            return load_image_rgba(cutout_path), StageResult(
                stage="cutout",
                status="skipped",
                backend="disk",
                output_path=str(cutout_path),
                notes="Reused existing 02_cutout.png via --from-stage",
                elapsed_ms=st.elapsed_ms(),
            )

        if not input_img_path.is_file():
            return None, StageResult(
                stage="cutout",
                status="planned",
                backend=job.backend,
                output_path=str(cutout_path),
                command=client.build_img_argv(
                    prompt="Remove background cleanly while preserving hair, glasses, and collar edges",
                    model="fal-bria-rmbg",
                    output_path=cutout_path,
                    image_urls=[str(input_img_path)],
                )
                if job.backend == "genspark"
                else None,
                notes="planned after upstream stage",
                elapsed_ms=st.elapsed_ms(),
            )

        in_img = load_image_rgba(input_img_path)
        in_info = inspect_source(in_img)
        if in_info["has_meaningful_alpha"]:
            cut_img = decontaminate_edges(in_img, radius=5)
            _save_png(cut_img, cutout_path)
            return cut_img, StageResult(
                stage="cutout",
                status="ok",
                backend="local",
                output_path=str(cutout_path),
                notes="input already contains alpha channel",
                elapsed_ms=st.elapsed_ms(),
            )

        if job.backend == "genspark":
            c_key = compute_stage_key("cutout", [input_img_path], {"model": "fal-bria-rmbg"})
            cached = None if "cutout" in job.force_stages else cache.lookup("cutout", c_key)
            if cached:
                atomic_copy_file(cached.output_path, cutout_path)
                return load_image_rgba(cutout_path), StageResult(
                    stage="cutout",
                    status="cached",
                    backend="genspark",
                    output_path=str(cutout_path),
                    cache_hit=True,
                    cache_key=c_key,
                    task_id=cached.receipt.get("task_id"),
                    remote_url=cached.receipt.get("remote_url"),
                    notes="cache hit (fal-bria-rmbg)",
                    elapsed_ms=st.elapsed_ms(),
                )
            if job.dry_run:
                res = client.remove_background(input_img_path, cutout_path, dry_run=True)
                return None, StageResult(
                    stage="cutout",
                    status="planned",
                    backend="genspark",
                    output_path=str(cutout_path),
                    cache_key=c_key,
                    command=res.argv,
                    notes="dry-run planned fal-bria-rmbg",
                    elapsed_ms=st.elapsed_ms(),
                )
            res = client.remove_background(input_img_path, cutout_path, dry_run=False)
            raw_cut = load_image_rgba(cutout_path)
            clean_cut = decontaminate_edges(raw_cut, radius=5)
            _save_png(clean_cut, cutout_path)
            cache.store(
                "cutout",
                c_key,
                cutout_path,
                backend="genspark",
                params={"model": "fal-bria-rmbg"},
                model="fal-bria-rmbg",
                task_id=res.task_id,
                remote_url=res.remote_url,
                elapsed_ms=st.elapsed_ms(),
            )
            return clean_cut, StageResult(
                stage="cutout",
                status="ok",
                backend="genspark",
                output_path=str(cutout_path),
                cache_key=c_key,
                command=res.argv,
                task_id=res.task_id,
                remote_url=res.remote_url,
                notes="fal-bria-rmbg + edge decontamination",
                elapsed_ms=st.elapsed_ms(),
            )

        if job.backend == "manual" and job.dry_run:
            return None, StageResult(
                stage="cutout",
                status="planned",
                backend="manual",
                output_path=str(cutout_path),
                notes="awaiting --cutout-file or local fallback",
                elapsed_ms=st.elapsed_ms(),
            )

        cut_img, meth = local_remove_background(in_img)
        _save_png(cut_img, cutout_path)
        return cut_img, StageResult(
            stage="cutout",
            status="ok",
            backend="local",
            output_path=str(cutout_path),
            notes=f"local cutout via {meth}",
            elapsed_ms=st.elapsed_ms(),
        )

    def run_stylize_stage(input_img_path: Path) -> tuple[Image.Image | None, StageResult]:
        st = StageTimer()
        if job.stylized_override:
            ov = _resolve_repo_path(job.stylized_override, manifest_base_dir)
            if not ov.is_file():
                raise FileNotFoundError(f"stylized_override not found: {ov}")
            sty_img = load_image_rgba(ov)
            _save_png(sty_img, stylized_path)
            return sty_img, StageResult(
                stage="stylize",
                status="ok",
                backend="manual_override",
                output_path=str(stylized_path),
                notes=f"injected stylized override ({ov.name})",
                elapsed_ms=st.elapsed_ms(),
            )

        if not _stage_reached("stylize", job.from_stage, order_seq) and stylized_path.is_file():
            return load_image_rgba(stylized_path), StageResult(
                stage="stylize",
                status="skipped",
                backend="disk",
                output_path=str(stylized_path),
                notes="Reused existing 04_stylized.png via --from-stage",
                elapsed_ms=st.elapsed_ms(),
            )

        if job.style_preset == "passthrough":
            if input_img_path.is_file():
                sty_img = load_image_rgba(input_img_path)
                _save_png(sty_img, stylized_path)
                return sty_img, StageResult(
                    stage="stylize",
                    status="ok",
                    backend="passthrough",
                    output_path=str(stylized_path),
                    notes="passthrough skipped recoloring/stylization",
                    elapsed_ms=st.elapsed_ms(),
                )
            return None, StageResult(
                stage="stylize",
                status="planned",
                backend="passthrough",
                output_path=str(stylized_path),
                notes="passthrough",
                elapsed_ms=st.elapsed_ms(),
            )

        prompt = build_stylize_prompt(
            style_preset=job.style_preset,
            pipeline_order=job.pipeline_order,
            has_style_ref=bool(style_refs),
            subject_notes=job.subject_notes,
            custom_prompt=job.custom_prompt,
        )

        if job.backend == "genspark":
            ref_strs = [str(p) for p in style_refs]
            tier_eff = job.genspark_tier if job.genspark_model == "gpt-image-2.5" else None
            think_eff = (
                job.genspark_thinking_level if job.genspark_model == "nano-banana-2.1" else None
            )
            params = {
                "model": job.genspark_model,
                "tier": tier_eff,
                "thinking_level": think_eff,
                "image_size": job.genspark_image_size,
                "aspect_ratio": job.genspark_aspect_ratio,
                "prompt": prompt,
                "order": job.pipeline_order,
            }
            if input_img_path.is_file():
                s_key = compute_stage_key("stylize", [input_img_path, *style_refs], params)
                cached = None if "stylize" in job.force_stages else cache.lookup("stylize", s_key)
                if cached:
                    atomic_copy_file(cached.output_path, stylized_path)
                    return load_image_rgba(stylized_path), StageResult(
                        stage="stylize",
                        status="cached",
                        backend="genspark",
                        output_path=str(stylized_path),
                        cache_hit=True,
                        cache_key=s_key,
                        task_id=cached.receipt.get("task_id"),
                        remote_url=cached.receipt.get("remote_url"),
                        notes=f"cache hit ({job.genspark_model})",
                        elapsed_ms=st.elapsed_ms(),
                    )
            else:
                s_key = None

            if job.dry_run:
                res = client.stylize(
                    input_img_path,
                    prompt,
                    stylized_path,
                    model=job.genspark_model,
                    style_refs=ref_strs,
                    aspect_ratio=job.genspark_aspect_ratio,
                    image_size=job.genspark_image_size,
                    tier=tier_eff,
                    thinking_level=think_eff,
                    dry_run=True,
                )
                return None, StageResult(
                    stage="stylize",
                    status="planned",
                    backend="genspark",
                    output_path=str(stylized_path),
                    cache_key=s_key,
                    command=res.argv,
                    notes=f"dry-run planned {job.genspark_model}",
                    elapsed_ms=st.elapsed_ms(),
                )

            res = client.stylize(
                input_img_path,
                prompt,
                stylized_path,
                model=job.genspark_model,
                style_refs=ref_strs,
                aspect_ratio=job.genspark_aspect_ratio,
                image_size=job.genspark_image_size,
                tier=tier_eff,
                thinking_level=think_eff,
                dry_run=False,
            )
            assert s_key is not None
            cache.store(
                "stylize",
                s_key,
                stylized_path,
                backend="genspark",
                params=params,
                model=job.genspark_model,
                task_id=res.task_id,
                remote_url=res.remote_url,
                elapsed_ms=st.elapsed_ms(),
            )
            return load_image_rgba(stylized_path), StageResult(
                stage="stylize",
                status="ok",
                backend="genspark",
                output_path=str(stylized_path),
                cache_key=s_key,
                command=res.argv,
                task_id=res.task_id,
                remote_url=res.remote_url,
                notes=f"{job.genspark_model} stylize complete",
                elapsed_ms=st.elapsed_ms(),
            )

        if job.backend == "manual":
            if job.dry_run:
                return None, StageResult(
                    stage="stylize",
                    status="planned",
                    backend="manual",
                    output_path=str(stylized_path),
                    notes=f"manual prompt ready; provide --stylized-file: {prompt[:80]}...",
                    elapsed_ms=st.elapsed_ms(),
                )
            raise RuntimeError(
                "backend='manual' requires --stylized-file <path> (e.g. from Genspark Web UI). "
                f"Prompt to paste:\n{prompt}"
            )

        # Local deterministic historical toning fallback
        in_img = load_image_rgba(input_img_path)
        sty_img, meth = local_colorize_portrait(in_img, job.style_preset)
        _save_png(sty_img, stylized_path)
        return sty_img, StageResult(
            stage="stylize",
            status="ok",
            backend="local",
            output_path=str(stylized_path),
            notes=f"local stylize via {meth}",
            elapsed_ms=st.elapsed_ms(),
        )

    # ------------------------------------------------------------------
    # Execute ordering-specific middle stages
    # ------------------------------------------------------------------
    cutout_img: Image.Image | None = None
    stylized_img: Image.Image | None = None
    final_cutout: Image.Image | None = None

    if job.pipeline_order == "cutout_first":
        cutout_img, c_res = run_cutout_stage(ingested_path)
        stage_results.append(c_res)
        if c_res.status in ("ok", "planned") and c_res.backend == "genspark" and not c_res.cache_hit:
            if c_res.command:
                paid_calls += 1

        if cutout_img is not None:
            matte_img = composite_on_neutral_matte(cutout_img, matte_rgb=NEUTRAL_MATTE_RGB)
            _save_png(matte_img, matte_input_path)
        stylize_input = (
            matte_input_path
            if (matte_input_path.is_file() or job.backend == "genspark")
            else cutout_path
        )
        # In local backend we keep cutout transparency directly when passing to local_colorize_portrait.
        if job.backend == "local" and cutout_path.is_file():
            stylize_input = cutout_path

        stylized_img, s_res = run_stylize_stage(stylize_input)
        stage_results.append(s_res)
        if s_res.status in ("ok", "planned") and s_res.backend == "genspark" and not s_res.cache_hit:
            if s_res.command:
                paid_calls += 1

        # Stage 4: REMATTE
        rt = StageTimer()
        if not _stage_reached("rematte", job.from_stage, order_seq) and rematted_path.is_file():
            final_cutout = load_image_rgba(rematted_path)
            stage_results.append(
                StageResult(
                    stage="rematte",
                    status="skipped",
                    backend="disk",
                    output_path=str(rematted_path),
                    notes="Reused existing 05_rematted.png via --from-stage",
                    elapsed_ms=rt.elapsed_ms(),
                )
            )
        elif stylized_img is None:
            # dry-run planned path
            planned_cmd = (
                client.build_img_argv(
                    prompt="Remove background cleanly while preserving hair, glasses, and collar edges",
                    model="fal-bria-rmbg",
                    output_path=rematted_path,
                    image_urls=[str(stylized_path)],
                )
                if job.rematte_mode == "rmbg" and job.backend == "genspark"
                else None
            )
            if planned_cmd:
                paid_calls += 1
            stage_results.append(
                StageResult(
                    stage="rematte",
                    status="planned",
                    backend="genspark" if planned_cmd else "local",
                    output_path=str(rematted_path),
                    command=planned_cmd,
                    notes=f"dry-run rematte ({job.rematte_mode})",
                    elapsed_ms=rt.elapsed_ms(),
                )
            )
        else:
            mode = job.rematte_mode
            sty_info = inspect_source(stylized_img)
            if mode == "skip":
                final_cutout = stylized_img
                note = "rematte skipped"
            elif mode == "reuse":
                assert cutout_img is not None
                final_cutout = transfer_alpha_mask(stylized_img, cutout_img)
                note = "reused stage-2 alpha mask"
            elif mode == "rmbg":
                if job.backend == "genspark" and not job.dry_run:
                    r_key = compute_stage_key("rematte", [stylized_path], {"model": "fal-bria-rmbg"})
                    cached = None if "rematte" in job.force_stages else cache.lookup("rematte", r_key)
                    if cached:
                        atomic_copy_file(cached.output_path, rematted_path)
                        final_cutout = load_image_rgba(rematted_path)
                        note = "rematte cache hit (fal-bria-rmbg)"
                    else:
                        res = client.remove_background(stylized_path, rematted_path, dry_run=False)
                        paid_calls += 1
                        final_cutout = decontaminate_edges(load_image_rgba(rematted_path), radius=5)
                        _save_png(final_cutout, rematted_path)
                        cache.store(
                            "rematte",
                            r_key,
                            rematted_path,
                            backend="genspark",
                            params={"model": "fal-bria-rmbg"},
                            model="fal-bria-rmbg",
                            task_id=res.task_id,
                            remote_url=res.remote_url,
                        )
                        note = "fal-bria-rmbg rematte"
                else:
                    final_cutout, meth = local_remove_background(stylized_img)
                    note = f"local rematte via {meth}"
            elif mode == "chroma":
                final_cutout = extract_matte_from_backdrop(stylized_img, backdrop_rgb=NEUTRAL_MATTE_RGB)
                note = "neutral matte chroma extraction"
            else:  # auto
                if sty_info["has_meaningful_alpha"]:
                    final_cutout = decontaminate_edges(stylized_img, radius=5)
                    note = "stylized image already had alpha"
                else:
                    import numpy as np

                    arr = np.asarray(stylized_img.convert("RGB"), dtype=np.float32)
                    corner_med = np.median(arr[: max(2, arr.shape[0] // 20), : max(2, arr.shape[1] // 12)], axis=(0, 1))
                    dist_matte = float(np.linalg.norm(corner_med - np.asarray(NEUTRAL_MATTE_RGB, dtype=np.float32)))
                    if dist_matte < 48.0:
                        final_cutout = extract_matte_from_backdrop(
                            stylized_img, backdrop_rgb=NEUTRAL_MATTE_RGB
                        )
                        note = f"auto neutral matte extraction (corner dist={dist_matte:.1f})"
                    else:
                        final_cutout, meth = local_remove_background(stylized_img)
                        note = f"auto local fallback rematte via {meth}"
            _save_png(final_cutout, rematted_path)
            stage_results.append(
                StageResult(
                    stage="rematte",
                    status="ok",
                    backend="local",
                    output_path=str(rematted_path),
                    notes=note,
                    elapsed_ms=rt.elapsed_ms(),
                )
            )
    else:
        # colorize_first: ingest -> stylize -> cutout -> compose -> export -> qa
        stylized_img, s_res = run_stylize_stage(ingested_path)
        stage_results.append(s_res)
        if s_res.status in ("ok", "planned") and s_res.backend == "genspark" and not s_res.cache_hit:
            if s_res.command:
                paid_calls += 1

        cut_input = stylized_path
        cutout_img, c_res = run_cutout_stage(cut_input)
        stage_results.append(c_res)
        if c_res.status in ("ok", "planned") and c_res.backend == "genspark" and not c_res.cache_hit:
            if c_res.command:
                paid_calls += 1

        if cutout_img is not None:
            final_cutout = cutout_img
            _save_png(final_cutout, rematted_path)

    # Dry-run early exit when upstream remote stages are planned (no pixel outputs yet).
    if job.dry_run and final_cutout is None:
        for rest in ("compose", "export", "qa"):
            stage_results.append(
                StageResult(
                    stage=rest,
                    status="planned",
                    backend="local",
                    notes="planned deterministic post-processing",
                )
            )
        tag = job.country_tag or "GEN"
        large_ext = job.export_formats[0]
        snippets = generate_snippets(
            country_tag=tag,
            basename=job.output_basename,
            large_rel_path=f"gfx/leaders/{tag}/{job.output_basename}.{large_ext}",
            small_rel_path=(
                f"gfx/interface/ideas/{job.output_basename}_advisor.{large_ext}"
                if job.generate_small_advisor
                else None
            ),
        )
        manifest = RunManifest(
            schema_version=1,
            job=job.to_dict(),
            run_dir=str(run_dir),
            created_at_utc=datetime.now(timezone.utc).isoformat(),
            source_inspection=source_info,
            stages=stage_results,
            exports={},
            snippets=snippets,
            qa=None,
            paid_calls_planned_or_executed=paid_calls,
        )
        atomic_write_bytes(
            run_dir / "manifest.json",
            (json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )
        return manifest

    assert final_cutout is not None
    assert cutout_img is not None
    assert stylized_img is not None

    # ------------------------------------------------------------------
    # Stage 5: COMPOSE
    # ------------------------------------------------------------------
    ct = StageTimer()
    master_img, clean_img, compose_meta = compose_portrait(
        final_cutout,
        background_preset=job.background_preset,
        background_file=bg_file_path,
        framing=job.framing,
        grading=job.grading,
    )
    _save_png(master_img, master_path)
    stage_results.append(
        StageResult(
            stage="compose",
            status="ok",
            backend="local",
            output_path=str(master_path),
            notes=f"framed 624x840 -> 156x210 over {job.background_preset}",
            elapsed_ms=ct.elapsed_ms(),
        )
    )

    # ------------------------------------------------------------------
    # Stage 6: EXPORT
    # ------------------------------------------------------------------
    et = StageTimer()
    exports_map: dict[str, str] = {}
    clean_written = save_portrait_formats(
        clean_img,
        exports_dir / f"{job.output_basename}_clean",
        job.export_formats,
    )
    for fmt, p in clean_written.items():
        exports_map[f"clean_{fmt}"] = str(p)

    bsm_img: Image.Image | None = None
    if job.apply_bsm_retro:
        bsm_img = apply_bsm_retro_profile(clean_img)
        bsm_written = save_portrait_formats(
            bsm_img,
            exports_dir / f"{job.output_basename}_bsm",
            job.export_formats,
        )
        for fmt, p in bsm_written.items():
            exports_map[f"bsm_{fmt}"] = str(p)

    small_img: Image.Image | None = None
    if job.generate_small_advisor:
        small_img = generate_small_advisor(master_img, tilt_deg=job.advisor_tilt_deg)
        small_written = save_portrait_formats(
            small_img,
            exports_dir / f"{job.output_basename}_small",
            job.export_formats,
        )
        for fmt, p in small_written.items():
            exports_map[f"small_{fmt}"] = str(p)

    tag = job.country_tag or "GEN"
    primary_ext = job.export_formats[0]
    snippets = generate_snippets(
        country_tag=tag,
        basename=job.output_basename,
        large_rel_path=f"gfx/leaders/{tag}/{job.output_basename}.{primary_ext}",
        small_rel_path=(
            f"gfx/interface/ideas/{job.output_basename}_advisor.{primary_ext}"
            if job.generate_small_advisor
            else None
        ),
    )
    atomic_write_bytes(
        run_dir / "snippets.txt",
        f"# .gfx\n{snippets['gfx']}\n\n# common/characters/{tag}.txt\n{snippets['character']}\n".encode("utf-8"),
    )
    stage_results.append(
        StageResult(
            stage="export",
            status="ok",
            backend="local",
            output_path=str(exports_dir),
            notes=f"exported {len(exports_map)} validated artifacts ({','.join(job.export_formats)})",
            elapsed_ms=et.elapsed_ms(),
        )
    )

    # ------------------------------------------------------------------
    # Stage 7: QA & VISUAL REVIEW
    # ------------------------------------------------------------------
    qt = StageTimer()
    qa_report = evaluate_portrait_run(
        job=job,
        source_img=source_img,
        source_info=source_info,
        cutout_img=final_cutout,
        clean_img=clean_img,
        bsm_img=bsm_img,
        small_img=small_img,
        compose_meta=compose_meta,
        export_paths=exports_map,
        genspark_client=client,
    )
    atomic_write_bytes(
        run_dir / "qa_report.json",
        (json.dumps(qa_report.to_dict(), ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    strip_path = build_stage_strip(
        output_path=review_dir / "stage_strip.png",
        job=job,
        source_img=source_img,
        ingested_img=ingested_img,
        cutout_img=cutout_img,
        stylized_img=stylized_img,
        clean_img=clean_img,
        bsm_img=bsm_img,
        small_img=small_img,
        qa_report=qa_report,
        repo_root=REPO_ROOT,
    )
    stage_results.append(
        StageResult(
            stage="qa",
            status="ok",
            backend="local",
            output_path=str(strip_path),
            notes=f"QA={qa_report.overall_status} ({len(qa_report.checks)} checks)",
            elapsed_ms=qt.elapsed_ms(),
        )
    )

    manifest = RunManifest(
        schema_version=1,
        job=job.to_dict(),
        run_dir=str(run_dir),
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        source_inspection=source_info,
        stages=stage_results,
        exports=exports_map,
        snippets=snippets,
        qa=qa_report,
        paid_calls_planned_or_executed=paid_calls,
    )
    manifest_dict = manifest.to_dict()
    atomic_write_bytes(
        run_dir / "manifest.json",
        (json.dumps(manifest_dict, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    build_html_gallery(
        output_path=review_dir / "review.html",
        title=f"Portrait Review: {job.job_id}",
        runs=[manifest_dict],
    )
    return manifest


def compare_orders(
    job: PortraitJob,
    *,
    out_dir: Path = DEFAULT_OUT_DIR,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    genspark_client: GensparkClient | None = None,
) -> dict[str, Any]:
    """Run both cutout_first and colorize_first orders into `<out_dir>/<job_id>/` for A/B review."""
    compare_root = validate_within_dir(out_dir.resolve() / job.job_id, out_dir.resolve(), "compare_root")
    compare_root.mkdir(parents=True, exist_ok=True)

    runs: list[dict[str, Any]] = []
    for order in ("cutout_first", "colorize_first"):
        sub_dict = job.to_dict()
        sub_dict["job_id"] = order
        sub_dict["pipeline_order"] = order
        sub_job = PortraitJob.from_dict(sub_dict)
        manifest = run_job(
            sub_job,
            out_dir=compare_root,
            cache_dir=cache_dir,
            genspark_client=genspark_client,
        )
        runs.append(manifest.to_dict())

    comparison_png: str | None = None
    gallery_html: str | None = None
    if not job.dry_run:
        png_path = build_order_comparison_sheet(
            output_path=compare_root / "comparison.png",
            job_id=job.job_id,
            cutout_first_dir=compare_root / "cutout_first",
            colorize_first_dir=compare_root / "colorize_first",
        )
        html_path = build_html_gallery(
            output_path=compare_root / "comparison.html",
            title=f"Order Comparison: {job.job_id}",
            runs=runs,
        )
        comparison_png = str(png_path)
        gallery_html = str(html_path)

    return {
        "job_id": job.job_id,
        "compare_dir": str(compare_root),
        "comparison_png": comparison_png,
        "comparison_html": gallery_html,
        "runs": runs,
    }


def run_batch(
    manifest_path: Path,
    *,
    out_dir: Path = DEFAULT_OUT_DIR,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    genspark_client: GensparkClient | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Run a JSON batch manifest containing defaults + jobs list."""
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        defaults: dict[str, Any] = {}
        raw_jobs = raw
    else:
        defaults = dict(raw.get("defaults", {}))
        raw_jobs = list(raw.get("jobs", []))

    out_root = out_dir.resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    runs: list[dict[str, Any]] = []
    for item in raw_jobs:
        merged = {**defaults, **item}
        if dry_run:
            merged["dry_run"] = True
        job = PortraitJob.from_dict(merged)
        res = run_job(
            job,
            out_dir=out_root,
            cache_dir=cache_dir,
            genspark_client=genspark_client,
            manifest_base_dir=manifest_path.parent,
        )
        runs.append(res.to_dict())

    # Write metrics.csv & unified gallery.html
    header = [
        "job_id",
        "character_name",
        "country_tag",
        "backend",
        "pipeline_order",
        "qa_status",
        "foreground_coverage",
        "headroom_ratio",
        "final_fg_mean_chroma",
        "bsm_colors_used",
        "paid_calls",
    ]
    import io

    sio = io.StringIO()
    writer = csv.writer(sio)
    writer.writerow(header)
    for r in runs:
        qa = r.get("qa") or {}
        m = qa.get("metrics") or {}
        writer.writerow(
            [
                r["job"]["job_id"],
                r["job"].get("character_name", ""),
                r["job"].get("country_tag", ""),
                r["job"]["backend"],
                r["job"]["pipeline_order"],
                qa.get("overall_status", "PLANNED"),
                m.get("foreground_coverage", ""),
                m.get("headroom_ratio", ""),
                m.get("final_fg_mean_chroma", ""),
                m.get("bsm_colors_used", ""),
                r.get("paid_calls_planned_or_executed", 0),
            ]
        )
    metrics_path = out_root / "metrics.csv"
    atomic_write_bytes(metrics_path, sio.getvalue().encode("utf-8"))

    batch_manifest_path = out_root / "batch_manifest.json"
    summary = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_manifest": str(manifest_path),
        "count": len(runs),
        "total_paid_calls": sum(r.get("paid_calls_planned_or_executed", 0) for r in runs),
        "metrics_csv": str(metrics_path),
        "runs": runs,
    }
    if not dry_run and any(r.get("qa") for r in runs):
        gallery_path = build_html_gallery(
            output_path=out_root / "batch_review.html",
            title=f"Portrait Batch Review ({len(runs)} jobs)",
            runs=[r for r in runs if r.get("qa")],
        )
        summary["batch_review_html"] = str(gallery_path)

    atomic_write_bytes(
        batch_manifest_path,
        (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    return summary
