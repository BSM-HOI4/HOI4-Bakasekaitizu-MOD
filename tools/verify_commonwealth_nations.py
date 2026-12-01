#!/usr/bin/env python3
"""Comprehensive static verification for the 12 Commonwealth & linked nations.

Covers: CAN, ZAF, AST, HRH, IND, ERO, MDV, JEY, GGY, GIB, IRE, POS.
Does not execute the HOI4 runtime engine.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "bakasekai"

TOKEN = re.compile(r'\s+|#[^\n]*|"(?:\\.|[^"\\])*"|[{}]|[<>=!]+|[^\s{}<>=!"#]+')
LOC_KEY = re.compile(r'^\s*([^\s:#]+):(\d*)\s+"((?:\\.|[^"\\])*)"\s*$')

TRIGGER_BLOCKS = {
    "available",
    "visible",
    "bypass",
    "cancel",
    "limit",
    "trigger",
    "enable",
    "abort",
    "allow",
    "modifier",
    "ai_will_do",
    "ai_chance",
}

EFFECT_ONLY_KEYS = {
    "add_political_power",
    "add_stability",
    "add_war_support",
    "add_ideas",
    "remove_ideas",
    "swap_ideas",
    "add_timed_idea",
    "country_event",
    "news_event",
    "add_opinion_modifier",
    "remove_opinion_modifier",
    "set_politics",
    "add_popularity",
    "promote_character",
    "recruit_character",
    "add_research_slot",
    "add_manpower",
    "add_equipment_to_stockpile",
    "add_building_construction",
    "add_extra_state_shared_building_slots",
    "add_offsite_building",
    "add_tech_bonus",
    "add_doctrine_cost_reduction",
    "add_to_variable",
    "set_variable",
    "clamp_variable",
    "clamp_temp_variable",
    "set_country_flag",
    "set_global_flag",
}

NATION_SPECS = {
    "CAN": {
        "history": "CAN - Canada.txt",
        "chars": "CAN.txt",
        "focus": "canada.txt",
        "events": "CAN_scenario_events.txt",
        "ns": "can_bsm",
        "ideas": "CAN_scenario.txt",
        "dec_cat": "CAN_scenario.txt",
        "dec": "CAN_scenario.txt",
        "op": "CAN_opinion_modifiers.txt",
        "ai": "CAN_strategies.txt",
        "loc": "CAN_scenario_l_japanese.yml",
        "prefix": "CAN_cw_",
        "min_new_focus": 24,
    },
    "ZAF": {
        "history": "ZAF - South Africa.txt",
        "chars": ["SAF.txt", "ZAF.txt"],
        "focus": "south_africa.txt",
        "events": "ZAF_scenario_events.txt",
        "ns": "zaf_bsm",
        "ideas": "ZAF_scenario.txt",
        "dec_cat": "ZAF_scenario.txt",
        "dec": "ZAF_scenario.txt",
        "op": "ZAF_opinion_modifiers.txt",
        "ai": "ZAF_strategies.txt",
        "loc": "ZAF_scenario_l_japanese.yml",
        "prefix": "ZAF_cw_",
        "min_new_focus": 24,
    },
    "AST": {
        "history": "AST - Australia.txt",
        "chars": "AST.txt",
        "focus": "AST_second_emu_war.txt",
        "events": "AST_commonwealth_events.txt",
        "ns": "ast_bsm",
        "ideas": "AST_commonwealth_ideas.txt",
        "dec_cat": "AST_commonwealth_category.txt",
        "dec": "AST_commonwealth_decisions.txt",
        "op": "AST_commonwealth_opinion_modifiers.txt",
        "ai": "AST_strategies.txt",
        "loc": "AST_commonwealth_l_japanese.yml",
        "prefix": "AST_cw_",
        "min_new_focus": 20,
        "preserve_prefix": ("AST_sew_", 15),
    },
    "HRH": {
        "history": "HRH - Hat river.txt",
        "chars": "HRH.txt",
        "focus": "HRH_First.txt",
        "events": "HRH_commonwealth_events.txt",
        "ns": "hrh_bsm",
        "ideas": "HRH_commonwealth_ideas.txt",
        "dec_cat": "HRH_commonwealth_category.txt",
        "dec": "HRH_commonwealth_decisions.txt",
        "op": "HRH_commonwealth_opinion_modifiers.txt",
        "ai": "HRH_strategies.txt",
        "loc": "HRH_commonwealth_l_japanese.yml",
        "prefix": "HRH_cw_",
        "min_new_focus": 18,
        "preserve_prefix": ("HRH_focus_", 13),
    },
    "IND": {
        "history": "IND - British Raj.txt",
        "chars": "IND.txt",
        "focus": ["IND_bsm_shared.txt", "india_bsm_commonwealth.txt"],
        "events": "IND_commonwealth_events.txt",
        "ns": "ind_cw",
        "ideas": "IND_commonwealth_ideas.txt",
        "dec_cat": "IND_commonwealth_category.txt",
        "dec": "IND_commonwealth_decisions.txt",
        "op": "IND_commonwealth_opinion_modifiers.txt",
        "ai": "IND_strategies.txt",
        "loc": "IND_commonwealth_l_japanese.yml",
        "prefix": "IND_cw_",
        "min_new_focus": 15,
    },
    "ERO": {
        "history": "ERO - Eromanga Islands.txt",
        "chars": "ERO.txt",
        "focus": "eromanga.txt",
        "events": "ERO_scenario_events.txt",
        "ns": "ero_bsm",
        "ideas": "ERO_scenario.txt",
        "dec_cat": "ERO_scenario.txt",
        "dec": "ERO_scenario.txt",
        "op": "ERO_opinion_modifiers.txt",
        "ai": "ERO_strategies.txt",
        "loc": "ERO_scenario_l_japanese.yml",
        "prefix": "ERO_cw_",
        "min_new_focus": 20,
    },
    "MDV": {
        "history": "MDV - Maldives.txt",
        "chars": "MDV.txt",
        "focus": "maldives.txt",
        "events": "MDV_scenario_events.txt",
        "ns": "mdv_bsm",
        "ideas": "MDV_scenario.txt",
        "dec_cat": "MDV_scenario.txt",
        "dec": "MDV_scenario.txt",
        "op": "MDV_opinion_modifiers.txt",
        "ai": "MDV_strategies.txt",
        "loc": "MDV_scenario_l_japanese.yml",
        "prefix": "MDV_cw_",
        "min_new_focus": 22,
    },
    "JEY": {
        "history": "JEY - Jersey.txt",
        "chars": "JEY.txt",
        "focus": "jersey.txt",
        "events": "JEY_scenario_events.txt",
        "ns": "jey_bsm",
        "ideas": "JEY_scenario.txt",
        "dec_cat": "JEY_scenario.txt",
        "dec": "JEY_scenario.txt",
        "op": "JEY_opinion_modifiers.txt",
        "ai": "JEY_strategies.txt",
        "loc": "JEY_scenario_l_japanese.yml",
        "prefix": "JEY_cw_",
        "min_new_focus": 22,
    },
    "GGY": {
        "history": "GGY - Guernsey.txt",
        "chars": "GGY.txt",
        "focus": "guernsey.txt",
        "events": "GGY_scenario_events.txt",
        "ns": "ggy_bsm",
        "ideas": "GGY_scenario.txt",
        "dec_cat": "GGY_scenario.txt",
        "dec": "GGY_scenario.txt",
        "op": "GGY_opinion_modifiers.txt",
        "ai": "GGY_strategies.txt",
        "loc": "GGY_scenario_l_japanese.yml",
        "prefix": "GGY_cw_",
        "min_new_focus": 27,
    },
    "GIB": {
        "history": "GIB - Gibraltal.txt",
        "chars": "GIB.txt",
        "focus": "gibraltar.txt",
        "events": "GIB_scenario_events.txt",
        "ns": "gib_bsm",
        "ideas": "GIB_scenario.txt",
        "dec_cat": "GIB_scenario.txt",
        "dec": "GIB_scenario.txt",
        "op": "GIB_opinion_modifiers.txt",
        "ai": "GIB_strategies.txt",
        "loc": "GIB_scenario_l_japanese.yml",
        "prefix": "GIB_cw_",
        "min_new_focus": 24,
    },
    "IRE": {
        "history": "IRE - Ireland.txt",
        "chars": "IRE.txt",
        "focus": "ireland.txt",
        "events": "IRE_scenario_events.txt",
        "ns": "ire_bsm",
        "ideas": "IRE_scenario.txt",
        "dec_cat": "IRE_scenario.txt",
        "dec": "IRE_scenario.txt",
        "op": "IRE_opinion_modifiers.txt",
        "ai": "IRE_strategies.txt",
        "loc": "IRE_scenario_l_japanese.yml",
        "prefix": "IRE_cw_",
        "min_new_focus": 24,
    },
    "POS": {
        "history": "POS - Sealand.txt",
        "chars": "POS.txt",
        "focus": "POS.txt",
        "events": "POS_commonwealth_events.txt",
        "ns": "pos_bsm",
        "ideas": "POS_commonwealth_ideas.txt",
        "dec_cat": "POS_commonwealth_categories.txt",
        "dec": "POS_commonwealth_decisions.txt",
        "op": "POS_commonwealth_opinion_modifiers.txt",
        "loc": "POS_commonwealth_l_japanese.yml",
        "prefix": "POS_cw_",
        "min_new_focus": 15,
        "min_total_focus": 66,
    },
}


@dataclass
class Entry:
    key: str
    op: str = ""
    value: str | list["Entry"] = ""


def parse(text: str) -> list[Entry]:
    tokens = []
    cursor = 0
    for match in TOKEN.finditer(text):
        if match.start() != cursor:
            raise ValueError(f"unrecognized input near offset {cursor}")
        cursor = match.end()
        tok = match[0]
        if not tok.isspace() and not tok.startswith("#"):
            tokens.append(tok)
    if cursor != len(text):
        raise ValueError(f"unrecognized trailing input near offset {cursor}")
    idx = 0

    def block(nested: bool = False) -> list[Entry]:
        nonlocal idx
        res: list[Entry] = []
        while idx < len(tokens):
            key = tokens[idx]
            idx += 1
            if key == "}":
                if not nested:
                    raise ValueError("unmatched closing brace")
                return res
            if key == "{" or key in ("=", "<", ">", "<=", ">=", "!="):
                raise ValueError(f"expected key, got {key}")
            if idx == len(tokens) or tokens[idx] not in ("=", "<", ">", "<=", ">=", "!="):
                res.append(Entry(key))
                continue
            op = tokens[idx]
            idx += 1
            if idx == len(tokens):
                raise ValueError(f"missing value for {key}")
            val = tokens[idx]
            idx += 1
            if val == "{":
                val_node: str | list[Entry] = block(True)
            elif val in ("}", "=", "<", ">", "<=", ">=", "!="):
                raise ValueError(f"invalid value for {key}: {val}")
            else:
                val_node = val
            res.append(Entry(key, op, val_node))
        if nested:
            raise ValueError("unclosed brace")
        return res

    return block()


def bare(val: str | list[Entry]) -> str:
    return val.strip('"') if isinstance(val, str) else ""


def values(entries: list[Entry], key: str):
    return [e.value for e in entries if e.key == key]


def scalar(entries: list[Entry], key: str, default=None):
    found = values(entries, key)
    return bare(found[0]) if found and isinstance(found[0], str) else default


def walk(entries: list[Entry]):
    for e in entries:
        yield e
        if isinstance(e.value, list):
            yield from walk(e.value)


def collect_global_tech_categories() -> set[str]:
    cats: set[str] = set()
    tech_dir = MOD / "common/technologies"
    for p in tech_dir.glob("*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="ignore")
        for m in re.finditer(r"categories\s*=\s*\{([^}]*)\}", txt):
            for tok in m.group(1).split():
                if not tok.startswith("#"):
                    cats.add(tok)
    tag_file = MOD / "common/technology_tags/00_technology.txt"
    if tag_file.is_file():
        txt = tag_file.read_text(encoding="utf-8-sig", errors="ignore")
        m = re.search(r"technology_categories\s*=\s*\{(.*?)\n\}", txt, re.S)
        if m:
            for line in m.group(1).splitlines():
                line = line.split("#", 1)[0].strip()
                if line and re.match(r"^[A-Za-z0-9_]+$", line):
                    cats.add(line)
    return cats


def collect_defined_ideas() -> set[str]:
    out: set[str] = set()
    for p in (MOD / "common/ideas").glob("**/*.txt"):
        try:
            entries = parse(p.read_text(encoding="utf-8-sig", errors="ignore"))
        except ValueError:
            continue
        for top in entries:
            if top.key == "ideas" and isinstance(top.value, list):
                for slot_block in top.value:
                    if isinstance(slot_block.value, list):
                        for idea_entry in slot_block.value:
                            out.add(idea_entry.key)
    for p in (MOD / "common/characters").glob("**/*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="ignore")
        for m in re.finditer(r"\bidea_token\s*=\s*([^\s{}#]+)", txt):
            out.add(m.group(1).strip('"'))
    return out


def collect_defined_opinion_modifiers() -> set[str]:
    out: set[str] = set()
    for p in (MOD / "common/opinion_modifiers").glob("**/*.txt"):
        try:
            entries = parse(p.read_text(encoding="utf-8-sig", errors="ignore"))
        except ValueError:
            continue
        for top in entries:
            if top.key == "opinion_modifiers" and isinstance(top.value, list):
                for item in top.value:
                    out.add(item.key)
    return out


def collect_defined_characters() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for p in (MOD / "common/characters").glob("**/*.txt"):
        try:
            entries = parse(p.read_text(encoding="utf-8-sig", errors="ignore"))
        except ValueError:
            continue
        for top in entries:
            if top.key == "characters" and isinstance(top.value, list):
                for ch in top.value:
                    roles = []
                    if isinstance(ch.value, list):
                        roles = [
                            scalar(c.value, "ideology") or ""
                            for c in ch.value
                            if c.key == "country_leader" and isinstance(c.value, list)
                        ]
                    out[ch.key] = roles
    return out


def collect_defined_events() -> set[str]:
    out: set[str] = set()
    for p in (MOD / "events").glob("**/*.txt"):
        txt = p.read_text(encoding="utf-8-sig", errors="ignore")
        for m in re.finditer(r"(?:country_event|news_event|state_event|unit_leader_event)\s*=\s*\{[^#]*?\bid\s*=\s*([A-Za-z0-9_.-]+)", txt):
            out.add(m.group(1))
    return out


def collect_all_japanese_locs() -> tuple[dict[str, list[Path]], list[str]]:
    locs: dict[str, list[Path]] = defaultdict(list)
    errors: list[str] = []
    loc_dir = MOD / "localisation/japanese"
    for p in sorted(loc_dir.rglob("*.yml")):
        if p.name.startswith("replace") or "/replace/" in str(p):
            continue
        raw = p.read_bytes()
        text = raw.decode("utf-8-sig", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped == "l_japanese:":
                continue
            m = re.match(r"^\s*([^\s:#]+):\d*\s+", line)
            if m:
                locs[m.group(1)].append(p)
    return locs, errors


LEGACY_EXTENDED_FOCUS_FILES = {"AST_second_emu_war.txt", "HRH_First.txt", "POS.txt"}


NON_SHARED_BUILDINGS = {
    "infrastructure", "air_base", "radar_station", "anti_air_building",
    "naval_base", "bunker", "coastal_bunker", "supply_node", "rail_way",
}

FORBIDDEN_MODIFIERS = {
    "air_interception_attack_factor",
    "improve_relations_maintain_cost",
    "air_strategic_bomber_attack_factor",
}


def check_script_safety(path: Path, entries: list[Entry], valid_tech_cats: set[str], valid_ideas: set[str],
                        valid_ops: set[str], valid_chars: dict[str, list[str]], valid_events: set[str], failures: list[str],
                        new_focus_prefix: str | None = None):
    rel = path.relative_to(ROOT)
    is_legacy_ext = path.name in LEGACY_EXTENDED_FOCUS_FILES and new_focus_prefix is not None

    def rec(nodes: list[Entry], in_trigger: bool, parent_key: str):
        for e in nodes:
            if is_legacy_ext and e.key in ("focus", "shared_focus") and isinstance(e.value, list):
                fid = scalar(e.value, "id") or ""
                if not fid.startswith(new_focus_prefix):
                    continue
            if in_trigger and e.key in EFFECT_ONLY_KEYS:
                failures.append(f"{rel}: effect '{e.key}' inside trigger block '{parent_key}'")
            if e.key in FORBIDDEN_MODIFIERS:
                failures.append(f"{rel}: deprecated/unknown modifier '{e.key}'")
            if e.key in ("clamp_variable", "clamp_temp_variable"):
                if not isinstance(e.value, list) or not any(c.key == "var" for c in e.value):
                    failures.append(f"{rel}: {e.key} missing 'var ='")
            if e.key == "set_country_flag" and isinstance(e.value, list):
                if not any(c.key == "flag" for c in e.value):
                    failures.append(f"{rel}: block set_country_flag missing 'flag ='")
            if e.key == "set_capital" and isinstance(e.value, str):
                failures.append(f"{rel}: legacy set_capital = {e.value} instead of block")
            if e.key == "free_building_slots" and isinstance(e.value, list):
                btype = scalar(e.value, "building", "")
                if btype in NON_SHARED_BUILDINGS and scalar(e.value, "include_locked"):
                    failures.append(f"{rel}: free_building_slots on non-shared '{btype}' must not use include_locked")
            if e.key == "ai_strategy" and isinstance(e.value, list):
                stype = scalar(e.value, "type", "")
                if stype == "naval_convoy_protection":
                    failures.append(f"{rel}: invalid ai_strategy type 'naval_convoy_protection' (use 'protect')")
            if e.key == "add_tech_bonus" and isinstance(e.value, list):
                for c in e.value:
                    if c.key == "category":
                        cat = bare(c.value)
                        if cat in ("land_doctrine", "naval_doctrine", "air_doctrine"):
                            failures.append(f"{rel}: add_tech_bonus uses doctrine category '{cat}' (use add_doctrine_cost_reduction)")
                        elif valid_tech_cats and cat not in valid_tech_cats:
                            failures.append(f"{rel}: add_tech_bonus uses unknown tech category '{cat}'")
            if e.key == "add_doctrine_cost_reduction" and isinstance(e.value, list):
                for c in e.value:
                    if c.key == "category":
                        cat = bare(c.value)
                        if cat not in ("land_doctrine", "naval_doctrine", "air_doctrine"):
                            failures.append(f"{rel}: add_doctrine_cost_reduction uses unknown category '{cat}'")
            if e.key in ("add_ideas", "remove_ideas", "has_idea") and isinstance(e.value, str):
                idea = bare(e.value)
                if not idea.startswith("$") and idea not in valid_ideas:
                    failures.append(f"{rel}: unknown idea '{idea}'")
            if e.key == "add_opinion_modifier" and isinstance(e.value, list):
                mod = scalar(e.value, "modifier")
                if mod and mod not in valid_ops:
                    failures.append(f"{rel}: unknown opinion modifier '{mod}'")
            if e.key == "promote_character":
                if isinstance(e.value, str):
                    ch = bare(e.value)
                    if ch not in valid_chars:
                        failures.append(f"{rel}: promote_character targets unknown char '{ch}'")
                    elif len(valid_chars[ch]) > 1:
                        failures.append(f"{rel}: promote_character = {ch} lacks ideology for multi-role leader {valid_chars[ch]}")
                elif isinstance(e.value, list):
                    ch = scalar(e.value, "character", "")
                    ideo = scalar(e.value, "ideology", "")
                    if ch not in valid_chars:
                        failures.append(f"{rel}: promote_character targets unknown char '{ch}'")
                    elif ideo and ideo not in valid_chars[ch]:
                        failures.append(f"{rel}: promote_character {ch} ideology '{ideo}' not in {valid_chars[ch]}")
            if e.key in ("country_event", "news_event") and isinstance(e.value, (str, list)):
                eid = bare(e.value) if isinstance(e.value, str) else scalar(e.value, "id")
                if eid and eid not in valid_events:
                    failures.append(f"{rel}: event call references unknown event '{eid}'")
            if e.key == "available" and "national_focus" in str(rel) and isinstance(e.value, list):
                if any(c.key == "has_war" and bare(c.value) == "yes" for c in e.value):
                    failures.append(f"{rel}: bare 'has_war = yes' directly in focus available block (blocks peaceful 1939-56 path)")
            if e.key in ("tag", "original_tag", "id") and isinstance(e.value, str) and bare(e.value) == "ENG":
                failures.append(f"{rel}: uses ENG instead of GBR")
            if isinstance(e.value, list):
                child_trigger = in_trigger or (e.key in TRIGGER_BLOCKS)
                rec(e.value, child_trigger, e.key)

    rec(entries, False, "<root>")


def resolve_focus_positions(focus_nodes: list[Entry], offset_x: int = 0) -> dict[str, tuple[int, int]]:
    by_id: dict[str, list[Entry]] = {}
    for f in focus_nodes:
        if isinstance(f.value, list):
            fid = scalar(f.value, "id")
            if fid:
                by_id[fid] = f.value

    memo: dict[str, tuple[int, int]] = {}
    visiting: set[str] = set()

    def get_pos(fid: str) -> tuple[int, int]:
        if fid in memo:
            return memo[fid]
        if fid in visiting:
            return (0, 0)
        visiting.add(fid)
        body = by_id[fid]
        raw_x = int(float(scalar(body, "x", "0")))
        raw_y = int(float(scalar(body, "y", "0")))
        rel = scalar(body, "relative_position_id")
        if rel and rel in by_id:
            rx, ry = get_pos(rel)
            pos = (rx + raw_x, ry + raw_y)
        else:
            pos = (raw_x + offset_x, raw_y)
        visiting.remove(fid)
        memo[fid] = pos
        return pos

    for fid in by_id:
        get_pos(fid)
    return memo


def check_focus_graph(path: Path, entries: list[Entry], failures: list[str], extra_shared: list[Entry] | None = None,
                      offset_x: int = 0, label: str = ""):
    rel = path.relative_to(ROOT)
    focus_nodes: list[Entry] = []
    for top in entries:
        if top.key in ("focus_tree", "shared_focus") or isinstance(top.value, list):
            if top.key in ("focus", "shared_focus") and isinstance(top.value, list):
                focus_nodes.append(top)
            elif top.key == "focus_tree" and isinstance(top.value, list):
                for c in top.value:
                    if c.key in ("focus", "shared_focus") and isinstance(c.value, list):
                        focus_nodes.append(c)
    if extra_shared:
        focus_nodes.extend(extra_shared)

    by_id: dict[str, list[Entry]] = {}
    dupes = set()
    for f in focus_nodes:
        fid = scalar(f.value, "id")
        if fid:
            if fid in by_id:
                dupes.add(fid)
            by_id[fid] = f.value
    if dupes:
        failures.append(f"{rel} {label}: duplicate focus ids: {sorted(dupes)}")

    # Prereq existence & cycle check
    edges: dict[str, set[str]] = defaultdict(set)
    for fid, body in by_id.items():
        for c in body:
            if c.key == "prerequisite" and isinstance(c.value, list):
                for req in c.value:
                    if req.key == "focus":
                        target = bare(req.value)
                        edges[fid].add(target)
                        if target not in by_id:
                            failures.append(f"{rel} {label}: focus '{fid}' references missing prerequisite '{target}'")
    color: dict[str, int] = {}

    def dfs(node: str):
        color[node] = 1
        for nxt in edges.get(node, ()):
            if nxt not in by_id:
                continue
            if color.get(nxt) == 1:
                failures.append(f"{rel} {label}: prerequisite cycle involving '{node}' -> '{nxt}'")
            elif color.get(nxt, 0) == 0:
                dfs(nxt)
        color[node] = 2

    for fid in by_id:
        if color.get(fid, 0) == 0:
            dfs(fid)

    # Coordinate collision check
    pos_map = resolve_focus_positions(focus_nodes, offset_x=0)
    by_coord: dict[tuple[int, int], list[str]] = defaultdict(list)
    for fid, pos in pos_map.items():
        by_coord[pos].append(fid)
    for pos, fids in by_coord.items():
        if len(fids) > 1:
            # For IND merged trees ignore vanilla internal overlap outside BSM prefix
            if any(x.startswith("IND_cw_") for x in fids) or not label.startswith("IND_"):
                failures.append(f"{rel} {label}: focus coordinate collision at {pos}: {fids}")


def check() -> tuple[list[str], list[str]]:
    failures: list[str] = []
    reports: list[str] = []

    valid_tech_cats = collect_global_tech_categories()
    valid_ideas = collect_defined_ideas()
    valid_ops = collect_defined_opinion_modifiers()
    valid_chars = collect_defined_characters()
    valid_events = collect_defined_events()
    all_locs, _ = collect_all_japanese_locs()

    def require(cond: bool, msg: str):
        if not cond:
            failures.append(msg)

    # Check global duplicate keys in japanese localisation involving any new files
    new_loc_files = {MOD / "localisation/japanese" / spec["loc"] for spec in NATION_SPECS.values()}
    new_keys_seen: set[str] = set()

    for tag, spec in NATION_SPECS.items():
        loc_path = MOD / "localisation/japanese" / spec["loc"]
        require(loc_path.is_file(), f"missing loc file: {loc_path.relative_to(ROOT)}")
        if loc_path.is_file():
            raw = loc_path.read_bytes()
            require(raw.startswith(b"\xef\xbb\xbf") and not raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"),
                    f"{tag}: {spec['loc']} must start with single UTF-8 BOM")
            lines = raw.decode("utf-8-sig", errors="replace").splitlines()
            require(bool(lines) and lines[0].strip() == "l_japanese:", f"{tag}: {spec['loc']} missing l_japanese header")
            file_keys: set[str] = set()
            for lineno, line in enumerate(lines[1:], 2):
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                m = LOC_KEY.match(line)
                if not m:
                    failures.append(f"{spec['loc']}:{lineno}: invalid loc syntax: {line}")
                    continue
                k, ver, val = m.group(1), m.group(2), m.group(3)
                if ver != "0":
                    failures.append(f"{spec['loc']}:{lineno}: expected :0 version on key {k}")
                if k in file_keys:
                    failures.append(f"{spec['loc']}:{lineno}: duplicate key inside file: {k}")
                file_keys.add(k)
                new_keys_seen.add(k)
                # Check variable format constraints from AGENTS.md
                for bad in ("|a0+", "|R0", "|+0", "|+=%"):
                    if bad in val:
                        failures.append(f"{spec['loc']}:{lineno}: forbidden var format {bad} in {k}")
                # Verify no duplicate across other yml files
                other_files = [p for p in all_locs.get(k, []) if p != loc_path]
                if other_files:
                    rels = [str(p.relative_to(MOD)) for p in other_files]
                    failures.append(f"{spec['loc']}: key '{k}' duplicates existing key in {rels}")

        # Parse & validate nation scripts
        parsed_files: dict[Path, list[Entry]] = {}
        char_files = spec["chars"] if isinstance(spec["chars"], list) else [spec["chars"]]
        focus_files = spec["focus"] if isinstance(spec["focus"], list) else [spec["focus"]]
        paths_to_check = [
            MOD / "history/countries" / spec["history"],
            *[MOD / "common/characters" / cf for cf in char_files],
            *[MOD / "common/national_focus" / ff for ff in focus_files],
            MOD / "events" / spec["events"],
            MOD / "common/ideas" / spec["ideas"],
            MOD / "common/opinion_modifiers" / spec["op"],
        ]
        if "dec_cat" in spec:
            paths_to_check.append(MOD / "common/decisions/categories" / spec["dec_cat"])
        if "dec" in spec:
            paths_to_check.append(MOD / "common/decisions" / spec["dec"])
        if "ai" in spec:
            paths_to_check.append(MOD / "common/ai_strategy" / spec["ai"])

        for fp in paths_to_check:
            require(fp.is_file(), f"{tag}: missing file {fp.relative_to(ROOT)}")
            if fp.is_file():
                try:
                    entries = parse(fp.read_text(encoding="utf-8-sig"))
                    parsed_files[fp] = entries
                    check_script_safety(
                        fp, entries, valid_tech_cats, valid_ideas, valid_ops, valid_chars, valid_events, failures,
                        new_focus_prefix=spec["prefix"],
                    )
                except ValueError as exc:
                    failures.append(f"{fp.relative_to(ROOT)}: parse error: {exc}")

        # Check recruit_character in history file matches defined characters
        hist_fp = MOD / "history/countries" / spec["history"]
        if hist_fp in parsed_files:
            recruited = [bare(e.value) for e in parsed_files[hist_fp] if e.key == "recruit_character"]
            for rc in recruited:
                require(rc in valid_chars, f"{tag}: history recruits unknown character '{rc}'")

        # Count focuses & verify localisation of every new focus / idea / decision / op
        prefix = spec["prefix"]
        new_focus_ids: list[str] = []
        all_focus_ids: list[str] = []
        for ff in focus_files:
            fp = MOD / "common/national_focus" / ff
            if fp in parsed_files:
                check_focus_graph(fp, parsed_files[fp], failures, label=tag)
                for e in walk(parsed_files[fp]):
                    if e.key in ("focus", "shared_focus") and isinstance(e.value, list):
                        fid = scalar(e.value, "id")
                        if fid:
                            all_focus_ids.append(fid)
                            if fid.startswith(prefix):
                                new_focus_ids.append(fid)

        require(len(new_focus_ids) >= spec["min_new_focus"],
                f"{tag}: expected >= {spec['min_new_focus']} '{prefix}*' focuses, found {len(new_focus_ids)}")
        if "preserve_prefix" in spec:
            ppref, pcnt = spec["preserve_prefix"]
            preserved = [fid for fid in all_focus_ids if fid.startswith(ppref)]
            require(len(preserved) >= pcnt, f"{tag}: preserved focuses '{ppref}*' dropped to {len(preserved)} < {pcnt}")
        if "min_total_focus" in spec:
            require(len(all_focus_ids) >= spec["min_total_focus"],
                    f"{tag}: expected >= {spec['min_total_focus']} total focuses, found {len(all_focus_ids)}")

        for fid in new_focus_ids:
            require(fid in all_locs, f"{tag}: missing loc for focus '{fid}'")
            require(f"{fid}_desc" in all_locs, f"{tag}: missing loc for focus '{fid}_desc'")

        # Check Events
        ev_fp = MOD / "events" / spec["events"]
        ev_defs: dict[str, list[Entry]] = {}
        if ev_fp in parsed_files:
            ns = scalar(parsed_files[ev_fp], "add_namespace")
            require(ns == spec["ns"], f"{tag}: expected namespace '{spec['ns']}', got '{ns}'")
            for e in parsed_files[ev_fp]:
                if e.key in ("country_event", "news_event") and isinstance(e.value, list):
                    eid = scalar(e.value, "id")
                    if eid:
                        require(eid not in ev_defs, f"{tag}: duplicate event id '{eid}'")
                        ev_defs[eid] = e.value
                        t = scalar(e.value, "title")
                        d = scalar(e.value, "desc")
                        opts = values(e.value, "option")
                        require(bool(t) and t in all_locs, f"{tag}: event '{eid}' missing localized title '{t}'")
                        require(bool(d) and d in all_locs, f"{tag}: event '{eid}' missing localized desc '{d}'")
                        require(bool(opts), f"{tag}: event '{eid}' has no option")
                        for opt in opts:
                            oname = scalar(opt, "name") if isinstance(opt, list) else None
                            require(bool(oname) and oname in all_locs, f"{tag}: event '{eid}' missing option loc '{oname}'")

        # Verify event reachability within nation scripts + existing scenarios
        called_ids: set[str] = set()
        for fp, entries in parsed_files.items():
            for e in walk(entries):
                if e.key in ("country_event", "news_event") and isinstance(e.value, list):
                    cid = scalar(e.value, "id")
                    if cid:
                        called_ids.add(cid)
        for eid in ev_defs:
            body = ev_defs[eid]
            is_mtth = any(c.key == "mean_time_to_happen" for c in body)
            if not is_mtth:
                require(eid in called_ids, f"{tag}: event '{eid}' is not triggered by any focus/decision/event in its set")

        # Check ideas, opinion modifiers, decisions, new characters loc
        idea_fp = MOD / "common/ideas" / spec["ideas"]
        idea_cnt = 0
        if idea_fp in parsed_files:
            for e in walk(parsed_files[idea_fp]):
                if e.key == "country" and isinstance(e.value, list):
                    for id_node in e.value:
                        idea_cnt += 1
                        require(id_node.key in all_locs, f"{tag}: missing loc for idea '{id_node.key}'")

        op_fp = MOD / "common/opinion_modifiers" / spec["op"]
        if op_fp in parsed_files:
            for e in walk(parsed_files[op_fp]):
                if e.key == "opinion_modifiers" and isinstance(e.value, list):
                    for op_node in e.value:
                        require(op_node.key in all_locs, f"{tag}: missing loc for opinion modifier '{op_node.key}'")

        dec_cat_cnt = 0
        if "dec_cat" in spec:
            dc_fp = MOD / "common/decisions/categories" / spec["dec_cat"]
            if dc_fp in parsed_files:
                for dc_node in parsed_files[dc_fp]:
                    dec_cat_cnt += 1
                    require(dc_node.key in all_locs, f"{tag}: missing loc for decision category '{dc_node.key}'")
                    require(f"{dc_node.key}_desc" in all_locs, f"{tag}: missing loc for '{dc_node.key}_desc'")
        if "dec" in spec:
            d_fp = MOD / "common/decisions" / spec["dec"]
            if d_fp in parsed_files:
                for dc_node in parsed_files[d_fp]:
                    if isinstance(dc_node.value, list):
                        for dec_node in dc_node.value:
                            require(dec_node.key in all_locs, f"{tag}: missing loc for decision '{dec_node.key}'")

        reports.append(f"{tag}: {len(new_focus_ids)} CW focuses, {len(ev_defs)} events, {idea_cnt} ideas checked OK")

    # Special IND check: validate merged IND_bsm_shared across active DLC modes
    # TfV or GoE (offset -20 via india.txt), and !TfV & !GoE fallback (offset -50 via india_bsm_commonwealth.txt)
    ind_shared_fp = MOD / "common/national_focus/IND_bsm_shared.txt"
    ind_tfv_fp = MOD / "common/national_focus/india.txt"
    ind_goe_fp = MOD / "common/national_focus/india_goe.txt"
    ind_base_fp = MOD / "common/national_focus/india_bsm_commonwealth.txt"
    uk_dead_fp = MOD / "common/national_focus/uk.txt"
    require("focus_tree =" not in ind_goe_fp.read_text(encoding="utf-8-sig"),
            "india_goe.txt should stay disabled (no focus_tree =)")
    require("focus_tree =" not in uk_dead_fp.read_text(encoding="utf-8-sig"),
            "uk.txt should stay disabled (no focus_tree =)")
    require('NOT = {\n\t\t\t\thas_dlc = "Graveyard of Empires"' not in ind_tfv_fp.read_text(encoding="utf-8-sig"),
            "india.txt must not exclude Graveyard of Empires")
    if ind_shared_fp.is_file() and ind_tfv_fp.is_file() and ind_base_fp.is_file():
        shared_entries = [e for e in parse(ind_shared_fp.read_text(encoding="utf-8-sig")) if e.key == "shared_focus"]
        tfv_raw = ind_tfv_fp.read_text(encoding="utf-8-sig")
        base_raw = ind_base_fp.read_text(encoding="utf-8-sig")
        for sroot in ("IND_cw_bsm_root", "IND_cw_five_year_industrial_grid", "IND_cw_manekshaw_army_reform"):
            require(f"shared_focus = {sroot}" in tfv_raw, f"india.txt missing shared_focus = {sroot}")
            require(f"shared_focus = {sroot}" in base_raw, f"india_bsm_commonwealth.txt missing shared_focus = {sroot}")
        base_pos = resolve_focus_positions(shared_entries, offset_x=0)
        for tree_label, tree_fp, shift in (
            ("india_tfv", ind_tfv_fp, -20),
            ("india_bsm_commonwealth", ind_base_fp, -50),
        ):
            t_entries = parse(tree_fp.read_text(encoding="utf-8-sig"))
            t_nodes = [e for e in walk(t_entries) if e.key == "focus" and isinstance(e.value, list)]
            t_pos = resolve_focus_positions(t_nodes, offset_x=0)
            t_coord_set = set(t_pos.values())
            for fid, (fx, fy) in base_pos.items():
                sx = fx + shift
                if (sx, fy) in t_coord_set:
                    failures.append(f"IND merged collision with {tree_label} at ({sx}, {fy}) for '{fid}'")
        reports.append("IND merged 3-root DLC tree overlap check (india / india_bsm_commonwealth) and dead focus stubs passed")

    # Cross-nation sanity: new loc key count
    reports.append(f"Total 12-nation verified Japanese loc keys: {len(new_keys_seen)} across {len(new_loc_files)} files")

    # Regression check for bsm_ind_decisions.txt (must never have UTF-8 BOM!)
    bsm_ind_dec = MOD / "common/decisions/bsm_ind_decisions.txt"
    require(bsm_ind_dec.is_file() and not bsm_ind_dec.read_bytes().startswith(b"\xef\xbb\xbf"),
            "common/decisions/bsm_ind_decisions.txt missing or has UTF-8 BOM")

    verify_three_pillar_nf_layout(failures, reports)
    verify_continuous_focus_overlaps(failures, reports)
    verify_nf_icons_and_gfx(failures, reports)
    verify_commonwealth_ai(failures, reports)
    return failures, reports


def verify_continuous_focus_overlaps(failures: list[str], reports: list[str]):
    """Ensure continuous_focus_position has 0 pixel overlap across all 14 CW focus trees.

    Overlap box: [cfp_x-80..cfp_x+420] x [cfp_y-80..cfp_y+380], where focus px=x*96, py=y*130.
    """
    def require(cond: bool, msg: str):
        if not cond:
            failures.append(msg)

    standalone_trees = [
        ("GBR", "britain.txt"),
        ("LON", "london.txt"),
        ("CAN", "canada.txt"),
        ("ZAF", "south_africa.txt"),
        ("AST", "AST_second_emu_war.txt"),
        ("HRH", "HRH_First.txt"),
        ("ERO", "eromanga.txt"),
        ("MDV", "maldives.txt"),
        ("JEY", "jersey.txt"),
        ("GGY", "guernsey.txt"),
        ("GIB", "gibraltar.txt"),
        ("IRE", "ireland.txt"),
        ("POS", "POS.txt"),
    ]

    def check_tree(tag: str, fn: str, tree_entries: list[Entry], all_nodes: list[Entry],
                   pos_map: dict[str, tuple[int, int]], require_explicit_cfp: bool):
        cfp_list = [c.value for c in tree_entries if c.key == "continuous_focus_position" and isinstance(c.value, list)]
        if require_explicit_cfp:
            require(bool(cfp_list), f"{tag} ({fn}): missing explicit continuous_focus_position")
        if cfp_list:
            cfp_x = int(float(scalar(cfp_list[0], "x", "50")))
            cfp_y = int(float(scalar(cfp_list[0], "y", "1000")))
        else:
            cfp_x, cfp_y = 50, 1000
        x_min, x_max = cfp_x - 80, cfp_x + 420
        y_min, y_max = cfp_y - 80, cfp_y + 380
        for fid, (fx, fy) in pos_map.items():
            px, py = fx * 96, fy * 130
            if x_min <= px <= x_max and y_min <= py <= y_max:
                failures.append(
                    f"{tag} ({fn}): focus '{fid}' at ({fx},{fy}) -> px=({px},{py}) overlaps "
                    f"continuous_focus_position ({cfp_x},{cfp_y}) box [{x_min}..{x_max}]x[{y_min}..{y_max}]"
                )

    checked = 0
    for tag, fn in standalone_trees:
        fp = MOD / "common/national_focus" / fn
        if not fp.is_file():
            continue
        entries = parse(fp.read_text(encoding="utf-8-sig"))
        trees = [e.value for e in entries if e.key == "focus_tree" and isinstance(e.value, list)]
        require(len(trees) == 1, f"{tag} ({fn}): expected 1 focus_tree, found {len(trees)}")
        if trees:
            nodes = [e for e in walk(trees[0]) if e.key in ("focus", "shared_focus") and isinstance(e.value, list)]
            pos_map = resolve_focus_positions(nodes, offset_x=0)
            check_tree(tag, fn, trees[0], nodes, pos_map, require_explicit_cfp=True)
            checked += 1

    # IND mounts IND_bsm_shared.txt in india.txt (offset -20) and india_bsm_commonwealth.txt (offset -50)
    ind_shared_fp = MOD / "common/national_focus/IND_bsm_shared.txt"
    if ind_shared_fp.is_file():
        shared_entries = [
            e for e in parse(ind_shared_fp.read_text(encoding="utf-8-sig"))
            if e.key == "shared_focus" and isinstance(e.value, list)
        ]
        shared_pos = resolve_focus_positions(shared_entries, offset_x=0)
        for tag, fn, shift, req_cfp in (
            ("IND_tfv", "india.txt", -20, False),
            ("IND_base", "india_bsm_commonwealth.txt", -50, True),
        ):
            fp = MOD / "common/national_focus" / fn
            if not fp.is_file():
                continue
            entries = parse(fp.read_text(encoding="utf-8-sig"))
            trees = [e.value for e in entries if e.key == "focus_tree" and isinstance(e.value, list)]
            require(len(trees) == 1, f"{tag} ({fn}): expected 1 focus_tree, found {len(trees)}")
            if trees:
                nodes = [e for e in walk(trees[0]) if e.key == "focus" and isinstance(e.value, list)]
                pos_map = resolve_focus_positions(nodes, offset_x=0)
                for fid, (fx, fy) in shared_pos.items():
                    pos_map[fid] = (fx + shift, fy)
                check_tree(tag, fn, trees[0], nodes, pos_map, require_explicit_cfp=req_cfp)
                checked += 1

    reports.append(f"Continuous Focus Position overlap check passed across {checked} tree configurations (14 CW nations, 0 overlaps)")


def verify_three_pillar_nf_layout(failures: list[str], reports: list[str]):
    """Enforce Left (Pol-Diplo) < Center (Industry) < Right (Military) separation on all 14 CW focus trees."""
    def require(cond: bool, msg: str):
        if not cond:
            failures.append(msg)

    pillar_specs = {
        "GBR": ("britain.txt", None, ["GBR_address_book"], ["GBR_city_treasury_compact"], ["GBR_admiralty_review", "GBR_home_air_defence"]),
        "LON": ("london.txt", None, ["LON_fundamentals"], ["LON_financial_hub"], ["LON_ts_thames_defence_command"]),
        "CAN": ("canada.txt", None, ["CAN_cw_westminster_statute"], ["CAN_cw_crown_corporations"], ["CAN_cw_army_reorganization", "CAN_cw_royal_canadian_navy", "CAN_cw_air_training_plan"]),
        "ZAF": ("south_africa.txt", None, ["ZAF_cw_cape_parliament_crisis"], ["ZAF_cw_witwatersrand_mines"], ["ZAF_cw_union_defence_force", "ZAF_cw_simons_town_dockyard", "ZAF_cw_saaf_long_range_wings"]),
        "AST": ("AST_second_emu_war.txt", None, ["AST_sew_respond_to_hrh", "AST_cw_hobart_federal_senate"], ["AST_cw_tasmania_hydro_grid"], ["AST_cw_island_amphibious_corps", "AST_cw_royal_australian_fleet"]),
        "HRH": ("HRH_First.txt", None, ["HRH_focus_1", "HRH_cw_principality_constitution"], ["HRH_cw_wheat_quota_rebellion"], ["HRH_cw_outback_armored_cars", "HRH_cw_royal_hutt_air_wing"]),
        "IND": ("IND_bsm_shared.txt", None, ["IND_cw_bsm_root"], ["IND_cw_five_year_industrial_grid"], ["IND_cw_manekshaw_army_reform"]),
        "ERO": ("eromanga.txt", None, ["ERO_cw_islands_assembly"], ["ERO_cw_cook_strait_free_port"], ["ERO_cw_island_territorial_brigades", "ERO_cw_tasman_escort_squadron"]),
        "MDV": ("maldives.txt", None, ["MDV_cw_male_council"], ["MDV_cw_copra_tuna_guild"], ["MDV_cw_addu_gan_survey"]),
        "JEY": ("jersey.txt", None, ["JEY_cw_states_assembly"], ["JEY_cw_jersey_royal_cattle_exports"], ["JEY_cw_royal_jersey_militia"]),
        "GGY": ("guernsey.txt", None, ["GGY_cw_royal_court_deliberation"], ["GGY_cw_glasshouse_tomato_boom"], ["GGY_cw_castle_cornet_garrison"]),
        "GIB": ("gibraltar.txt", None, ["GIB_cw_rock_governors_council"], ["GIB_cw_dockyard_drydock_guild"], ["GIB_cw_great_siege_tunnel_expansion"]),
        "IRE": ("ireland.txt", None, ["IRE_cw_dail_eireann_assembly"], ["IRE_cw_shannon_hydro_electrification"], ["IRE_cw_irish_defence_forces_reform"]),
        "POS": ("POS.txt", None, ["POS_sealand_rising"], ["POS_industrial_foundation"], ["POS_coast_guard_est", "POS_channel_defense_focus"]),
    }

    for tag, (fn, _unused, pol_roots, ind_roots, mil_roots) in pillar_specs.items():
        fp = MOD / "common/national_focus" / fn
        entries = parse(fp.read_text(encoding="utf-8-sig"))
        nodes = [e for e in walk(entries) if e.key in ("focus", "shared_focus") and isinstance(e.value, list)]
        pos = resolve_focus_positions(nodes, offset_x=0)

        # Unique coordinate check
        seen_coords: dict[tuple[int, int], str] = {}
        prereqs: dict[str, list[str]] = {}
        children: dict[str, list[str]] = defaultdict(list)
        for n in nodes:
            fid = scalar(n.value, "id")
            if not fid:
                continue
            xy = pos[fid]
            if xy in seen_coords:
                failures.append(f"{tag}: duplicate focus coordinate {xy} for '{seen_coords[xy]}' and '{fid}'")
            else:
                seen_coords[xy] = fid
            reqs: list[str] = []
            for c in n.value:
                if c.key == "prerequisite" and isinstance(c.value, list):
                    for r in c.value:
                        if r.key == "focus":
                            p = bare(r.value)
                            reqs.append(p)
                            children[p].append(fid)
            prereqs[fid] = reqs

        # Verify Industry and Military roots are truly independent
        for r in ind_roots + mil_roots:
            require(r in pos, f"{tag}: missing pillar root '{r}'")
            if r in prereqs:
                require(len(prereqs[r]) == 0, f"{tag}: Industry/Military root '{r}' must have no prerequisite, has {prereqs[r]}")

        # Flood-fill pillar ownership from declared roots
        node_pillar: dict[str, str] = {}
        for pname, rlist in (("pol", pol_roots), ("ind", ind_roots), ("mil", mil_roots)):
            q = list(rlist)
            while q:
                cur = q.pop(0)
                if cur in node_pillar:
                    if node_pillar[cur] != pname:
                        failures.append(f"{tag}: focus '{cur}' reachable from multiple pillars ({node_pillar[cur]} & {pname})")
                    continue
                node_pillar[cur] = pname
                for ch in children.get(cur, []):
                    q.append(ch)

        for fid in pos:
            require(fid in node_pillar, f"{tag}: focus '{fid}' is unreachable from Left/Center/Right roots")
            p = node_pillar.get(fid)
            for req in prereqs.get(fid, []):
                if req in node_pillar:
                    require(node_pillar[req] == p, f"{tag}: cross-pillar prerequisite {req} ({node_pillar[req]}) -> {fid} ({p})")

        xs_pol = [pos[fid][0] for fid, p in node_pillar.items() if p == "pol"]
        xs_ind = [pos[fid][0] for fid, p in node_pillar.items() if p == "ind"]
        xs_mil = [pos[fid][0] for fid, p in node_pillar.items() if p == "mil"]
        require(bool(xs_pol) and bool(xs_ind) and bool(xs_mil), f"{tag}: missing focuses in one of 3 pillars")
        if xs_pol and xs_ind and xs_mil:
            gap_ind = min(xs_ind) - max(xs_pol)
            gap_mil = min(xs_mil) - max(xs_ind)
            require(3 <= gap_ind <= 5, f"{tag}: Politics->Industry gap={gap_ind} outside [3..5] (pol_max={max(xs_pol)}, ind_min={min(xs_ind)})")
            require(3 <= gap_mil <= 5, f"{tag}: Industry->Military gap={gap_mil} outside [3..5] (ind_max={max(xs_ind)}, mil_min={min(xs_mil)})")

        # Vanilla spacing checks: same-row dx >= 2 and parent->child 1 <= dy <= 2
        row_xs: dict[int, list[tuple[int, str]]] = defaultdict(list)
        for fid, (fx, fy) in pos.items():
            row_xs[fy].append((fx, fid))
            for req in prereqs.get(fid, []):
                if req in pos:
                    dy = fy - pos[req][1]
                    require(1 <= dy <= 2, f"{tag}: non-vanilla dy={dy} for {req} -> {fid} (expected 1..2)")
        for fy, arr in row_xs.items():
            arr.sort()
            for (x1, f1), (x2, f2) in zip(arr, arr[1:]):
                require(x2 - x1 >= 2, f"{tag}: same-row overlap risk at y={fy}: {f1}({x1}) & {f2}({x2}), dx={x2 - x1} < 2")

    reports.append("All 14 CW focus trees verified 3-pillar layout & vanilla spacing: dx>=2, 1<=dy<=2, gaps 3..5, 0 cross-pillar edges")


def verify_nf_icons_and_gfx(failures: list[str], reports: list[str]):
    def require(cond: bool, msg: str):
        if not cond:
            failures.append(msg)

    gfx_main_fp = MOD / "interface/BSM_cw_goals.gfx"
    gfx_shine_fp = MOD / "interface/BSM_cw_goals_shine.gfx"
    require(gfx_main_fp.is_file(), "missing interface/BSM_cw_goals.gfx")
    require(gfx_shine_fp.is_file(), "missing interface/BSM_cw_goals_shine.gfx")
    if not gfx_main_fp.is_file() or not gfx_shine_fp.is_file():
        return

    def extract_gfx_sprites(entries: list[Entry]) -> dict[str, str]:
        out: dict[str, str] = {}
        for top in entries:
            if top.key.lower() == "spritetypes" and isinstance(top.value, list):
                for node in top.value:
                    if node.key.lower() == "spritetype" and isinstance(node.value, list):
                        nm = scalar(node.value, "name") or scalar(node.value, "Name")
                        tx = scalar(node.value, "texturefile") or scalar(node.value, "TextureFile")
                        if nm:
                            out[nm] = (tx or "").replace("\\", "/")
        return out

    main_entries = parse(gfx_main_fp.read_text(encoding="utf-8-sig"))
    shine_entries = parse(gfx_shine_fp.read_text(encoding="utf-8-sig"))
    main_cw = extract_gfx_sprites(main_entries)
    shine_cw = extract_gfx_sprites(shine_entries)

    require(len(main_cw) == 67, f"expected 67 sprites in BSM_cw_goals.gfx, found {len(main_cw)}")
    require({f"{k}_shine" for k in main_cw} == set(shine_cw),
            "BSM_cw_goals.gfx and BSM_cw_goals_shine.gfx mismatch in sprite names")

    for nm, rel_tex in main_cw.items():
        sh_tex = shine_cw.get(f"{nm}_shine", "")
        require(sh_tex == rel_tex, f"{nm}_shine texturefile '{sh_tex}' != '{rel_tex}'")
        tex_fp = MOD / rel_tex
        require(tex_fp.is_file(), f"missing generated icon texture: {rel_tex}")
        if tex_fp.is_file():
            raw = tex_fp.read_bytes()
            require(len(raw) == 18 + 96 * 88 * 4, f"{rel_tex}: unexpected TGA byte length {len(raw)}")
            if len(raw) >= 18 + 96 * 88 * 4:
                imgtype = raw[2]
                tw, th, bpp, desc = struct.unpack("<HHBB", raw[12:18])
                require((imgtype, tw, th, bpp, desc) == (2, 96, 88, 32, 0x08),
                        f"{rel_tex}: invalid TGA header type={imgtype} {tw}x{th} {bpp}bpp desc=0x{desc:02x}")
                alphas = raw[18 + 3::4]
                opaque_cnt = sum(1 for a in alphas if a > 128)
                require(opaque_cnt > 500, f"{rel_tex}: nearly empty alpha ({opaque_cnt} opaque px)")

    # Build global mod sprite index
    sprites: dict[str, str] = {}
    shines: set[str] = set()
    bsm_goals: set[str] = set()
    for p in sorted((MOD / "interface").rglob("*.gfx")):
        txt = p.read_text(encoding="utf-8-sig", errors="ignore")
        is_bsm = (p.name == "BSM_goals.gfx")
        for block in re.finditer(r"spriteType\s*=\s*\{([^}]*)\}", txt, re.I | re.S):
            body = block.group(1)
            nm = re.search(r'name\s*=\s*"([^"]+)"', body, re.I)
            tx = re.search(r'texturefile\s*=\s*"([^"]+)"', body, re.I)
            if nm:
                name = nm.group(1)
                tex = tx.group(1).replace("\\", "/") if tx else ""
                if name.endswith("_shine"):
                    shines.add(name[:-6])
                elif tex:
                    sprites[name] = tex
                    if is_bsm:
                        bsm_goals.add(name)

    icon_targets = [
        ("GBR", "britain.txt", None),
        ("LON", "london.txt", None),
        ("CAN", "canada.txt", None),
        ("ZAF", "south_africa.txt", None),
        ("AST", "AST_second_emu_war.txt", "AST_cw_"),
        ("HRH", "HRH_First.txt", "HRH_cw_"),
        ("IND", "IND_bsm_shared.txt", "IND_cw_"),
        ("IND", "india_bsm_commonwealth.txt", "IND_cw_"),
        ("ERO", "eromanga.txt", None),
        ("MDV", "maldives.txt", None),
        ("JEY", "jersey.txt", None),
        ("GGY", "guernsey.txt", None),
        ("GIB", "gibraltar.txt", None),
        ("IRE", "ireland.txt", None),
        ("POS", "POS.txt", "POS_cw_"),
    ]

    nation_focus_data: dict[str, dict[str, tuple[str, int, int, list[str]]]] = defaultdict(dict)
    consumed_custom: set[str] = set()

    for tag, fn, pref in icon_targets:
        fp = MOD / "common/national_focus" / fn
        entries = parse(fp.read_text(encoding="utf-8-sig"))
        nodes = [e for e in walk(entries) if e.key in ("focus", "shared_focus") and isinstance(e.value, list)]
        pos_map = resolve_focus_positions(nodes, offset_x=0)
        for n in nodes:
            fid = scalar(n.value, "id")
            if not fid or (pref and not fid.startswith(pref)):
                continue
            ic = scalar(n.value, "icon", "")
            reqs = []
            for c in n.value:
                if c.key == "prerequisite" and isinstance(c.value, list):
                    for r in c.value:
                        if r.key == "focus":
                            reqs.append(bare(r.value))
            fx, fy = pos_map.get(fid, (0, 0))
            nation_focus_data[tag][fid] = (ic, fx, fy, reqs)

    for tag, fdict in nation_focus_data.items():
        allowed_dirs = {"bsm_cw", "generic", "<root>"}
        if tag in ("GBR", "LON"):
            allowed_dirs.add("eng")
        elif tag == "CAN":
            allowed_dirs.add("can")
        elif tag == "ZAF":
            allowed_dirs.add("saf")
        elif tag == "AST":
            allowed_dirs.add("ast")
        elif tag == "IND":
            allowed_dirs.add("raj")
        elif tag == "IRE":
            allowed_dirs.add("ire")

        icons_list = []
        row_icons: dict[int, list[tuple[str, str]]] = defaultdict(list)

        for fid, (ic, _fx, fy, reqs) in fdict.items():
            icons_list.append(ic)
            if ic.startswith("GFX_BSM_cw_"):
                consumed_custom.add(ic)
            tex = sprites.get(ic, "")
            require(bool(tex) and (MOD / tex).is_file(),
                    f"{tag}/{fid}: icon '{ic}' missing sprite or texture on disk ({tex})")
            require(ic in shines or ic in bsm_goals,
                    f"{tag}/{fid}: icon '{ic}' has no _shine sprite definition")
            if tex:
                parts = Path(tex).parts
                sub = parts[3] if len(parts) > 4 else "<root>"
                require(sub in allowed_dirs, f"{tag}/{fid}: forbidden foreign texture dir '{sub}' in '{tex}'")
                if sub == "<root>":
                    fname = Path(tex).name
                    require(
                        fname.startswith((
                            "goal_generic", "focus_generic", "focus_research", "focus_secret",
                            "goal_tfv", "goal_support", "focus_eng", "focus_RAJ", "focus_AST",
                            "focus_SAF", "focus_ENG",
                        )),
                        f"{tag}/{fid}: non-allowed root texture '{fname}'",
                    )

            for req_id in reqs:
                if req_id in fdict and fdict[req_id][0] == ic:
                    failures.append(f"{tag}: parent-child focus '{req_id}' -> '{fid}' share identical icon '{ic}'")
            row_icons[fy].append((fid, ic))

        for fy, pairs in row_icons.items():
            cnt = Counter(ic for _, ic in pairs)
            dupes = [ic for ic, c in cnt.items() if c > 1]
            if dupes:
                failures.append(f"{tag}: same-row y={fy} duplicate icon(s): {dupes}")

        uniq_ratio = len(set(icons_list)) / max(1, len(icons_list))
        require(uniq_ratio >= 0.90, f"{tag}: icon uniqueness ratio {uniq_ratio:.2%} < 90%")

    unconsumed = sorted(set(main_cw) - consumed_custom)
    require(not unconsumed, f"Unused custom GFX_BSM_cw_* icons: {unconsumed}")
    reports.append(
        f"Custom GFX & 14-nation NF icons verified: {len(main_cw)} custom TGA+shine icons, "
        f"{sum(len(v) for v in nation_focus_data.values())} target focuses >=90% unique, 0 foreign leaks"
    )


def verify_commonwealth_ai(failures: list[str], reports: list[str]):
    def require(cond: bool, msg: str):
        if not cond:
            failures.append(msg)

    cw_tags = ["GBR", "LON", "CAN", "ZAF", "AST", "HRH", "IND", "ERO", "MDV", "JEY", "GGY", "GIB", "IRE", "POS"]

    # Build sets of valid focus IDs, prerequisite groups, research categories, ai_areas, and units
    valid_focus_ids: set[str] = set()
    focus_prereq_groups: dict[str, list[list[str]]] = {}
    for fp in (MOD / "common/national_focus").glob("*.txt"):
        txt = fp.read_text(encoding="utf-8-sig", errors="ignore")
        for m in re.finditer(r"^\s*id\s*=\s*([A-Za-z0-9_]+)", txt, re.M):
            valid_focus_ids.add(m.group(1))
        f_entries = parse(txt)
        for fn_node in walk(f_entries):
            if fn_node.key in ("focus", "shared_focus") and isinstance(fn_node.value, list):
                fid = scalar(fn_node.value, "id")
                if not fid:
                    continue
                groups = []
                for c in fn_node.value:
                    if c.key == "prerequisite" and isinstance(c.value, list):
                        g = [bare(r.value) for r in c.value if r.key == "focus"]
                        if g:
                            groups.append(g)
                focus_prereq_groups[fid] = groups

    tech_cat_fp = MOD / "common/technology_tags/00_technology.txt"
    valid_tech_cats: set[str] = set()
    if tech_cat_fp.is_file():
        tc_entries = parse(tech_cat_fp.read_text(encoding="utf-8-sig"))
        for e in tc_entries:
            if e.key == "technology_categories" and isinstance(e.value, list):
                for item in e.value:
                    valid_tech_cats.add(item.key if not isinstance(item.value, str) else item.key)
                    if item.key == "_":
                        valid_tech_cats.add(bare(item.value))

    areas_fp = MOD / "common/ai_areas/default.txt"
    valid_areas: set[str] = set()
    if areas_fp.is_file():
        ar_entries = parse(areas_fp.read_text(encoding="utf-8-sig"))
        for e in ar_entries:
            if e.key == "areas" and isinstance(e.value, list):
                for item in e.value:
                    valid_areas.add(item.key)

    valid_units: set[str] = set()
    for fp in (MOD / "common/units").glob("*.txt"):
        txt = fp.read_text(encoding="utf-8-sig", errors="ignore")
        for m in re.finditer(r"^\t([a-z0-9_]+)\s*=\s*\{", txt, re.M):
            valid_units.add(m.group(1))
    generic_tmpl_fp = MOD / "common/ai_templates/generic.txt"
    if generic_tmpl_fp.is_file():
        g_entries = parse(generic_tmpl_fp.read_text(encoding="utf-8-sig"))
        for node in walk(g_entries):
            if node.key in ("support", "regiments") and isinstance(node.value, list):
                for u in node.value:
                    valid_units.add(u.key)

    # 1. Verify AI strategy plans for all 14 CW tags
    plan_files = [
        MOD / "common/ai_strategy_plans/GBR.txt",
        MOD / "common/ai_strategy_plans/LON.txt",
        MOD / "common/ai_strategy_plans/CW_dominions.txt",
        MOD / "common/ai_strategy_plans/CW_waystations_microstates.txt",
    ]
    covered_plan_tags: set[str] = set()
    plan_count = 0
    for p in plan_files:
        require(p.is_file() and not p.read_bytes().startswith(b"\xef\xbb\xbf"), f"Missing or BOM in AI plan: {p.name}")
        if not p.is_file():
            continue
        entries = parse(p.read_text(encoding="utf-8-sig"))
        for plan_node in entries:
            if not isinstance(plan_node.value, list):
                continue
            plan_count += 1
            for node in walk(plan_node.value):
                if node.key in ("original_tag", "tag") and isinstance(node.value, str):
                    t = bare(node.value)
                    if t in cw_tags:
                        covered_plan_tags.add(t)
            for child in plan_node.value:
                if child.key == "ai_national_focuses" and isinstance(child.value, list):
                    plan_focuses = [
                        bare(item.value) if item.key == "_" and isinstance(item.value, str) else item.key
                        for item in child.value
                    ]
                    pos_in_plan = {f: idx for idx, f in enumerate(plan_focuses)}
                    for idx, fid in enumerate(plan_focuses):
                        require(fid in valid_focus_ids, f"{p.name}/{plan_node.key}: unknown focus '{fid}' in ai_national_focuses")
                        for grp in focus_prereq_groups.get(fid, []):
                            present = [req for req in grp if req in pos_in_plan]
                            if present and all(pos_in_plan[req] > idx for req in present):
                                failures.append(
                                    f"{p.name}/{plan_node.key}: '{fid}' precedes prerequisite(s) {present} in ai_national_focuses"
                                )
                elif child.key == "focus_factors" and isinstance(child.value, list):
                    for item in child.value:
                        require(item.key in valid_focus_ids, f"{p.name}/{plan_node.key}: unknown focus '{item.key}' in focus_factors")
                elif child.key == "research" and isinstance(child.value, list):
                    for item in child.value:
                        require(item.key in valid_tech_cats, f"{p.name}/{plan_node.key}: unknown research category '{item.key}'")

    for t in cw_tags:
        require(t in covered_plan_tags, f"AI strategy plans missing tag coverage for '{t}'")

    # 2. Verify all 14 <TAG>_strategies.txt and area_priority tokens
    for t in cw_tags:
        sp = MOD / f"common/ai_strategy/{t}_strategies.txt"
        require(sp.is_file() and not sp.read_bytes().startswith(b"\xef\xbb\xbf"), f"Missing or BOM in {sp.name}")
        if sp.is_file():
            entries = parse(sp.read_text(encoding="utf-8-sig"))
            for node in walk(entries):
                if node.key == "ai_strategy" and isinstance(node.value, list):
                    st = scalar(node.value, "type")
                    sid = scalar(node.value, "id")
                    require(st != "armor", f"{sp.name}: invalid ai_strategy type 'armor' (use role_ratio)")
                    if st == "role_ratio" and sid:
                        require(sid != "mobile", f"{sp.name}: unsupported role_ratio id 'mobile' (no mobile template role exists)")
                    if st == "area_priority" and sid:
                        require(sid in valid_areas, f"{sp.name}: unknown area_priority id '{sid}'")

    # 3. Verify templates_commonwealth.txt units
    tmpl_fp = MOD / "common/ai_templates/templates_commonwealth.txt"
    require(tmpl_fp.is_file() and not tmpl_fp.read_bytes().startswith(b"\xef\xbb\xbf"), "Missing or BOM in templates_commonwealth.txt")
    if tmpl_fp.is_file():
        t_entries = parse(tmpl_fp.read_text(encoding="utf-8-sig"))
        for node in walk(t_entries):
            if node.key in ("support", "regiments") and isinstance(node.value, list):
                for u in node.value:
                    require(u.key in valid_units, f"templates_commonwealth.txt: unknown unit '{u.key}' in {node.key}")

    # 4. Verify game rules, effects, on_actions, FE crisis flag, and loc
    rules_fp = MOD / "common/game_rules/bsm_commonwealth_ai_rules.txt"
    eff_fp = MOD / "common/scripted_effects/bsm_commonwealth_ai_effects.txt"
    oa_fp = MOD / "common/on_actions/_bsm_commonwealth_ai_on_actions.txt"
    rules_loc_fp = MOD / "localisation/japanese/bsm_commonwealth_ai_rules_l_japanese.yml"
    fe_eff_fp = MOD / "common/scripted_effects/_bsm_fallen_empire_effects.txt"

    for fp in (rules_fp, eff_fp, oa_fp):
        require(fp.is_file() and not fp.read_bytes().startswith(b"\xef\xbb\xbf"), f"Missing or BOM in {fp.name}")
        if fp.is_file():
            parse(fp.read_text(encoding="utf-8-sig"))

    require(rules_loc_fp.is_file() and rules_loc_fp.read_bytes().startswith(b"\xef\xbb\xbf"),
            "bsm_commonwealth_ai_rules_l_japanese.yml missing or lacks UTF-8 BOM")
    if rules_fp.is_file() and rules_loc_fp.is_file():
        loc_txt = rules_loc_fp.read_text(encoding="utf-8-sig")
        loc_keys = {m.group(1) for m in (LOC_KEY.match(l) for l in loc_txt.splitlines()) if m}
        rules_txt = rules_fp.read_text(encoding="utf-8-sig")
        needed_keys = set(re.findall(r'"(RULE_BSM_[A-Z0-9_]+)"', rules_txt))
        for k in sorted(needed_keys):
            require(k in loc_keys, f"bsm_commonwealth_ai_rules_l_japanese.yml missing key '{k}'")

    if oa_fp.is_file():
        require("XXX = {" in oa_fp.read_text(encoding="utf-8-sig"),
                "_bsm_commonwealth_ai_on_actions.txt must call bsm_cw_assign_ai_plans inside country scope (XXX)")
    if fe_eff_fp.is_file():
        require("set_global_flag = bsm_fe_crisis_active" in fe_eff_fp.read_text(encoding="utf-8-sig"),
                "_bsm_fallen_empire_effects.txt must set bsm_fe_crisis_active")

    reports.append(
        f"Commonwealth AI verified: {plan_count} strategy plans across all 14 tags, 14 ai_strategy files, "
        f"templates_commonwealth.txt, game rules & loc OK"
    )


def main() -> int:
    failures, reports = check()
    for r in reports:
        print("CHECK" if failures else "PASS", r)
    for f in failures:
        print("FAIL", f)
    print("SKIP HOI4 runtime execution, GUI rendering, AI long-run & save compatibility")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
