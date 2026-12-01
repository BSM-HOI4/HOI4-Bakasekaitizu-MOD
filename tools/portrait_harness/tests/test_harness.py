"""Comprehensive tests for the HOI4 portrait creation harness."""

from __future__ import annotations

import hashlib
import io
import json
import os
import stat
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[3]
TOOLS_DIR = REPO_ROOT / "tools"
EXPERIMENT_DIR = TOOLS_DIR / "portrait_experiment"

for p in (str(TOOLS_DIR), str(EXPERIMENT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_experiment as legacy_experiment  # noqa: E402
from portrait_harness.genspark_client import GensparkClient  # noqa: E402
from portrait_harness.image_ops import (  # noqa: E402
    ADVISOR_SIZE,
    NATIVE_SIZE,
    apply_bsm_retro_profile,
    encode_portrait_bytes,
    generate_background,
    generate_small_advisor,
    verify_encoded_bytes,
)
from portrait_harness.mod_apply import (  # noqa: E402
    apply_run,
    rollback_apply,
    scan_generic_characters,
)
from portrait_harness.models import FramingSpec, PortraitJob  # noqa: E402
from portrait_harness.pipeline import compare_orders, run_batch, run_job  # noqa: E402


KIDO_PATH = REPO_ROOT / "documents/portrait_experiment/originals/kido.decoded.png"
PAVEL_PATH = REPO_ROOT / "documents/portrait_experiment/originals/pavel.decoded.png"
UTP_CHAR_PATH = REPO_ROOT / "bakasekai/common/characters/UTP.txt"


def _make_fake_gsk(bin_dir: Path, log_path: Path, sample_png: Path, *, mode: str = "ok") -> Path:
    """Create a standalone executable mock `gsk` binary that records every CLI call."""
    script_path = bin_dir / "gsk"
    py_exe = sys.executable
    code = f"""#!{py_exe}
import json
import os
import sys
from pathlib import Path
from PIL import Image

LOG_PATH = Path({str(log_path)!r})
SAMPLE_PNG = Path({str(sample_png)!r})
MODE = {mode!r}

argv = sys.argv[1:]
with LOG_PATH.open("a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"argv": argv}}) + "\\n")

if not argv:
    sys.exit(1)

sub = argv[0]
if sub == "--version":
    print("1.16.2-mock")
    sys.exit(0)

if sub == "me":
    print(json.dumps({{
        "status": "ok",
        "data": {{"email": "mockuser@example.com", "plan_display": "plus", "credits": 1000}}
    }}))
    sys.exit(0)

if sub == "download":
    url = argv[1]
    save_idx = argv.index("--save")
    out_file = Path(argv[save_idx + 1])
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(SAMPLE_PNG) as im:
        im.convert("RGBA").resize((312, 420)).save(out_file, format="PNG")
    print(json.dumps({{"status": "ok", "saved": str(out_file), "url": url}}))
    sys.exit(0)

if sub == "analyze":
    print(json.dumps({{
        "status": "ok",
        "data": {{
            "identity_preserved": True,
            "likeness_score": 5,
            "colorization_natural": True,
            "halo_or_cutout_artifacts": False,
            "framing_ok": True,
            "issues": [],
            "verdict": "PASS"
        }}
    }}))
    sys.exit(0)

if sub == "img":
    model_idx = argv.index("-m") + 1
    model = argv[model_idx]
    out_idx = argv.index("-o") + 1
    out_file = Path(argv[out_idx])
    out_file.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(SAMPLE_PNG) as im:
        rgba = im.convert("RGBA").resize((312, 420))
        if model == "fal-bria-rmbg":
            # Make corners transparent so cutout looks genuinely matted.
            import numpy as np
            arr = np.array(rgba)
            arr[:40, :40, 3] = 0
            arr[:40, -40:, 3] = 0
            out_img = Image.fromarray(arr, mode="RGBA")
        else:
            # Tint softly warm so stylized output differs visibly from neutral input.
            import numpy as np
            arr = np.array(rgba, dtype=np.float32)
            arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.06, 0, 255)
            arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.92, 0, 255)
            out_img = Image.fromarray(arr.astype(np.uint8), mode="RGBA")

    task_id = f"task_{{model.replace('/', '_')}}_001"
    remote_url = f"https://cdn.genspark.invalid/{{task_id}}.png"
    sys.stderr.write(f"[INFO] generated_images: submitted task_id={{task_id}} (never resubmit)\\n")

    if MODE == "exit4" and model != "fal-bria-rmbg":
        # Simulate local save failure after server-side generation succeeded.
        sys.stderr.write(f"[INFO] generated_images: task_id={{task_id}} status=completed url={{remote_url}}\\n")
        print(json.dumps({{
            "status": "ok",
            "data": {{"generated_images": [{{"task_id": task_id, "status": "completed", "image_urls": [remote_url]}}]}}
        }}))
        sys.exit(4)

    out_img.save(out_file, format="PNG")
    sys.stderr.write(f"[INFO] generated_images: task_id={{task_id}} status=completed url={{remote_url}}\\n")
    print(json.dumps({{
        "status": "ok",
        "data": {{"generated_images": [{{"task_id": task_id, "status": "completed", "image_urls": [remote_url]}}]}}
    }}))
    sys.exit(0)

sys.exit(1)
"""
    script_path.write_text(code, encoding="utf-8")
    script_path.chmod(script_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return script_path


class PortraitHarnessTests(unittest.TestCase):
    def test_01_bsm_retro_pixel_exact_parity(self) -> None:
        self.assertTrue(KIDO_PATH.is_file(), f"Missing reference portrait: {KIDO_PATH}")
        with Image.open(KIDO_PATH) as src:
            kido = src.convert("RGBA")

        harness_bsm = apply_bsm_retro_profile(kido)
        _, legacy_bsm = legacy_experiment.make_variant(
            kido, {"key": "r104x140_c256_fs", "size": [104, 140], "colors": 256, "dither": "fs"}
        )

        self.assertEqual(harness_bsm.size, NATIVE_SIZE)
        self.assertEqual(
            hashlib.sha256(harness_bsm.tobytes()).hexdigest(),
            hashlib.sha256(legacy_bsm.tobytes()).hexdigest(),
        )

    def test_02_format_roundtrip_png_dds_tga(self) -> None:
        with Image.open(KIDO_PATH) as src:
            large = src.convert("RGBA")
        small = generate_small_advisor(large.resize((624, 840), Image.Resampling.LANCZOS))
        self.assertEqual(small.size, ADVISOR_SIZE)

        for img in (large, small):
            for fmt in ("png", "dds", "tga"):
                raw = encode_portrait_bytes(img, fmt, dds_mipmaps=1)
                verify_encoded_bytes(raw, img, fmt)
                if fmt == "dds":
                    self.assertEqual(raw[:4], b"DDS ")
                    self.assertEqual(struct.unpack_from("<I", raw, 88)[0], 32)

        # Multi-mipmap DDS roundtrip
        dds_mip = encode_portrait_bytes(large, "dds", dds_mipmaps=4)
        self.assertEqual(struct.unpack_from("<I", dds_mip, 28)[0], 4)
        verify_encoded_bytes(dds_mip, large, "dds")

    def test_03_canonical_backgrounds(self) -> None:
        bg_classic = generate_background("hoi4_classic", size=NATIVE_SIZE)
        self.assertEqual(bg_classic.size, NATIVE_SIZE)
        arr = np.asarray(bg_classic.convert("RGB"), dtype=np.float32)

        with Image.open(KIDO_PATH) as k_im, Image.open(PAVEL_PATH) as p_im:
            k_arr = np.asarray(k_im.convert("RGB"), dtype=np.float32)
            p_arr = np.asarray(p_im.convert("RGB"), dtype=np.float32)

        # Compare upper-right / upper-left corner studio region where background is unobstructed.
        for sl_y, sl_x in [(slice(12, 22), slice(4, 16)), (slice(12, 22), slice(140, 152))]:
            ref_mean = 0.5 * (k_arr[sl_y, sl_x].mean(axis=(0, 1)) + p_arr[sl_y, sl_x].mean(axis=(0, 1)))
            gen_mean = arr[sl_y, sl_x].mean(axis=(0, 1))
            mae = float(np.mean(np.abs(gen_mean - ref_mean)))
            self.assertLess(mae, 8.0, f"Background mismatch {gen_mean} vs {ref_mean}")

        for preset in ("hoi4_dark", "kaiserreich", "tno"):
            other = generate_background(preset, size=NATIVE_SIZE)
            self.assertEqual(other.size, NATIVE_SIZE)

    def test_04_local_pipeline_both_orders_and_manual_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            bw_path = tmp_dir / "kido_bw.png"
            with Image.open(KIDO_PATH) as src:
                gray = ImageOps.grayscale(src.convert("RGB")).resize((312, 420), Image.Resampling.LANCZOS)
                gray.save(bw_path)

            base_job = PortraitJob(
                job_id="kido_bw_test",
                input_path=str(bw_path),
                character_name="JPN_kido_test",
                country_tag="JPN",
                backend="local",
                style_preset="hoi4_vanilla",
                background_preset="hoi4_classic",
                export_formats=["png", "dds"],
            )
            cmp_res = compare_orders(
                base_job,
                out_dir=tmp_dir / "runs",
                cache_dir=tmp_dir / "cache",
            )
            self.assertTrue(Path(cmp_res["comparison_png"]).is_file())
            self.assertTrue(Path(cmp_res["comparison_html"]).is_file())

            for run_data in cmp_res["runs"]:
                qa = run_data["qa"]
                self.assertIn(qa["overall_status"], ("PASS", "WARN"), msg=f"QA failed: {qa}")
                self.assertEqual(qa["overall_status"], "PASS", msg=f"Unexpected QA warnings/fails: {qa}")
                self.assertGreater(qa["metrics"]["final_fg_mean_chroma"], 8.0)
                self.assertLessEqual(qa["metrics"]["bsm_colors_used"], 256)
                rdir = Path(run_data["run_dir"])
                self.assertTrue((rdir / "review/stage_strip.png").is_file())
                self.assertTrue((rdir / "review/review.html").is_file())
                self.assertTrue(Path(run_data["exports"]["bsm_dds"]).is_file())
                self.assertTrue(Path(run_data["exports"]["small_png"]).is_file())

            # Manual hybrid override (--stylized-file)
            manual_job = PortraitJob(
                job_id="manual_hybrid",
                input_path=str(bw_path),
                country_tag="JPN",
                backend="manual",
                stylized_override=str(KIDO_PATH),
                export_formats=["png"],
            )
            m_res = run_job(manual_job, out_dir=tmp_dir / "runs", cache_dir=tmp_dir / "cache")
            self.assertIsNotNone(m_res.qa)
            self.assertEqual(m_res.qa.overall_status, "PASS")

    def test_05_fake_gsk_contract_exit4_cache_and_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            bin_dir = tmp_dir / "bin"
            bin_dir.mkdir()
            log_path = tmp_dir / "gsk_calls.jsonl"
            cfg_path = tmp_dir / "gsk_config.json"
            cfg_path.write_text('{"api_key": "dummy_test_only"}\n', encoding="utf-8")

            bw_input = tmp_dir / "input_bw.png"
            with Image.open(KIDO_PATH) as src:
                ImageOps.grayscale(src.convert("RGB")).resize((312, 420)).save(bw_input)

            old_gsk_bin = os.environ.get("GSK_BIN")
            old_gsk_cfg = os.environ.get("GSK_CONFIG")
            try:
                fake_gsk = _make_fake_gsk(bin_dir, log_path, KIDO_PATH, mode="ok")
                os.environ["GSK_BIN"] = str(fake_gsk)
                os.environ["GSK_CONFIG"] = str(cfg_path)
                client = GensparkClient()

                # 1. Doctor check
                doc = client.doctor()
                self.assertEqual(doc["auth_status"], "authenticated")
                self.assertEqual(doc["gsk_version"], "1.16.2-mock")

                # 2. Dry-run makes ZERO gsk img calls
                log_path.write_text("", encoding="utf-8")
                dry_job = PortraitJob(
                    job_id="gsk_dry",
                    input_path=str(bw_input),
                    country_tag="JPN",
                    backend="genspark",
                    pipeline_order="cutout_first",
                    genspark_model="gpt-image-2.5",
                    genspark_tier="sunburst",
                    dry_run=True,
                )
                dry_manifest = run_job(
                    dry_job,
                    out_dir=tmp_dir / "runs",
                    cache_dir=tmp_dir / "cache",
                    genspark_client=client,
                )
                self.assertEqual(dry_manifest.paid_calls_planned_or_executed, 2)
                self.assertEqual(log_path.read_text(encoding="utf-8").strip(), "")

                # 3. Real mock Genspark run + model flag gating
                live_job = PortraitJob(
                    job_id="gsk_live",
                    input_path=str(bw_input),
                    country_tag="JPN",
                    backend="genspark",
                    pipeline_order="cutout_first",
                    genspark_model="gpt-image-2.5",
                    genspark_tier="sunburst",
                    vlm_qa=True,
                    export_formats=["png"],
                )
                live_manifest = run_job(
                    live_job,
                    out_dir=tmp_dir / "runs",
                    cache_dir=tmp_dir / "cache",
                    genspark_client=client,
                )
                self.assertEqual(live_manifest.qa.overall_status, "PASS")
                self.assertIsNotNone(live_manifest.qa.vlm_review)

                calls = [json.loads(line)["argv"] for line in log_path.read_text(encoding="utf-8").splitlines()]
                img_calls = [c for c in calls if c[0] == "img"]
                analyze_calls = [c for c in calls if c[0] == "analyze"]
                self.assertEqual(len(img_calls), 2)
                self.assertEqual(len(analyze_calls), 1)
                self.assertIn("fal-bria-rmbg", img_calls[0])
                self.assertNotIn("--tier", img_calls[0])
                self.assertIn("gpt-image-2.5", img_calls[1])
                self.assertIn("--tier", img_calls[1])
                self.assertNotIn("--thinking_level", img_calls[1])

                # 4. Cache hit when only background_preset / framing changes -> ZERO new img calls!
                before_count = len(calls)
                rethemed = PortraitJob(
                    job_id="gsk_rethemed",
                    input_path=str(bw_input),
                    country_tag="JPN",
                    backend="genspark",
                    pipeline_order="cutout_first",
                    genspark_model="gpt-image-2.5",
                    genspark_tier="sunburst",
                    background_preset="kaiserreich",
                    framing=FramingSpec(zoom=1.06),
                    export_formats=["png"],
                )
                rethemed_manifest = run_job(
                    rethemed,
                    out_dir=tmp_dir / "runs",
                    cache_dir=tmp_dir / "cache",
                    genspark_client=client,
                )
                self.assertEqual(rethemed_manifest.paid_calls_planned_or_executed, 0)
                calls_after = [json.loads(line)["argv"] for line in log_path.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(calls_after), before_count)

                # 5. Nano Banana 2.1 thinking_level gating check
                nb_argv = client.build_img_argv(
                    prompt="test",
                    model="nano-banana-2.1",
                    output_path=tmp_dir / "nb.png",
                    image_urls=[str(bw_input)],
                    tier="sunburst",
                    thinking_level="high",
                )
                self.assertIn("--thinking_level", nb_argv)
                self.assertNotIn("--tier", nb_argv)

                # 6. Exit code 4 recovery (download-only, never re-submits gsk img!)
                log_exit4 = tmp_dir / "gsk_exit4.jsonl"
                fake_exit4 = _make_fake_gsk(bin_dir, log_exit4, KIDO_PATH, mode="exit4")
                os.environ["GSK_BIN"] = str(fake_exit4)
                client_exit4 = GensparkClient()
                out_recovered = tmp_dir / "recovered.png"
                res4 = client_exit4.stylize(
                    bw_input,
                    "Colorize portrait",
                    out_recovered,
                    model="gpt-image-2.5",
                    tier="sunburst",
                )
                self.assertTrue(res4.recovered_download)
                self.assertTrue(out_recovered.is_file())
                calls4 = [json.loads(line)["argv"] for line in log_exit4.read_text(encoding="utf-8").splitlines()]
                self.assertEqual([c[0] for c in calls4], ["img", "download"])
            finally:
                if old_gsk_bin is None:
                    os.environ.pop("GSK_BIN", None)
                else:
                    os.environ["GSK_BIN"] = old_gsk_bin
                if old_gsk_cfg is None:
                    os.environ.pop("GSK_CONFIG", None)
                else:
                    os.environ["GSK_CONFIG"] = old_gsk_cfg

    def test_06_safe_apply_and_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            bw_path = tmp_dir / "bw.png"
            with Image.open(KIDO_PATH) as src:
                ImageOps.grayscale(src.convert("RGB")).resize((312, 420)).save(bw_path)

            job = PortraitJob(
                job_id="apply_case",
                input_path=str(bw_path),
                country_tag="UTP",
                output_basename="UTP_test_leader",
                backend="local",
                export_formats=["png"],
            )
            manifest = run_job(job, out_dir=tmp_dir / "runs", cache_dir=tmp_dir / "cache")
            run_dir = Path(manifest.run_dir)

            fake_mod = tmp_dir / "fake_mod"
            existing_target = fake_mod / "gfx/leaders/UTP/UTP_test_leader.png"
            existing_target.parent.mkdir(parents=True, exist_ok=True)
            original_bytes = b"ORIGINAL_PORTRAIT_SENTINEL"
            existing_target.write_bytes(original_bytes)

            # Refuses overwrite by default
            with self.assertRaises(FileExistsError):
                apply_run(
                    run_dir=run_dir,
                    mod_root=fake_mod,
                    country_tag="UTP",
                    basename="UTP_test_leader",
                    include_small=True,
                )

            # Refuses invalid basename with spaces
            with self.assertRaises(ValueError):
                apply_run(
                    run_dir=run_dir,
                    mod_root=fake_mod,
                    country_tag="UTP",
                    basename="bad name",
                )

            # Applies cleanly with --allow-overwrite
            applied = apply_run(
                run_dir=run_dir,
                mod_root=fake_mod,
                country_tag="UTP",
                basename="UTP_test_leader",
                variant="bsm",
                ext="png",
                include_small=True,
                allow_overwrite=True,
            )
            self.assertNotEqual(existing_target.read_bytes(), original_bytes)
            small_target = fake_mod / "gfx/interface/ideas/UTP_test_leader_advisor.png"
            self.assertTrue(small_target.is_file())
            self.assertIn("GFX_UTP_test_leader", applied["snippets"]["gfx"])

            # Rollback restores exact original bytes and deletes newly created small advisor file
            rollback_apply(Path(applied["apply_manifest"]))
            self.assertEqual(existing_target.read_bytes(), original_bytes)
            self.assertFalse(small_target.exists())

    def test_07_batch_and_character_scanner(self) -> None:
        self.assertTrue(UTP_CHAR_PATH.is_file())
        chars = scan_generic_characters(UTP_CHAR_PATH, country_tag="UTP")
        self.assertGreaterEqual(len(chars), 3)
        ids = {c["character_name"] for c in chars}
        self.assertIn("UTP_archon_aurelius", ids)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            bw_path = tmp_dir / "bw.png"
            with Image.open(KIDO_PATH) as src:
                ImageOps.grayscale(src.convert("RGB")).resize((312, 420)).save(bw_path)
            batch_json = tmp_dir / "batch.json"
            batch_json.write_text(
                json.dumps(
                    {
                        "defaults": {"backend": "local", "export_formats": ["png"]},
                        "jobs": [
                            {"job_id": "b1", "input_path": str(bw_path), "country_tag": "UTP"},
                            {"job_id": "b2", "input_path": str(bw_path), "country_tag": "JPN", "background_preset": "kaiserreich"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            summary = run_batch(batch_json, out_dir=tmp_dir / "batch_out", cache_dir=tmp_dir / "cache")
            self.assertEqual(summary["count"], 2)
            self.assertTrue(Path(summary["metrics_csv"]).is_file())
            self.assertTrue(Path(summary["batch_review_html"]).is_file())


if __name__ == "__main__":
    unittest.main()
