#!/usr/bin/env python3
"""Static and effect-model contract checks for the GBR/LON/Commonwealth scenario.

Does not execute the HOI4 engine. Run from repo root or anywhere:
  python3 tools/verify_gbr_commonwealth_scenario.py
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "bakasekai"
TOKEN = re.compile(r'\s+|#[^\n]*|"(?:\\.|[^"\\])*"|[{}]|[<>=!]+|[^\s{}<>=!"#]+')
LOC = re.compile(r'^\s*([^\s:#]+):\d*\s+"', re.M)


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
            raise ValueError(f"unrecognized input at {cursor}")
        cursor = match.end()
        tok = match[0]
        if not tok.isspace() and not tok.startswith("#"):
            tokens.append(tok)
    if cursor != len(text):
        raise ValueError(f"unrecognized trailing input at {cursor}")
    idx = 0

    def block(nested=False):
        nonlocal idx
        res = []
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
                val = block(True)
            elif val in ("}", "=", "<", ">", "<=", ">=", "!="):
                raise ValueError(f"invalid value for {key}: {val}")
            res.append(Entry(key, op, val))
        if nested:
            raise ValueError("unclosed brace")
        return res

    return block()


def walk(entries):
    for e in entries:
        yield e
        if isinstance(e.value, list):
            yield from walk(e.value)


def values(entries, key):
    return [e.value for e in entries if e.key == key]


def scalar(entries, key, default=None):
    found = values(entries, key)
    return found[0] if found else default


def bare(val):
    return val.strip('"') if isinstance(val, str) else val


def resolve_focus_positions(focus_nodes: list[list[Entry]]) -> dict[str, tuple[int, int]]:
    by_id: dict[str, list[Entry]] = {}
    for body in focus_nodes:
        fid = scalar(body, "id")
        if fid:
            by_id[fid] = body
    memo: dict[str, tuple[int, int]] = {}
    visiting: set[str] = set()

    def get_pos(fid: str) -> tuple[int, int]:
        if fid in memo:
            return memo[fid]
        if fid in visiting:
            return (0, 0)
        visiting.add(fid)
        body = by_id[fid]
        rx = int(float(scalar(body, "x", "0")))
        ry = int(float(scalar(body, "y", "0")))
        rel = scalar(body, "relative_position_id")
        if rel and rel in by_id:
            px, py = get_pos(rel)
            pos = (px + rx, py + ry)
        else:
            pos = (rx, ry)
        visiting.remove(fid)
        memo[fid] = pos
        return pos

    for fid in by_id:
        get_pos(fid)
    return memo


class GbrModel:
    def __init__(self, effects, triggers):
        self.effects = effects
        self.triggers = triggers
        self.owner = {}
        self.controller = {}
        self.cores = defaultdict(set)
        self.flags = defaultdict(set)
        self.vars = defaultdict(lambda: defaultdict(int))
        self.capital = {"GBR": 126, "LON": 113}
        self.wars = set()
        self.ideas = defaultdict(list)
        for sid in (113, 119, 121, 126, 128, 130, 132, 134, 135, 835):
            paths = list((MOD / "history/states").glob(f"{sid}*.txt"))
            if not paths:
                raise ValueError(f"missing state file for {sid}")
            st = values(parse(paths[0].read_text(encoding="utf-8-sig")), "state")[0]
            hist = values(st, "history")[0]
            self.owner[sid] = scalar(hist, "owner")
            self.controller[sid] = self.owner[sid]
            self.cores[sid].update(values(hist, "add_core_of"))

    def test(self, entries, scope):
        def one(node):
            k, v = node.key, node.value
            if k in ("AND", "limit"):
                return self.test(v, scope)
            if k == "OR":
                return any(one(c) for c in v)
            if k == "NOT":
                return not self.test(v, scope)
            if k == "GBR_has_backup_capital_candidate":
                return any(self.owner.get(s) == scope and self.controller.get(s) == scope for s in (128, 130, 132, 121))
            if k in self.triggers and v == "yes":
                return self.test(self.triggers[k], scope)
            if re.fullmatch(r"[A-Z]{3}", k) and isinstance(v, list):
                return self.test(v, k)
            if k == "tag":
                return scope == v
            if k == "country_exists":
                return v in self.owner.values() or v in ("IRE", "LON", "GBR", "FRA", "CAN", "AST", "ZAF")
            if k in ("owns_state", "controls_state"):
                m = self.owner if k == "owns_state" else self.controller
                return m.get(int(v)) == scope
            if k == "has_country_flag":
                return v in self.flags[scope]
            if k == "has_idea":
                return v in self.ideas[scope]
            if k == "has_dlc":
                return True
            if k == "has_variable":
                return v == "global.bsm_ea_token_commonwealth" or v in self.vars[scope]
            if k == "has_war":
                return any(scope in pair for pair in self.wars) == (v == "yes")
            if k == "has_war_with":
                return frozenset((scope, v)) in self.wars
            if k == "check_variable":
                vn = scalar(v, "var")
                val = int(scalar(v, "value", "0"))
                cmp = scalar(v, "compare", "equals")
                cur = self.vars[scope][vn]
                if cmp == "greater_than_or_equals":
                    return cur >= val
                return cur == val
            if k == "any_country":
                return False
            raise ValueError(f"unsupported condition in model: {k}")

        return all(one(n) for n in entries)

    def execute(self, entries, scope):
        branch = False
        for node in entries:
            k, v = node.key, node.value
            if k in ("if", "else_if", "else"):
                if k == "if":
                    branch = False
                lim = values(v, "limit")
                if not branch and (k == "else" or not lim or self.test(lim[0], scope)):
                    self.execute([c for c in v if c.key != "limit"], scope)
                    branch = True
                continue
            if k in ("name", "ai_chance", "trigger", "limit"):
                continue
            if isinstance(v, list) and (re.fullmatch(r"[A-Z]{3}", k) or k.isdigit()):
                self.execute(v, int(k) if k.isdigit() else k)
            elif k in self.effects and v == "yes":
                self.execute(self.effects[k], scope)
            elif k == "add_core_of":
                self.cores[scope].add(v)
            elif k == "transfer_state":
                sid = int(v)
                self.owner[sid] = scope
                self.controller[sid] = scope
            elif k == "set_capital":
                if not isinstance(v, list) or scalar(v, "state") is None:
                    raise ValueError("set_capital requires { state = ... }")
                sid = int(scalar(v, "state"))
                if self.owner.get(sid) != scope:
                    raise ValueError(f"capital {sid} not owned by {scope}")
                self.capital[scope] = sid
            elif k == "set_country_flag":
                self.flags[scope].add(scalar(v, "flag") if isinstance(v, list) else v)
            elif k == "clr_country_flag":
                self.flags[scope].discard(v)
            elif k in ("add_ideas", "add_timed_idea"):
                idea = scalar(v, "idea") if isinstance(v, list) else v
                self.ideas[scope].append(idea)
            elif k in ("add_political_power", "add_stability", "add_war_support", "add_opinion_modifier",
                       "country_event", "add_extra_state_shared_building_slots", "add_building_construction",
                       "set_variable", "set_temp_variable", "add_to_tech_sharing_group", "bsm_ea_join_sphere"):
                pass
            elif k == "add_to_variable":
                vn = scalar(v, "var") if isinstance(v, list) else None
                val = int(scalar(v, "value", "1")) if isinstance(v, list) else 1
                if vn:
                    self.vars[scope][vn] += val
            else:
                raise ValueError(f"unsupported effect in model: {k}")


def check():
    failures = []
    reports = []

    def require(ok, msg):
        if not ok:
            failures.append(msg)

    required = [
        MOD / "common/national_focus/britain.txt",
        MOD / "events/GBR_scenario_events.txt",
        MOD / "common/scripted_effects/GBR_scenario_effects.txt",
        MOD / "common/scripted_triggers/GBR_scenario_triggers.txt",
        MOD / "common/ideas/GBR_scenario.txt",
        MOD / "common/decisions/GBR_scenario.txt",
        MOD / "common/decisions/categories/GBR_scenario.txt",
        MOD / "common/opinion_modifiers/GBR_opinion_modifiers.txt",
        MOD / "common/ai_strategy/GBR_strategies.txt",
    ]
    scoped = set(required) | {
        MOD / "common/bookmarks/the_gathering_storm.txt",
        MOD / "common/characters/GBR.txt",
        MOD / "common/ai_strategy_plans/GBR.txt",
        MOD / "common/scripted_effects/bsm_commonwealth_ai_effects.txt",
        MOD / "common/on_actions/_bsm_commonwealth_ai_on_actions.txt",
        MOD / "common/decisions/categories/BSM_categories.txt",
        MOD / "events/LON_events.txt",
        MOD / "events/LON_scenario_events.txt",
        MOD / "common/decisions/LON_crisis_decisions.txt",
        MOD / "common/decisions/LON_investment_decisions.txt",
        MOD / "history/countries/GBR - Britain.txt",
        MOD / "history/countries/GIB - Gibraltal.txt",
    }
    parsed = {}
    for p in sorted(scoped):
        require(p.is_file(), f"missing file: {p.relative_to(ROOT)}")
        if p.is_file():
            try:
                parsed[p] = parse(p.read_text(encoding="utf-8-sig"))
            except ValueError as exc:
                failures.append(f"{p.relative_to(ROOT)}: {exc}")
    if any(p not in parsed for p in required):
        return failures, reports
    reports.append(f"parsed {len(parsed)} GBR/LON/bookmark script files")

    # 1. Non-converging 5-branch GBR focus tree geometry, CFP, prerequisites & ideology transitions
    ft_trees = values(parsed[required[0]], "focus_tree")
    require(len(ft_trees) == 1, f"britain.txt: expected 1 focus_tree, found {len(ft_trees)}")
    ft_tree = ft_trees[0] if ft_trees else []
    focus_nodes = values(ft_tree, "focus")
    focuses = {}
    for fb in focus_nodes:
        fid = scalar(fb, "id")
        require(bool(fid), "britain.txt: focus block without id")
        if fid:
            require(fid not in focuses, f"duplicate focus ID: {fid}")
            focuses[fid] = fb

    pos_map = resolve_focus_positions(focus_nodes)
    coords = defaultdict(list)
    for fid, pos in pos_map.items():
        coords[pos].append(fid)
    for pos, names in coords.items():
        require(len(names) == 1, f"overlapping focus coordinates {pos}: {names}")

    # Continuous focus position overlap check ([cfp_x-80..cfp_x+420] x [cfp_y-80..cfp_y+380], px=x*96, py=y*130)
    cfp_nodes = values(ft_tree, "continuous_focus_position")
    if cfp_nodes and isinstance(cfp_nodes[0], list):
        cfp_x = int(float(scalar(cfp_nodes[0], "x", "50")))
        cfp_y = int(float(scalar(cfp_nodes[0], "y", "1000")))
    else:
        cfp_x, cfp_y = 50, 1000
    for fid, (fx, fy) in pos_map.items():
        px, py = fx * 96, fy * 130
        if (cfp_x - 80 <= px <= cfp_x + 420) and (cfp_y - 80 <= py <= cfp_y + 380):
            failures.append(
                f"continuous_focus_position ({cfp_x},{cfp_y}) overlaps focus {fid} at ({fx},{fy}) -> px=({px},{py})"
            )

    prereqs = defaultdict(list)
    children = defaultdict(list)
    mut_excl = defaultdict(set)
    for fid, fb in focuses.items():
        for n in fb:
            if n.key in ("prerequisite", "mutually_exclusive") and isinstance(n.value, list):
                for ref in values(n.value, "focus"):
                    require(ref in focuses, f"{fid}: unresolved {n.key} -> {ref}")
                    if n.key == "prerequisite":
                        prereqs[fid].append(ref)
                        children[ref].append(fid)
                    else:
                        require(ref != fid, f"{fid}: self-referential mutually_exclusive")
                        mut_excl[fid].add(ref)

    def visit(fid, stack=()):
        require(fid not in stack, f"focus cycle: {' -> '.join(stack + (fid,))}")
        if fid in stack:
            return
        for r in prereqs.get(fid, []):
            visit(r, stack + (fid,))

    for fid in focuses:
        visit(fid)

    # Verify all 5 political roots are mutually exclusive and never reconverge
    political_roots = (
        "GBR_steady_as_she_goes",
        "GBR_the_kings_party",
        "GBR_organize_the_blackshirts",
        "GBR_concessions_to_trade_unions",
        "GBR_eccentric_britannia",
    )
    for r in political_roots:
        require(r in focuses, f"missing 5-branch political root: {r}")
    if all(r in focuses for r in political_roots):
        for a in political_roots:
            for b in political_roots:
                if a != b:
                    require(b in mut_excl[a], f"{a}: must be mutually_exclusive with {b}")
        branch_descendants = {}
        for r in political_roots:
            seen = {r}
            queue = [r]
            while queue:
                cur = queue.pop(0)
                for ch in children.get(cur, []):
                    if ch not in seen:
                        seen.add(ch)
                        queue.append(ch)
            branch_descendants[r] = seen
        for i, r1 in enumerate(political_roots):
            for r2 in political_roots[i + 1:]:
                shared = sorted(branch_descendants[r1] & branch_descendants[r2])
                require(not shared, f"political branches {r1} and {r2} reconverge on shared focuses: {shared}")

    # Retired funnel IDs must not appear in britain.txt or GBR scripts/loc
    retired_funnel_ids = {
        "GBR_commonwealth_1940_summit",
        "GBR_mid_century_welfare_plan",
        "GBR_1945_great_reckoning",
        "GBR_national_health_and_science",
        "GBR_1950_midcentury_horizon",
    }
    for rf in sorted(retired_funnel_ids):
        require(rf not in focuses, f"retired funnel focus still present in britain.txt: {rf}")
    gbr_ref_files = [
        required[0], required[1], required[2], required[3], required[5], required[6], required[8],
        MOD / "common/ai_strategy_plans/GBR.txt",
        MOD / "common/scripted_effects/bsm_commonwealth_ai_effects.txt",
    ]
    for fp in gbr_ref_files:
        if fp in parsed:
            txt = fp.read_text(encoding="utf-8-sig")
            for rf in sorted(retired_funnel_ids):
                require(not re.search(rf"\b{re.escape(rf)}\b", txt),
                        f"{fp.name}: still references retired focus {rf}")
            for node in walk(parsed[fp]):
                if node.key == "has_completed_focus" and isinstance(node.value, str):
                    ref_fid = bare(node.value)
                    if ref_fid.startswith("GBR_"):
                        require(ref_fid in focuses, f"{fp.name}: has_completed_focus references unknown {ref_fid}")

    # War-agnostic guarantee: focuses must never gate unconditionally on has_war = yes at top level of available.
    for fid in sorted(focuses):
        for cond in values(focuses[fid], "available"):
            for n in cond:
                require(not (n.key == "has_war" and n.value == "yes"),
                        f"{fid}: top-level available gates unconditionally on has_war = yes")

    # Economic, military, and foreign branches must not gate on LON/IRE/FRA in prerequisites/available
    independent_roots = {
        "GBR_city_treasury_compact", "GBR_midlands_investment", "GBR_northern_industry",
        "GBR_port_railways", "GBR_merchant_shipbuilding", "GBR_renew_trade",
        "GBR_admiralty_review", "GBR_atlantic_escorts", "GBR_irish_sea_patrol",
        "GBR_global_anchorages", "GBR_home_air_defence", "GBR_expeditionary_standards",
        "GBR_joint_landing_exercises", "GBR_two_island_defence",
        "GBR_dover_question", "GBR_channel_navigation", "GBR_demand_dover",
        "GBR_island_charters", "GBR_gibraltar_gateway", "GBR_ocean_waystations",
    }
    for fid in sorted(independent_roots):
        require(fid in focuses, f"missing expected independent focus: {fid}")
        if fid in focuses:
            for cond in values(focuses[fid], "available"):
                for node in walk(cond):
                    require(not (node.key == "country_exists" and node.value in ("LON", "IRE", "FRA")),
                            f"{fid} gates availability on {node.value}")

    # Verify BSM multi-ideology transitions exist (set_politics -> ruling_party)
    expected_ideologies = (
        "constitutional_monarchy",
        "conservative_democracy",
        "democratic_ideology",
        "rightneutrality",
        "fascism_ideology",
        "anarchism",
        "communism_ideology",
        "technicalism",
        "stupidism",
    )
    ruling_transitions = set()
    for sp_path in (
        required[0],
        required[1],
        required[2],
        required[5],
        MOD / "history/countries/GBR - Britain.txt",
    ):
        if sp_path in parsed:
            for node in walk(parsed[sp_path]):
                if node.key == "set_politics" and isinstance(node.value, list):
                    rp = bare(scalar(node.value, "ruling_party", ""))
                    if rp:
                        ruling_transitions.add(rp)
    for ideo in expected_ideologies:
        require(ideo in ruling_transitions, f"missing BSM ideology transition (set_politics ruling_party = {ideo})")

    reports.append(
        f"5-branch non-converging GBR focus tree ({len(focuses)} nodes, 0 overlaps/cycles, "
        f"cfp=({cfp_x},{cfp_y}) clear, 9 BSM ideology transitions) verified"
    )

    # 2. Event uniqueness, reachability & timeouts
    ev_defs = {}
    ev_counts = Counter()
    for n in parsed[required[1]]:
        if n.key in ("country_event", "news_event") and isinstance(n.value, list):
            eid = scalar(n.value, "id", "")
            ev_counts[eid] += 1
            ev_defs[eid] = n.value
    for eid, cnt in ev_counts.items():
        require(cnt == 1, f"duplicate event ID: {eid}")

    effect_bodies = {n.key: n.value for n in parsed[required[2]] if isinstance(n.value, list)}
    trigger_bodies = {n.key: n.value for n in parsed[required[3]] if isinstance(n.value, list)}

    def outgoing_events(entries, seen=()):
        res = set()
        for node in walk(entries):
            if node.key in ("country_event", "news_event"):
                t = scalar(node.value, "id", "") if isinstance(node.value, list) else bare(node.value)
                if t and t.startswith("gbr_scenario."):
                    res.add(t)
            if node.key in effect_bodies and node.value == "yes" and node.key not in seen:
                res.update(outgoing_events(effect_bodies[node.key], seen + (node.key,)))
        return res

    reach = set()
    for p in (
        required[0],
        required[5],
        MOD / "events/LON_events.txt",
        MOD / "events/LON_scenario_events.txt",
        MOD / "common/scripted_effects/bsm_commonwealth_ai_effects.txt",
        MOD / "common/on_actions/_bsm_commonwealth_ai_on_actions.txt",
    ):
        if p in parsed:
            reach.update(outgoing_events(parsed[p]))
    for eid, body in ev_defs.items():
        if scalar(body, "is_triggered_only") != "yes":
            reach.add(eid)
    pending = list(reach)
    while pending:
        cur = pending.pop()
        for nxt in outgoing_events(ev_defs.get(cur, [])):
            require(nxt in ev_defs, f"{cur}: calls undefined {nxt}")
            if nxt not in reach:
                reach.add(nxt)
                pending.append(nxt)
    dead = sorted(set(ev_defs) - reach)
    require(not dead, f"unreachable events: {dead}")
    reports.append(f"events unique & reachable: {len(ev_defs)} gbr_scenario definitions (0 dead)")

    # 3. Trigger/effect boundary & syntax hygiene
    def dict_names(p):
        names = set()
        def rec(x):
            if isinstance(x, dict):
                if isinstance(x.get("name"), str):
                    names.add(x["name"])
                for ch in x.values():
                    rec(ch)
            elif isinstance(x, list):
                for ch in x:
                    rec(ch)
        rec(json.loads(p.read_text()))
        return names

    all_effs = dict_names(ROOT / "documents/01_effects/effects.json") | set(effect_bodies)
    all_trgs = dict_names(ROOT / "documents/04_triggers/triggers.json") | set(trigger_bodies)
    effect_only = all_effs - all_trgs
    trigger_blocks = {"trigger", "available", "visible", "allowed", "limit", "target_trigger", "cancel_trigger"}
    hygiene_paths = required + [
        MOD / "events/LON_events.txt",
        MOD / "events/LON_scenario_events.txt",
        MOD / "common/decisions/LON_crisis_decisions.txt",
        MOD / "common/characters/GBR.txt",
        MOD / "common/ai_strategy_plans/GBR.txt",
        MOD / "common/scripted_effects/bsm_commonwealth_ai_effects.txt",
    ]
    for p in hygiene_paths:
        if p not in parsed:
            continue
        txt = p.read_text(encoding="utf-8-sig")
        require("temp:" not in txt, f"{p.name}: forbidden temp: variable syntax")
        require(not re.search(r"(?:^|[\s{=])tag\s*=\s*ENG\b", txt) and not re.search(r"=\s*ENG\b", txt),
                f"{p.name}: assigns/checks ENG instead of GBR")
        for node in walk(parsed[p]):
            if node.key in trigger_blocks and isinstance(node.value, list):
                for cond in walk(node.value):
                    require(cond.key not in effect_only, f"{p.name}: effect {cond.key} inside {node.key}")
            if node.key in ("clamp_variable", "clamp_temp_variable") and isinstance(node.value, list):
                require(bool(scalar(node.value, "var")), f"{p.name}: {node.key} missing var =")
            if node.key == "set_country_flag" and isinstance(node.value, list):
                require(bool(scalar(node.value, "flag")), f"{p.name}: timed set_country_flag missing flag =")
            if node.key == "set_capital":
                require(isinstance(node.value, list) and bool(scalar(node.value, "state")), f"{p.name}: scalar set_capital")
    reports.append("trigger/effect boundaries, syntax hygiene, and GBR-only scope verified")

    # 4. Localisation BOM, uniqueness, full key resolution
    all_locs = defaultdict(list)
    for lp in (MOD / "localisation/japanese").rglob("*.yml"):
        raw = lp.read_bytes()
        t = raw.decode("utf-8-sig", errors="ignore")
        for k in LOC.findall(t):
            all_locs[k].append(lp)

    new_ymls = [
        MOD / "localisation/japanese/GBR_scenario_focus_l_japanese.yml",
        MOD / "localisation/japanese/GBR_scenario_events_l_japanese.yml",
        MOD / "localisation/japanese/GBR_scenario_ideas_l_japanese.yml",
        MOD / "localisation/japanese/GBR_scenario_decisions_l_japanese.yml",
        MOD / "localisation/japanese/GBR_cosmetic_and_parties_l_japanese.yml",
    ]
    focus_loc_keys = set()
    cosmetic_loc_keys = set()
    for yp in new_ymls + [MOD / "localisation/japanese/LON_scenario_events_l_japanese.yml", MOD / "localisation/japanese/bakasekai/bsm_system_l_japanese.yml"]:
        require(yp.is_file(), f"missing localisation file: {yp.relative_to(ROOT)}")
        if not yp.is_file():
            continue
        raw = yp.read_bytes()
        require(raw.startswith(b"\xef\xbb\xbf") and not raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"),
                f"missing or double UTF-8 BOM: {yp.name}")
        lines = raw.decode("utf-8-sig").splitlines()
        require(lines and lines[0].strip() == "l_japanese:", f"bad l_japanese header: {yp.name}")
        for ln, l in enumerate(lines[1:], 2):
            if l.strip() and not l.lstrip().startswith("#"):
                pat = r'\s*[^\s:#]+:\d*\s+"(?:\\.|[^"\\])*"(?:\s+#.*)?\s*' if yp.name in ("bsm_system_l_japanese.yml", "GBR_cosmetic_and_parties_l_japanese.yml") else r'\s*[^\s:#]+:\d*\s+"(?:\\.|[^"\\])*"\s*'
                require(bool(re.fullmatch(pat, l)), f"malformed yml line: {yp.name}:{ln}")
        if yp.name == "GBR_scenario_focus_l_japanese.yml":
            for l in lines[1:]:
                m = re.match(r'^\s*([^\s:#]+):\d*\s+"', l)
                if m:
                    focus_loc_keys.add(m.group(1))
        elif yp.name == "GBR_cosmetic_and_parties_l_japanese.yml":
            for l in lines[1:]:
                m = re.match(r'^\s*([^\s:#]+):\d*\s+"', l)
                if m:
                    cosmetic_loc_keys.add(m.group(1))

    for rf in sorted(retired_funnel_ids):
        require(rf not in focus_loc_keys and f"{rf}_desc" not in focus_loc_keys,
                f"GBR_scenario_focus_l_japanese.yml: still contains retired key for {rf}")

    expected_keys = set(cosmetic_loc_keys)
    for fid in focuses:
        expected_keys.update((fid, f"{fid}_desc"))
    for eid, body in ev_defs.items():
        for field in ("title", "desc"):
            for val in values(body, field):
                if isinstance(val, str):
                    expected_keys.add(bare(val))
                elif isinstance(val, list):
                    txt_k = scalar(val, "text")
                    if txt_k:
                        expected_keys.add(bare(txt_k))
        for n in body:
            if n.key == "option" and isinstance(n.value, list):
                opt_name = bare(scalar(n.value, "name", ""))
                if opt_name:
                    expected_keys.add(opt_name)
    for ideas_blk in values(parsed[required[4]], "ideas"):
        for n in ideas_blk:
            if isinstance(n.value, list) and n.key != "hidden_ideas":
                for ib in n.value:
                    expected_keys.update((ib.key, f"{ib.key}_desc"))
    for op_blk in values(parsed[required[7]], "opinion_modifiers"):
        for op in op_blk:
            expected_keys.add(op.key)
    for cat in parsed[required[6]]:
        expected_keys.update((cat.key, f"{cat.key}_desc"))
    for cat in parsed[required[5]]:
        if isinstance(cat.value, list):
            for db in cat.value:
                if isinstance(db.value, list):
                    expected_keys.update((db.key, f"{db.key}_desc"))
    expected_keys.update(("GBR_GATHERING_STORM_DESC", "LON_GATHERING_STORM_DESC", "LON.33.c"))
    for yp in new_ymls:
        if yp.is_file():
            for l in yp.read_text(encoding="utf-8-sig").splitlines()[1:]:
                m = re.match(r'^\s*([^\s:#]+):\d*\s+"', l)
                if m:
                    expected_keys.add(m.group(1))

    for k in sorted(expected_keys):
        cnt = len(all_locs[k])
        require(cnt == 1, f"loc {k}: expected 1 def, found {cnt} ({[p.name for p in all_locs[k]]})")
    reports.append(f"Japanese loc BOM/uniqueness verified: {len(expected_keys)} keys")

    # 5. Territorial & Consent model tests
    def run_exchange(case):
        m = GbrModel(effect_bodies, trigger_bodies)
        if case == "normal":
            m.execute(values(ev_defs["gbr_scenario.15"], "option")[0], "LON")
            m.execute(values(ev_defs["gbr_scenario.16"], "option")[0], "IRE")
            require(m.owner[126] == "LON" and m.capital["LON"] == 126, "126 must move to LON")
            require(m.owner[113] == "IRE" and m.capital["IRE"] == 113, "113 must move to IRE")
            require(m.capital["GBR"] == 128, "GBR capital must move to 128 before 126 leaves")
            require("GBR_london_exchange_lon_consent" not in m.flags["LON"], "stale LON consent")
            require("GBR_london_exchange_ire_consent" not in m.flags["IRE"], "stale IRE consent")
        elif case == "lon_refuses":
            m.flags["GBR"].add("GBR_london_exchange_pending")
            m.execute(values(ev_defs["gbr_scenario.15"], "option")[1], "LON")
            require(m.owner[126] == "GBR" and m.owner[113] == "LON", "LON refusal must preserve ownership")
            require("GBR_london_exchange_pending" not in m.flags["GBR"], "LON refusal must clear pending")
        elif case == "ire_refuses":
            m.execute(values(ev_defs["gbr_scenario.15"], "option")[0], "LON")
            m.execute(values(ev_defs["gbr_scenario.16"], "option")[1], "IRE")
            require(m.owner[126] == "GBR" and m.owner[113] == "LON", "IRE refusal must preserve ownership")
            require("GBR_london_exchange_lon_consent" not in m.flags["LON"], "IRE refusal must clear LON consent")
        elif case in ("war", "foreign_126", "foreign_113", "no_backup"):
            if case == "war":
                m.wars.add(frozenset(("GBR", "FRA")))
            elif case == "foreign_126":
                m.owner[126] = m.controller[126] = "FRA"
            elif case == "foreign_113":
                m.owner[113] = m.controller[113] = "FRA"
            else:
                for sid in (128, 130, 132, 121):
                    m.owner[sid] = m.controller[sid] = "FRA"
            m.flags["LON"].add("GBR_london_exchange_lon_consent")
            m.flags["IRE"].add("GBR_london_exchange_ire_consent")
            m.execute(effect_bodies["GBR_execute_london_exchange"], "GBR")
            if case != "foreign_126":
                require(m.owner[126] == "GBR", f"{case} unexpectedly moved 126")
            if case != "foreign_113":
                require(m.owner[113] == "LON", f"{case} unexpectedly moved 113")

    for c in ("normal", "lon_refuses", "ire_refuses", "war", "foreign_126", "foreign_113", "no_backup"):
        run_exchange(c)

    # Dover tests
    m_dov_yes = GbrModel(effect_bodies, trigger_bodies)
    m_dov_yes.flags["GBR"].add("GBR_dover_claim_pending")
    m_dov_yes.execute(values(ev_defs["gbr_scenario.24"], "option")[0], "FRA")
    require(m_dov_yes.owner[835] == "GBR" and "GBR_dover_claim_pending" not in m_dov_yes.flags["GBR"], "Dover transfer failed")
    m_dov_no = GbrModel(effect_bodies, trigger_bodies)
    m_dov_no.flags["GBR"].add("GBR_dover_claim_pending")
    m_dov_no.execute(values(ev_defs["gbr_scenario.24"], "option")[2], "FRA")
    require(m_dov_no.owner[835] == "FRA" and "GBR_dover_claim_pending" not in m_dov_no.flags["GBR"], "Dover refusal corrupted state")

    # Federation signatory count test
    m_fed = GbrModel(effect_bodies, trigger_bodies)
    m_fed.execute(values(ev_defs["gbr_scenario.6"], "option")[0], "CAN")
    m_fed.execute(values(ev_defs["gbr_scenario.6"], "option")[0], "ZAF")
    m_fed.execute(values(ev_defs["gbr_scenario.6"], "option")[1], "AST")
    require(m_fed.vars["GBR"]["GBR_federation_signatories"] == 2, "federation signatory count wrong")
    require(m_fed.test([Entry("GBR_has_federation_quorum", "=", "yes")], "GBR"), "quorum check failed at 2 signatories")
    require("GBR_federation_refused_flag" in m_fed.flags["AST"], "refusing AST must stay marked refused outside federation")

    reports.append("territorial/consent/quorum model: 10 cases passed (static simulation, not HOI4 runtime)")

    # 6. Fallen Empires (1936-56 crisis), Super Events, Game Rule, and 1947-56 London Mayors contracts
    fe_scripts = [
        MOD / "common/game_rules/bsm_fallen_empire_rules.txt",
        MOD / "common/scripted_triggers/_bsm_fallen_empire_triggers.txt",
        MOD / "common/ideas/_bsm_fallen_empire.txt",
        MOD / "common/opinion_modifiers/_bsm_fallen_empire_opinion_modifiers.txt",
        MOD / "common/scripted_effects/_bsm_fallen_empire_effects.txt",
        MOD / "common/on_actions/_bsm_fallen_empire_on_actions.txt",
        MOD / "events/_bsm_fallen_empire_events.txt",
        MOD / "events/bsm_fallen_empire_events.txt",
        MOD / "common/decisions/categories/bsm_fallen_empire_categories.txt",
        MOD / "common/decisions/bsm_fallen_empire_decisions.txt",
        MOD / "events/BAKA_SuperEvents.txt",
        MOD / "common/scripted_localisation/Super_Event_Scripted_Loc.txt",
        MOD / "common/scripted_guis/super_events.txt",
    ]
    fe_parsed = {}
    for fp in fe_scripts:
        require(fp.is_file(), f"missing FE/Super file: {fp.relative_to(ROOT)}")
        if fp.is_file():
            try:
                fe_parsed[fp] = parse(fp.read_text(encoding="utf-8-sig"))
            except ValueError as exc:
                failures.append(f"{fp.relative_to(ROOT)}: {exc}")

    if len(fe_parsed) == len(fe_scripts):
        fe_effects_txt = (MOD / "common/scripted_effects/_bsm_fallen_empire_effects.txt").read_text(encoding="utf-8-sig")
        fe_on_actions_txt = (MOD / "common/on_actions/_bsm_fallen_empire_on_actions.txt").read_text(encoding="utf-8-sig")
        fe_triggers_txt = (MOD / "common/scripted_triggers/_bsm_fallen_empire_triggers.txt").read_text(encoding="utf-8-sig")
        require("bsm_fe_setup_done" in fe_effects_txt, "bsm_fallen_empire_setup lacks idempotency guard")
        require("add_research_slot" not in fe_effects_txt, "infinite add_research_slot gift still present in FE effects")
        require("category = all" not in fe_effects_txt, "invalid category = all still present in FE effects")
        require("on_monthly" not in fe_on_actions_txt, "FE on_monthly spam hook still present")
        require("management_system" in fe_triggers_txt and "management_system" in fe_on_actions_txt,
                "FE triggers/on_actions do not exclude management_system (XXX)")
        for fid in ("baka_super.10", "baka_super.11", "baka_super.12"):
            super_txt = (MOD / "events/BAKA_SuperEvents.txt").read_text(encoding="utf-8-sig")
            require(f"id = {fid}" in super_txt, f"missing super event {fid}")
        for spf in ("spflag_FE_Gandara_Awakens", "spflag_FE_War_In_Heaven", "spflag_FE_Non_Aligned_League"):
            for spath in (
                MOD / "common/scripted_localisation/Super_Event_Scripted_Loc.txt",
                MOD / "common/scripted_guis/super_events.txt",
            ):
                require(spf in spath.read_text(encoding="utf-8-sig"), f"{spath.name}: missing {spf}")

    fe_ymls = [
        MOD / "localisation/japanese/bakasekai/_bsm_fallen_empire_l_japanese.yml",
        MOD / "localisation/japanese/bsm_fallen_empire_l_japanese.yml",
        MOD / "localisation/japanese/replace/bakasekai/super_localisation_l_japanese.yml",
    ]
    for yp in fe_ymls:
        raw = yp.read_bytes()
        require(raw.startswith(b"\xef\xbb\xbf") and not raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"),
                f"invalid BOM on {yp.name}")
        lines = raw.decode("utf-8-sig").splitlines()
        require(lines and lines[0].strip() == "l_japanese:", f"bad header on {yp.name}")

    lon_chars_txt = (MOD / "common/characters/LON.txt").read_text(encoding="utf-8-sig")
    lon_hist_txt = (MOD / "history/countries/LON - Ireland.txt").read_text(encoding="utf-8-sig")
    lon_ev_txt = (MOD / "events/LON_events.txt").read_text(encoding="utf-8-sig")
    mayors_1947_56 = [
        ("LON_frederick_wells", "LON.70"),
        ("LON_george_aylwen", "LON.71"),
        ("LON_frederick_rowland", "LON.72"),
        ("LON_denys_lowson", "LON.73"),
        ("LON_leslie_boyce", "LON.74"),
        ("LON_rupert_de_la_bere", "LON.75"),
        ("LON_noel_bowater", "LON.76"),
        ("LON_seymour_howard", "LON.77"),
        ("LON_cuthbert_ackroyd", "LON.78"),
        ("LON_cullum_welch", "LON.79"),
    ]
    for char_id, ev_id in mayors_1947_56:
        require(char_id in lon_chars_txt and f"recruit_character = {char_id}" in lon_hist_txt,
                f"missing 1947-56 London mayor character/recruitment: {char_id}")
        require(f"id = {ev_id}" in lon_ev_txt and len(all_locs[char_id]) == 1,
                f"missing event or loc for 1947-56 London mayor: {char_id} / {ev_id}")
    reports.append("Fallen Empires 1936-56 crisis, Super Events (10-12), and 1947-56 London Mayors (10) verified")
    return failures, reports


def main():
    failures, reports = check()
    for r in reports:
        print("CHECK" if failures else "PASS", r)
    for f in failures:
        print("FAIL", f)
    print("SKIP HOI4 runtime execution, GUI rendering, AI long-run & save compatibility")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
