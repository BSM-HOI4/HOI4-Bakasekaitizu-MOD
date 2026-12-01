#!/usr/bin/env python3
"""Register curated real hand-drawn Japan goal icons in BSM_jpn_goals(.gfx/_shine.gfx)."""
from __future__ import annotations

import hashlib
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MOD = ROOT / "bakasekai"
sys.path.insert(0, str(ROOT / "tools"))
import verify_jpn_scenario as v  # noqa: E402


def clean_stem(name: str) -> str:
    stem = re.sub(r"\.[^.]+$", "", name)
    stem = re.sub(r"^(?:GFX_|focus_|goal_)+", "", stem)
    stem = re.sub(r"-(?:248360|331\d+|252\d+|739\d+|41\d|42\d|6048|6201|6202|6470)$", "", stem)
    stem = re.sub(r"[^A-Za-z0-9_]+", "_", stem).strip("_")
    return stem.lower()


def collect_existing_hashes() -> tuple[set[str], set[str], set[str]]:
    sprites: dict[str, str] = {}
    shines: set[str] = set()
    for gf in sorted((MOD / "interface").rglob("*.gfx")):
        if gf.name in {"BSM_jpn_goals.gfx", "BSM_jpn_goals_shine.gfx"}:
            continue
        try:
            nodes = v.parse(gf.read_text(encoding="utf-8-sig", errors="replace"))
        except Exception:
            continue
        for block_node in nodes:
            if block_node.key.lower() != "spritetypes" or not isinstance(block_node.value, list):
                continue
            for st in block_node.value:
                if st.key.lower() != "spritetype" or not isinstance(st.value, list):
                    continue
                nm = v.field(st.value, "name")
                tx = v.field(st.value, "texturefile") or v.field(st.value, "textureFile")
                if not (isinstance(nm, str) and isinstance(tx, str)):
                    continue
                tex = tx.replace("\\", "/")
                if nm.endswith("_shine"):
                    shines.add(nm[:-6])
                elif not tex.startswith("/") and (MOD / tex).is_file():
                    sprites[nm] = tex
    used_hashes = {
        hashlib.sha1((MOD / tex).read_bytes()).hexdigest()
        for nm, tex in sprites.items()
        if nm in shines
    }
    jpn_custom_stems = {
        clean_stem(pathlib.Path(tex).name)
        for nm, tex in sprites.items()
        if nm in shines and nm.startswith("GFX_JPN_")
    }
    return used_hashes, set(sprites.keys()), jpn_custom_stems


def shine_entry(name: str, tex: str) -> str:
    return f"""  spriteType = {{
    name = "{name}_shine"
    texturefile = "{tex}"
    effectFile = "gfx/FX/buttonstate.lua"
    animation = {{
      animationmaskfile = "{tex}"
      animationtexturefile = "gfx/interface/goals/shine_overlay.dds"
      animationrotation = -90.0
      animationlooping = no
      animationtime = 0.75
      animationdelay = 0
      animationblendmode = "add"
      animationtype = "scrolling"
      animationrotationoffset = {{
        x = 0.0
        y = 0.0
      }}
      animationtexturescale = {{
        x = 1.0
        y = 1.0
      }}
    }}
    animation = {{
      animationmaskfile = "{tex}"
      animationtexturefile = "gfx/interface/goals/shine_overlay.dds"
      animationrotation = 90.0
      animationlooping = no
      animationtime = 0.75
      animationdelay = 0
      animationblendmode = "add"
      animationtype = "scrolling"
      animationrotationoffset = {{
        x = 0.0
        y = 0.0
      }}
      animationtexturescale = {{
        x = 1.0
        y = 1.0
      }}
    }}
    legacy_lazy_load = no
  }}"""


def main() -> int:
    proc_dir = MOD / "gfx/interface/goals/bsm_jpn"
    if proc_dir.exists():
        shutil.rmtree(proc_dir)

    used_hashes, existing_names, jpn_custom_stems = collect_existing_hashes()
    entries: list[tuple[str, str]] = []
    seen_names = set(existing_names)
    seen_top_stems = set(jpn_custom_stems)

    for sub in ["JAP_kodoha", "JAP_tokugawa", "JAP_toseiha", "jap", "."]:
        folder = MOD / "gfx/interface/goals" / sub
        tag = "top" if sub == "." else sub.lower()
        candidates = sorted(
            folder.iterdir(),
            key=lambda p: (0 if p.suffix.lower() == ".dds" else 1, p.name),
        )
        for path in candidates:
            if not path.is_file() or path.suffix.lower() not in {".dds", ".png"}:
                continue
            if " " in path.name or "old" in path.name.lower():
                continue
            if sub == "." and not (
                path.name.startswith("GFX_JAP") or path.name.startswith("GFX_JPN")
            ):
                continue
            stem = clean_stem(path.name)
            if sub == "." and stem in seen_top_stems:
                continue
            digest = hashlib.sha1(path.read_bytes()).hexdigest()
            if digest in used_hashes:
                continue
            used_hashes.add(digest)
            if sub == ".":
                seen_top_stems.add(stem)
            tex = path.relative_to(MOD).as_posix()
            base = f"GFX_bsm_jpn_art_{tag}_{stem}"
            candidate = base
            idx = 2
            while candidate in seen_names or f"{candidate}_shine" in seen_names:
                candidate = f"{base}_{idx}"
                idx += 1
            seen_names.add(candidate)
            seen_names.add(f"{candidate}_shine")
            entries.append((candidate, tex))

    goals_lines = [
        "# Generated by tools/build_jpn_goal_gfx.py — real hand-drawn Japan goal art",
        "spriteTypes = {",
    ]
    shine_lines = [
        "# Generated by tools/build_jpn_goal_gfx.py — shine sprites for real hand-drawn Japan goal art",
        "spriteTypes = {",
    ]
    for name, tex in entries:
        goals_lines.append(
            f'  spriteType = {{\n    name = "{name}"\n    texturefile = "{tex}"\n  }}'
        )
        shine_lines.append(shine_entry(name, tex))
    goals_lines.append("}")
    shine_lines.append("}")

    (MOD / "interface/BSM_jpn_goals.gfx").write_text("\n".join(goals_lines) + "\n", encoding="utf-8")
    (MOD / "interface/BSM_jpn_goals_shine.gfx").write_text("\n".join(shine_lines) + "\n", encoding="utf-8")
    print(f"Registered {len(entries)} verified hand-drawn Japan goal sprites.")
    for name, tex in entries:
        print(f"  {name} -> {tex}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
