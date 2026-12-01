"""Safe mod deployment, atomic backup/rollback, script snippet generation, and character scanner."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .cache import atomic_write_bytes, sha256_bytes, sha256_file
from .models import validate_country_tag, validate_safe_slug, validate_within_dir

_GENERIC_PORTRAIT_RE = re.compile(r"\b(?:large|small)\s*=\s*\"?([A-Za-z0-9_.*-]*generic[A-Za-z0-9_.*-]*)\"?", re.IGNORECASE)


def generate_snippets(
    *,
    country_tag: str,
    basename: str,
    large_rel_path: str,
    small_rel_path: str | None = None,
) -> dict[str, str]:
    """Generate BSM-style `.gfx` and `common/characters/<TAG>.txt` snippets (2-space indent)."""
    tag = validate_country_tag(country_tag) or "GEN"
    clean_base = validate_safe_slug(basename, "basename")
    stem = clean_base if clean_base.upper().startswith(f"{tag}_") else f"{tag}_{clean_base}"
    large_sprite = f"GFX_{stem}"

    gfx_lines = [
        "spriteTypes = {",
        "  spriteType = {",
        f'    name = "{large_sprite}"',
        f'    texturefile = "{large_rel_path}"',
        "  }",
    ]
    char_lines = [
        "portraits = {",
        "  civilian = {",
        f"    large = {large_sprite}",
        "  }",
    ]
    if small_rel_path:
        small_sprite = f"GFX_idea_{stem}"
        gfx_lines.extend(
            [
                "  spriteType = {",
                f'    name = "{small_sprite}"',
                f'    texturefile = "{small_rel_path}"',
                "  }",
            ]
        )
        char_lines.extend(
            [
                "  army = {",
                f"    small = {small_sprite}",
                "  }",
            ]
        )
    gfx_lines.append("}")
    char_lines.append("}")
    return {
        "large_sprite": large_sprite,
        "gfx": "\n".join(gfx_lines),
        "character": "\n".join(char_lines),
    }


def _safe_target_file(base_dir: Path, rel_parts: list[str]) -> Path:
    for part in rel_parts:
        validate_safe_slug(part, "path segment")
    target = base_dir.joinpath(*rel_parts)
    validate_within_dir(target, base_dir, "mod destination")
    if target.is_symlink():
        raise ValueError(f"Refusing to write through symlink: {target}")
    return target


def apply_run(
    *,
    run_dir: Path,
    mod_root: Path,
    country_tag: str,
    basename: str,
    variant: str = "bsm",
    ext: str = "png",
    include_small: bool = False,
    allow_overwrite: bool = False,
) -> dict[str, Any]:
    """Safely copy generated portrait artifacts from run_dir into mod_root with rollback records."""
    tag = validate_country_tag(country_tag)
    if not tag:
        raise ValueError("apply_run requires a valid country_tag (e.g., JPN, UTP)")
    clean_base = validate_safe_slug(basename, "basename")
    fmt = ext.lower().lstrip(".")
    if fmt not in ("png", "dds", "tga"):
        raise ValueError(f"Unsupported format for apply: {ext}")
    if variant not in ("bsm", "clean"):
        raise ValueError(f"Unsupported variant for apply: {variant}")

    manifest_file = run_dir / "manifest.json"
    if not manifest_file.is_file():
        raise FileNotFoundError(f"Run manifest not found: {manifest_file}")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    exports = manifest.get("exports", {})

    large_key = f"{variant}_{fmt}"
    if large_key not in exports:
        raise FileNotFoundError(f"Export {large_key!r} not present in {manifest_file}")
    src_large = Path(exports[large_key])

    leaders_dir = mod_root / "gfx/leaders"
    dest_large = _safe_target_file(leaders_dir, [tag, f"{clean_base}.{fmt}"])

    operations: list[tuple[Path, Path]] = [(src_large, dest_large)]
    small_rel_path: str | None = None
    if include_small:
        small_key = f"small_{fmt}"
        if small_key not in exports:
            raise FileNotFoundError(f"Export {small_key!r} not present in {manifest_file}")
        ideas_dir = mod_root / "gfx/interface/ideas"
        dest_small = _safe_target_file(ideas_dir, [f"{clean_base}_advisor.{fmt}"])
        operations.append((Path(exports[small_key]), dest_small))
        small_rel_path = dest_small.relative_to(mod_root).as_posix()

    # Preflight overwrite check before writing any file.
    for _, dst in operations:
        if dst.exists() and not allow_overwrite:
            raise FileExistsError(
                f"Destination already exists (pass --allow-overwrite to back up & replace): {dst}"
            )

    backup_dir = run_dir / "apply_backups"
    entries: list[dict[str, Any]] = []
    for src, dst in operations:
        raw_new = src.read_bytes()
        existed = dst.exists()
        backup_path: str | None = None
        prev_sha: str | None = None
        if existed:
            raw_old = dst.read_bytes()
            prev_sha = sha256_bytes(raw_old)
            rel_dst = dst.relative_to(mod_root)
            b_path = backup_dir / rel_dst
            atomic_write_bytes(b_path, raw_old)
            backup_path = str(b_path)

        atomic_write_bytes(dst, raw_new)
        entries.append(
            {
                "source": str(src),
                "destination": str(dst),
                "relative_to_mod": dst.relative_to(mod_root).as_posix(),
                "existed_before": existed,
                "previous_sha256": prev_sha,
                "backup_path": backup_path,
                "written_sha256": sha256_bytes(raw_new),
            }
        )

    large_rel = dest_large.relative_to(mod_root).as_posix()
    snippets = generate_snippets(
        country_tag=tag,
        basename=clean_base,
        large_rel_path=large_rel,
        small_rel_path=small_rel_path,
    )
    apply_record = {
        "applied_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_dir": str(run_dir),
        "mod_root": str(mod_root),
        "variant": variant,
        "format": fmt,
        "entries": entries,
        "snippets": snippets,
    }
    apply_manifest_path = run_dir / "apply_manifest.json"
    atomic_write_bytes(
        apply_manifest_path,
        (json.dumps(apply_record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    return {"apply_manifest": str(apply_manifest_path), **apply_record}


def rollback_apply(apply_manifest_path: Path, *, force: bool = False) -> dict[str, Any]:
    """Restore previous overwritten files or remove newly created portrait files."""
    record = json.loads(apply_manifest_path.read_text(encoding="utf-8"))
    results: list[dict[str, Any]] = []
    for entry in record.get("entries", []):
        dst = Path(entry["destination"])
        if dst.exists():
            current_sha = sha256_file(dst)
            if current_sha != entry["written_sha256"] and not force:
                raise RuntimeError(
                    f"Destination modified after apply (use --force to override): {dst}"
                )
        if entry["existed_before"]:
            b_path = Path(entry["backup_path"])
            if not b_path.is_file():
                raise FileNotFoundError(f"Missing backup file for rollback: {b_path}")
            atomic_write_bytes(dst, b_path.read_bytes())
            results.append({"destination": str(dst), "action": "restored"})
        else:
            if dst.exists():
                dst.unlink()
            results.append({"destination": str(dst), "action": "deleted_new"})
    record["rolled_back_at_utc"] = datetime.now(timezone.utc).isoformat()
    atomic_write_bytes(
        apply_manifest_path,
        (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    return {"apply_manifest": str(apply_manifest_path), "results": results}


def scan_generic_characters(character_file: Path, *, country_tag: str = "") -> list[dict[str, Any]]:
    """Read-only parser finding characters using generic portraits in common/characters/*.txt."""
    tag = validate_country_tag(country_tag) if country_tag else validate_country_tag(character_file.stem.split("_")[0]) if _looks_like_tag(character_file.stem) else ""
    text = character_file.read_text(encoding="utf-8-sig")
    results: list[dict[str, Any]] = []

    depth = 0
    current_char: str | None = None
    char_start_line = 0
    char_generics: list[str] = []

    for line_no, raw_line in enumerate(text.splitlines(), 1):
        active = raw_line.split("#", 1)[0]
        stripped = active.strip()
        if not stripped:
            continue

        if depth == 1:
            m = re.match(r"^([A-Za-z0-9_.-]+)\s*=\s*\{", stripped)
            if m:
                current_char = m.group(1)
                char_start_line = line_no
                char_generics = []

        if current_char is not None:
            for gm in _GENERIC_PORTRAIT_RE.finditer(stripped):
                char_generics.append(gm.group(1))

        depth += stripped.count("{") - stripped.count("}")
        if depth <= 1 and current_char is not None:
            if char_generics:
                results.append(
                    {
                        "job_id": current_char.lower(),
                        "character_name": current_char,
                        "country_tag": tag,
                        "output_basename": current_char,
                        "input_path": f"TODO/{current_char}.png",
                        "source_file": str(character_file),
                        "line": char_start_line,
                        "current_generic_portraits": sorted(set(char_generics)),
                        "backend": "genspark",
                        "pipeline_order": "cutout_first",
                        "style_preset": "hoi4_vanilla",
                        "background_preset": "hoi4_classic",
                    }
                )
            current_char = None
            char_generics = []

    return results


def _looks_like_tag(stem: str) -> bool:
    return bool(re.match(r"^[A-Z0-9]{2,4}$", stem.upper()))
