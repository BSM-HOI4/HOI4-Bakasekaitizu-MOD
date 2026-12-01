#!/usr/bin/env python3
"""Verify the JPN/JSH Plan C contracts with the Python standard library.

Run from any directory. Use --game-dir for a nonstandard vanilla installation
and --wait-for-localisation SECONDS to recheck while Track B1 is in progress.
Focus and event reachability are static checks, with no HOI4 execution.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from itertools import combinations, product
import json
from pathlib import Path
import re
from struct import unpack_from
import time

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "bakasekai"
GEOMETRY = dict(x_step=48, y_step=110, node_width=176, node_height=60,
                horizontal_gap=16, vertical_gap=20)
HOI4_GRID = dict(x_step=96, y_step=130, node_width=176, node_height=60,
                 horizontal_gap=16, vertical_gap=20)
JPN_ROUTES = (
    ("JPN_vote_civilian_party", "JPN_restore_strong_japan"),
    ("JPN_vote_imperial_way_party", "JPN_emperors_true_intent"),
    ("JPN_rise_of_the_military", "JPN_military_supremacy_path"),
    ("JPN_vote_divine_party", "JPN_sacred_education"),
    ("JPN_support_vertical_party", "JPN_conceptualize_leadership"),
    ("JPN_peoples_revolution", "JPN_dismantle_the_zaibatsu"),
)
OWNED = re.compile(r"(?:^|[^a-z])(?:jpn|jsh|japan|jmnf|bsm_jp)(?:[^a-z]|$)", re.I)
LOC_PREFIX = re.compile(
    r"^(?:JPN|JAP|JSH|JMNF|BSM_JP|bsm_jpn|sp_event_JPN|comic_market|jpn_pol|"
    r"jpn_diplo|jpn_endgame|jpn_news|jsh_companion)(?=[_.]|$)",
    re.I,
)
VANILLA_IDEOLOGIES = {"democratic", "communism", "fascism", "neutrality"}
EVENT_TYPES = {"country_event", "news_event", "state_event", "unit_leader_event", "operative_leader_event"}
EVENT_ID = re.compile(r"[\w-]+\.\d+$")
TOKEN = re.compile(r'\s+|#[^\n]*|"(?:\\.|[^"\\])*"|[{}]|[<>=!?]+|[^\s{}<>=!?"#]+')
OPERATORS = {"=", "<", ">", "<=", ">=", "!=", "?="}
LOC_KEY = re.compile(r"\s*([^\s:#]+):")
LOC_ROW = re.compile(r'\s*([^\s:#]+):\d*\s+"((?:\\.|[^"\\])*)"(?:\s*#.*)?\s*')
BAD_FORMAT = re.compile(r"\|(?:a0\+|R0|\+0|\+=%)")
KEY = re.compile(r"[A-Za-z_0-9][\w.:-]*$", re.ASCII)

FOCUS_FILES = {
    "common/national_focus/japan.txt": ("japan", "jpn", 375),
    "common/national_focus/JSH.txt": ("JSH_focus", "jsh", 14),
}
EVENT_RANGES = {
    "events/JPN_pol.txt": {"jpn_pol": 35, "comic_market": 7, "jpn_news": 10},
    "events/JPN_diplomacy.txt": {"jpn_diplo": 45},
    "events/JPN_endgame.txt": {"jpn_endgame": 15, "jsh_companion": 6},
    "events/JMNF_military.txt": {"JMNF": 12},
}
SUPER_NAMES = ("Shogunate", "Takamagahara", "Shiga_Charter", "Meridian_Empire")
SUPER_EVENTS = {f"baka_super.{i}": f"JPN_{name}" for i, name in enumerate(SUPER_NAMES, 13)}
SUPER_FILE = "events/BAKA_SuperEvents.txt"
PROPOSALS = {
    *(f"jpn_diplo.{i}" for i in (
        4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 18, 20, 21, 22, 24, 25, 26, 27,
        28, 29, 31, 32, 33, 35, 36, 37, 38, 39, 40, 41, 42, 45,
    )),
    "jpn_endgame.13", "jpn_endgame.14", "jsh_companion.3",
}
SUBJECTS = {"JSH", "SCC", "CTO"}
DIET_GUI = "interface/bsm_jpn_diet_gui.gui"
DIET_SCRIPT = "common/scripted_guis/bsm_jpn_diet_gui.txt"
EA_INIT = "common/scripted_effects/bsm_ea_initialization.txt"
CURRENCY = "common/scripted_effects/_bsm_national_currency.txt"
JPN_HISTORY = "history/countries/JPN - Japan.txt"
NTS = "common/national_focus/NTS.txt"
JAP_AUTONOMY = "common/autonomous_states/_bsm_JAP.txt"
REQUIRED = {
    *FOCUS_FILES, *EVENT_RANGES, SUPER_FILE, DIET_GUI, DIET_SCRIPT, EA_INIT,
    CURRENCY, JPN_HISTORY, NTS, JAP_AUTONOMY, "tests/japan.txt",
    "common/ai_strategy_plans/JPN.txt", "common/characters/JPN.txt",
    "common/autonomous_states/_bsm_jpn_subjects.txt",
    "common/game_rules/bsm_jpn_ai_rules.txt", "common/ideas/BSM_jpn.txt",
    "common/decisions/JPN_scenario_decisions.txt",
    "common/decisions/categories/JPN_scenario_categories.txt",
    "common/on_actions/_bsm_jpn_on_actions.txt",
    "common/scripted_effects/JPN_scenario_effects.txt",
    "common/scripted_triggers/JPN_scenario_triggers.txt",
    "common/scripted_guis/super_events.txt",
    "common/scripted_localisation/Super_Event_Scripted_Loc.txt",
    "interface/BSM_super.gui", "interface/BSM_jpn_gfx.gfx",
    "interface/BSM_jpn_goals.gfx", "interface/BSM_jpn_goals_shine.gfx",
}
LEGACY_UNUSED = {"common/ideas/japan.txt", "events/Japan.txt"}
VANILLA_SPRITE_PREFIXES = (
    "GFX_idea_generic_",
    "GFX_idea_POL_succesful_four_year_plan",
    "GFX_idea_asia_generic_",
    "GFX_report_event_generic_",
    "GFX_news_event_generic_",
)
VANILLA_EVENT_TEX = re.compile(r"^gfx/event_pictures/(?:news|report)_event_generic_.*\.dds$", re.I)
VANILLA_IDEA_TEX = re.compile(
    r"^gfx/interface/ideas/(?:idea_)?(?:JAP_[a-z_]+|generic_|chuichi_nagumo|fushimi_hiroyasu|"
    r"hajime_sugiyama|hideki_tojo|hideo_itokawa|hino_kumazo|hisaichi_terauchi|hitoshi_imamura|"
    r"isoroku_yamamoto|jap_|kanin_kotohito|kenji_doihara|kijuro_shidehara|kingoro_hashimoto|"
    r"korechika_anami|man_militarism|matome_ugaki|minoru_genda|mitsuo_fuchida|neutrality_idea|"
    r"nishizo_tsukahara|osami_nagano|sanzo_nosaka|shigetaro_shimada|soemu_toyoda|takuo_godo|"
    r"tateo_kato|tomoyuki_yamashita|torashiro_kawabe|warrior_traditions_idea|yasuji_okamura|"
    r"yoshio_nishina|yoshitoshi_tokugawa).*\.dds$",
    re.I,
)
VANILLA_LOC_KEYS = {
    "aichi", "kawasaki", "kure_naval_arsenal", "maizuru_naval_arsenal",
    "mitsubishi", "nakajima", "nissan", "osaka_army_arsenal",
    "sasebo_naval_arsenal", "sumitomo", "yokosuka", "yokosuka_naval_arsenal",
    "JAP_idemitsu_kosan", "RULE_CANNOT_USE_THIS_TT", "RULE_DESC_IS_A_SUBJECT",
}
NO_LITERAL_FILES = {
    "events/JPN_pol.txt",
    "events/JPN_diplomacy.txt",
    "events/JPN_endgame.txt",
    "events/JMNF_military.txt",
    "interface/bsm_jpn_diet_gui.gui",
    "common/scripted_guis/bsm_jpn_diet_gui.txt",
    "common/game_rules/bsm_jpn_ai_rules.txt",
}
NON_ASCII = re.compile(r"[^\x00-\x7f]")
PARAM_MACRO = re.compile(r"\$[A-Za-z0-9_]+\$")
SHARED = {SUPER_FILE, EA_INIT, CURRENCY, NTS, JAP_AUTONOMY, "tests/japan.txt",
          "common/scripted_guis/super_events.txt",
          "common/scripted_localisation/Super_Event_Scripted_Loc.txt", "interface/BSM_super.gui"}
TRIGGER_FIELDS = {
    "trigger", "available", "available_if_capitulated", "visible", "allowed",
    "limit", "potential", "enable", "abort", "cancel", "target_trigger",
    "target_root_trigger", "cancel_trigger", "remove_trigger", "activation",
    "allow_branch", "bypass", "modifier", "ai_chance", "ai_will_do",
}
LOGICAL = {"AND", "OR", "NOT", "NOR", "NAND", "hidden_trigger", "custom_trigger_tooltip"}
WAR_TRIGGERS = {"has_war", "has_war_with", "has_offensive_war", "has_defensive_war",
                "has_war_together_with", "is_in_faction_at_war", "has_capitulated",
                "has_civil_war", "has_wargoal_against"}


@dataclass
class Entry:
    key: str
    op: str
    value: str | list[Entry]
    line: int


def parse(source: str) -> list[Entry]:
    """Parse Clausewitz assignments, comparisons, and lists without dropping tokens."""
    tokens = []
    cursor = 0
    for match in TOKEN.finditer(source):
        if match.start() != cursor:
            raise ValueError(f"line {source.count(chr(10), 0, cursor) + 1}: invalid token or string")
        cursor = match.end()
        token = match[0]
        if not token.isspace() and not token.startswith("#"):
            tokens.append((token, match.start()))
    if cursor != len(source):
        raise ValueError(f"line {source.count(chr(10), 0, cursor) + 1}: invalid trailing token or string")

    def fail(offset, detail):
        raise ValueError(f"line {source.count(chr(10), 0, offset) + 1}: {detail}")

    index = 0
    # Precompute line starts once so large script files remain inexpensive to parse.
    line_starts = [m.end() for m in re.finditer("\n", source)]

    def read_block(opening=None):
        nonlocal index
        result = []
        while index < len(tokens):
            key, offset = tokens[index]
            index += 1
            if key == "}":
                if opening is None:
                    fail(offset, "unmatched closing brace")
                return result
            line = bisect_right(line_starts, offset) + 1
            if key == "{":
                if opening is None:
                    fail(offset, "anonymous block at file scope")
                result.append(Entry("", "", read_block(offset), line))
                continue
            if key[0] in "<>=!?":
                fail(offset, f"unexpected operator {key!r}")
            if index == len(tokens) or tokens[index][0][0] not in "<>=!?":
                if opening is None:
                    fail(offset, f"expected assignment after {key!r}")
                result.append(Entry(key.strip('"'), "", "", line))
                continue
            op, op_offset = tokens[index]
            index += 1
            if op not in OPERATORS:
                fail(op_offset, f"invalid operator {op!r}")
            if index == len(tokens):
                fail(op_offset, f"missing value for {key}")
            value, value_offset = tokens[index]
            index += 1
            if value == "{":
                value = read_block(value_offset)
            elif value == "}" or value[0] in "<>=!?":
                fail(value_offset, f"missing value for {key}")
            else:
                value = value.strip('"')
            result.append(Entry(key.strip('"'), op, value, line))
        if opening is not None:
            fail(opening, "unclosed block")
        return result

    return read_block()


def walk(nodes):
    for node in nodes:
        yield node
        if isinstance(node.value, list):
            yield from walk(node.value)


def fields(nodes, key):
    return [node.value for node in nodes if node.key == key]


def field(nodes, key, default=None):
    return next((node.value for node in nodes if node.key == key), default)


def blocks(nodes, key):
    return [value for value in fields(nodes, key) if isinstance(value, list)]


def block(nodes, key):
    return next(iter(blocks(nodes, key)), [])


def number(value):
    try:
        result = Decimal(value) if isinstance(value, str) else Decimal("NaN")
    except InvalidOperation:
        return Decimal("NaN")
    return result if result.is_finite() else Decimal("NaN")


def integer(value):
    result = number(value)
    if not result.is_finite() or result != result.to_integral_value():
        raise ValueError(f"expected integer, got {value!r}")
    return int(result)


def tag_scope(key):
    return key not in LOGICAL and bool(re.fullmatch(r"[A-Z]{3}", key))


class Verification:
    def __init__(self, game_dir):
        self.game_dir = game_dir
        self.parsed = {}
        self.errors = defaultdict(list)
        self.loc_keys = defaultdict(set)
        self.focus_trees = {}
        self.reachable_focuses = {}
        self.event_definitions = {}
        self.effects = {}
        self.effect_bodies = {}
        self.triggers = {}

    def require(self, group, condition, message):
        if not condition:
            self.errors[group].append(message)

    def load(self, relative, *, required=False, cache=True):
        if relative in self.parsed:
            return self.parsed[relative]
        try:
            nodes = parse((MOD / relative).read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, ValueError, RecursionError) as error:
            if required:
                self.require("syntax", False, f"{relative}: {error}")
            nodes = []
        if cache:
            self.parsed[relative] = nodes
        return nodes

    def check_syntax(self):
        owned = set()
        for folder in ("common", "events", "history", "interface"):
            for path in (MOD / folder).rglob("*"):
                if path.suffix.lower() in {".txt", ".gui", ".gfx"} and OWNED.search(path.stem):
                    owned.add(path.relative_to(MOD).as_posix())
        navy_effects = "common/scripted_effects/_BSM_navy_no_MtG.txt"
        if (MOD / navy_effects).is_file():
            self.load(navy_effects, required=True)
        states = sorted((MOD / "history/states").glob("533[ -]*.txt"))
        self.require("guardrails", len(states) == 1, "expected exactly one state 533 history file")
        if len(states) == 1:
            self.state_533 = states[0].relative_to(MOD).as_posix()
            owned.add(self.state_533)
        else:
            self.state_533 = None
        for relative in sorted(owned | REQUIRED):
            self.load(relative, required=True)
        return sorted((owned | REQUIRED) - SHARED - {self.state_533})

    def loc(self, key, source):
        if isinstance(key, str) and KEY.fullmatch(key):
            self.loc_keys[key].add(source)

    def names_and_desc(self, key, source, body, name_field="name"):
        self.loc(field(body, name_field, key), source)
        self.loc(field(body, "desc", key + "_desc"), source)

    def check_focuses(self):
        group = "focus"
        geometry = GEOMETRY
        try:
            configured = json.loads((ROOT / "tools/scenario_focus_layout.json").read_text())["geometry"]
            self.require(group, configured == geometry, f"layout config changed: {configured}")
        except (OSError, ValueError, KeyError) as error:
            self.require(group, False, f"cannot read layout configuration: {error}")
        for relative, (tree_id, icon_tag, expected_count) in FOCUS_FILES.items():
            trees = blocks(self.parsed[relative], "focus_tree")
            matching = [tree for tree in trees if field(tree, "id") == tree_id]
            self.require(group, len(matching) == 1, f"{relative}: expected one {tree_id} focus tree")
            tree = next(iter(matching), [])
            focuses = {}
            prereqs = {}
            excluded = {}
            nodes = blocks(tree, "focus")
            self.require(group, len(nodes) == expected_count,
                         f"{tree_id}: expected {expected_count} focuses, found {len(nodes)}")
            for body in nodes:
                fid = field(body, "id")
                if not isinstance(fid, str) or not fid or fid in focuses:
                    self.require(group, False, f"{tree_id}: missing or duplicate focus id {fid!r}")
                    continue
                focuses[fid] = body
                cost = number(field(body, "cost"))
                self.require(group, cost.is_finite() and cost > 0, f"{fid}: no positive cost")
                rewards = blocks(body, "completion_reward")
                self.require(group, len(rewards) == 1 and bool(rewards[0]),
                             f"{fid}: missing or empty completion_reward")
                self.names_and_desc(fid, relative, body, "text")
                prereqs[fid] = [frozenset(ref for ref in fields(part, "focus") if isinstance(ref, str))
                                for part in blocks(body, "prerequisite")]
                excluded[fid] = {ref for part in blocks(body, "mutually_exclusive")
                                 for ref in fields(part, "focus") if isinstance(ref, str)}
            self.focus_trees[tree_id] = focuses
            for fid, body in focuses.items():
                for part in prereqs[fid]:
                    self.require(group, bool(part), f"{fid}: empty prerequisite group")
                references = set().union(*prereqs[fid], excluded[fid])
                references.update(n.value for n in walk(body)
                                  if n.key == "has_completed_focus" and isinstance(n.value, str))
                for missing in sorted(references - focuses.keys()):
                    self.require(group, False, f"{fid}: missing focus reference {missing}")
                for other in sorted(excluded[fid] & focuses.keys()):
                    self.require(group, other != fid and fid in excluded[other],
                                 f"{fid}: invalid or asymmetric mutually_exclusive with {other}")

            self.check_geometry(tree_id, tree, focuses)
            choices = focus_routes(focuses, prereqs, excluded, self.triggers)
            self.reachable_focuses[relative] = choices.keys()
            for fid in sorted(focuses.keys() - choices.keys()):
                self.require(group, False, f"{fid}: no compatible prerequisite route")
            if tree_id == "japan":
                capstone = "JPN_1956_eternal_horizon"
                peaceful = focus_routes(focuses, prereqs, excluded, self.triggers, peaceful=True)
                self.require(group, capstone in peaceful,
                             f"{capstone}: no route by 1956 at peace without Fallen Empire crisis flags")
                jmnf_count = sum(1 for fid in focuses if fid.startswith("JMNF_"))
                self.require(group, jmnf_count == 119,
                             f"japan: expected 119 restored JMNF focuses, found {jmnf_count}")
                children = defaultdict(list)
                for fid in focuses:
                    for grp in prereqs[fid]:
                        for p in grp:
                            children[p].append(fid)
                for opener, hub in JPN_ROUTES:
                    seen, stack = set(), [hub]
                    while stack:
                        u = stack.pop()
                        if u not in seen and u in focuses:
                            seen.add(u)
                            stack.extend(children[u])
                    seen.add(opener)
                    self.require(group, len(seen) >= 30,
                                 f"{opener}: expected >= 30 focuses in route, found {len(seen)}")

    def check_geometry(self, tree_id, tree, focuses):
        group = "focus"
        g = HOI4_GRID
        base_positions = {}

        def resolve(fid, shifted=frozenset(), cache=None, chain=()):
            target_cache = base_positions if cache is None else cache
            if fid in target_cache:
                return target_cache[fid]
            if fid in chain or fid not in focuses:
                raise ValueError(f"bad relative_position_id chain: {' -> '.join((*chain, fid))}")
            body = focuses[fid]
            x, y = integer(field(body, "x")), integer(field(body, "y"))
            anchor = field(body, "relative_position_id")
            if isinstance(anchor, list):
                raise ValueError("invalid relative_position_id block")
            if anchor:
                ax, ay = resolve(anchor, shifted, target_cache, (*chain, fid))
                x, y = x + ax, y + ay
            if fid in shifted:
                for off in blocks(body, "offset"):
                    x += integer(field(off, "x", "0"))
                    y += integer(field(off, "y", "0"))
            target_cache[fid] = x, y
            return x, y

        for fid in focuses:
            try:
                resolve(fid)
            except ValueError as error:
                self.require(group, False, f"{fid}: {error}")

        children = defaultdict(list)
        for fid, body in focuses.items():
            for pr in blocks(body, "prerequisite"):
                for ref in fields(pr, "focus"):
                    if isinstance(ref, str):
                        children[ref].append(fid)

        def subtree(root):
            seen, stack = set(), [root]
            while stack:
                u = stack.pop()
                if u not in seen and u in focuses:
                    seen.add(u)
                    stack.extend(children[u])
            return seen

        if tree_id == "japan":
            opener_ids = {op for op, _ in JPN_ROUTES}
            route_subtrees = {op: subtree(hub) | {op} for op, hub in JPN_ROUTES}
            collapse_nodes = subtree("JPN_collapse")
            shared = set(focuses) - set().union(*route_subtrees.values(), collapse_nodes)
            views = [("pre_election", shared | opener_ids, frozenset())]
            for op, _ in JPN_ROUTES:
                views.append((f"route_{op}", shared | route_subtrees[op] | collapse_nodes, frozenset({op})))
        else:
            views = [("all", set(focuses), frozenset())]

        continuous = block(tree, "continuous_focus_position")
        try:
            cx, cy = integer(field(continuous, "x")), integer(field(continuous, "y"))
        except ValueError as error:
            self.require(group, False, f"{tree_id}: invalid continuous_focus_position: {error}")
            return
        left, right, top, bottom = cx - 80, cx + 420, cy - 80, cy + 380

        for vname, active, shifted in views:
            vpos = {}
            for fid in active:
                try:
                    resolve(fid, shifted, vpos)
                except ValueError:
                    continue
            for (first, (x, y)), (second, (ox, oy)) in combinations(sorted(vpos.items()), 2):
                overlaps = (abs(x - ox) * g["x_step"] < g["node_width"] + g["horizontal_gap"]
                            and abs(y - oy) * g["y_step"] < g["node_height"] + g["vertical_gap"])
                self.require(group, not overlaps,
                             f"{tree_id} ({vname}): {first} {(x, y)} overlaps {second} {(ox, oy)}")
            for fid, (x, y) in vpos.items():
                px, py = x * g["x_step"], y * g["y_step"]
                overlap = (px + g["node_width"] / 2 > left and px - g["node_width"] / 2 < right
                           and py + g["node_height"] / 2 > top and py - g["node_height"] / 2 < bottom)
                self.require(group, not overlap,
                             f"{tree_id} ({vname}): continuous focus panel at {(cx, cy)} overlaps {fid}")

    def load_scripted_definitions(self):
        # Keep trigger bodies for the scoped contracts and summarize effect calls.
        for category, index in (("scripted_triggers", self.triggers),
                                ("scripted_effects", self.effects)):
            for path in sorted((MOD / "common" / category).rglob("*.txt")):
                relative = path.relative_to(MOD).as_posix()
                for node in self.load(relative, cache=False):
                    if isinstance(node.value, list):
                        if category == "scripted_triggers":
                            index[node.key] = node.value
                        else:
                            index[node.key] = event_calls(node.value)
                            self.effect_bodies[node.key] = node.value

    def check_events(self):
        group = "events"
        expected = {f"{namespace}.{i}": relative
                    for relative, ranges in EVENT_RANGES.items()
                    for namespace, count in ranges.items()
                    for i in range(1, count + 1)}
        expected.update(dict.fromkeys(SUPER_EVENTS, SUPER_FILE))
        definitions = defaultdict(list)
        sources = []
        for path in sorted((MOD / "events").rglob("*.txt")):
            relative = path.relative_to(MOD).as_posix()
            for n in self.load(relative, cache=False):
                if n.key not in EVENT_TYPES or not isinstance(n.value, list):
                    continue
                eid = field(n.value, "id")
                if not isinstance(eid, str) or not EVENT_ID.fullmatch(eid):
                    if relative in EVENT_RANGES:
                        self.require(group, False, f"{relative}:{n.line}: missing or invalid event id")
                    continue
                definitions[eid].append((n.key, relative, n))
                sources.append((eid, relative, n))
                if relative in EVENT_RANGES or eid in expected:
                    self.event_definitions[eid] = (relative, n)
        for eid, relative in expected.items():
            actual = definitions[eid]
            self.require(group, len(actual) == 1 and actual[0][1] == relative,
                         f"{eid}: expected one definition in {relative}; found {[x[1] for x in actual]}")
        namespaces = {eid.rsplit(".", 1)[0] for eid in expected if eid not in SUPER_EVENTS}
        edges = defaultdict(set)
        roots = set()
        effect_cache = {}

        def add_calls(nodes, relative, origin=None):
            calls = event_calls(nodes)
            for effect in calls.effects & self.effects.keys():
                if effect not in effect_cache:
                    todo = [effect]
                    seen = set()
                    linked = set()
                    while todo:
                        name = todo.pop()
                        if name in seen:
                            continue
                        seen.add(name)
                        result = self.effects[name]
                        linked.update(result.events)
                        todo.extend((result.effects & self.effects.keys()) - seen)
                    effect_cache[effect] = linked
                calls.events.update(effect_cache[effect])
            for kind, eid, line in sorted(calls.events):
                target = definitions.get(eid, [])
                is_target = eid in self.event_definitions or eid in expected
                is_owned_source = origin in self.event_definitions or OWNED.search(Path(relative).stem)
                if (is_target or is_owned_source) and target and kind and kind != target[0][0]:
                    self.require(group, False, f"{relative}:{line}: {kind} calls {target[0][0]} {eid}")
                if not target and (eid in expected or eid.rsplit(".", 1)[0] in namespaces):
                    self.require(group, False, f"{relative}:{line}: undefined event {eid}")
                if target and (not kind or kind == target[0][0]):
                    (roots if origin is None else edges[origin]).add(eid)

        for eid, relative, node in sources:
            body = node.value
            add_calls(body, relative, eid)
            if (field(body, "is_triggered_only") != "yes" and
                    condition_options(block(body, "trigger"), {}, self.triggers)):
                roots.add(eid)

        for folder in ("national_focus", "decisions", "on_actions"):
            for path in sorted((MOD / "common" / folder).rglob("*.txt")):
                relative = path.relative_to(MOD).as_posix()
                if relative in FOCUS_FILES:
                    tree_id, _, _ = FOCUS_FILES[relative]
                    for fid in self.reachable_focuses[relative]:
                        focus = self.focus_trees[tree_id][fid]
                        for key in ("completion_reward", "select_effect", "cancel_effect"):
                            add_calls(block(focus, key), relative)
                else:
                    add_calls(self.load(relative, cache=False), relative)

        reached = set(roots)
        pending = list(roots)
        while pending:
            new = edges[pending.pop()] - reached
            reached.update(new)
            pending.extend(new)
        for eid in sorted(self.event_definitions.keys() - reached):
            self.require(group, False, f"{eid}: no reachable event source")

        for eid, (relative, node) in sorted(self.event_definitions.items()):
            body = node.value
            is_news = eid.startswith("jpn_news.") or eid in {"JMNF.6", "JMNF.7", "jpn_endgame.15"}
            self.require(group, not is_news or node.key == "news_event", f"{eid}: expected news_event")
            if node.key == "news_event":
                self.require(group, field(body, "major") == "yes", f"{eid}: expected major = yes")
            if eid in PROPOSALS or fields(body, "timeout_days"):
                self.require(group, fields(body, "timeout_days") == ["14"], f"{eid}: expected timeout_days = 14")
            if eid in SUPER_EVENTS:
                target_flag = "spflag_" + SUPER_EVENTS[eid]
                self.require(group, any(n.key == "set_country_flag" and n.value == target_flag
                                        for n in walk(body)), f"{eid}: missing {target_flag}")
            if field(body, "hidden") != "yes" and field(body, "hide_window") != "yes":
                for name in ("title", "desc"):
                    self.require(group, any(value for value in fields(body, name)),
                                 f"{eid}: missing or empty {name}")
                for option in blocks(body, "option"):
                    self.require(group, bool(field(option, "name")), f"{eid}: unnamed visible option")
            for n in walk(body):
                if n.key in {"title", "desc"}:
                    if isinstance(n.value, list):
                        self.loc(field(n.value, "text"), eid)
                    else:
                        self.loc(n.value, eid)
                if n.key == "option" and isinstance(n.value, list):
                    self.loc(field(n.value, "name"), eid)

    def check_guardrails(self):
        group = "guardrails"
        ids = self.focus_trees.get("japan", {})
        for fid in ("JPN_invade_paradise", "JPN_fate_of_japan", "JPN_island_union",
                    "JPN_shikoku_redevelopment_plan"):
            self.require(group, fid in ids, f"preserved focus missing: {fid}")

        state = self.parsed.get(self.state_533, [])
        history = block(block(state, "state"), "history")
        self.require(group, field(history, "owner") == "JPN", "state 533: initial owner must be JPN")

        jpn = self.parsed[JPN_HISTORY]
        subjects = {tag for tag in fields(jpn, "puppet") if isinstance(tag, str)}
        for body in blocks(jpn, "set_autonomy"):
            target, level = field(body, "target"), field(body, "autonomy_state")
            if isinstance(target, str) and isinstance(level, str) and level != "autonomy_free":
                subjects.add(target)
        for tag in sorted(SUBJECTS - subjects):
            self.require(group, False, f"{JPN_HISTORY}: {tag} must start as a JPN subject")
        strain = [var_value(body, "JPN_shiga_bubble_strain") for body in blocks(jpn, "set_variable")]
        self.require(group, "45" in strain, f"{JPN_HISTORY}: expected JPN_shiga_bubble_strain = 45")

        east_asia = [n.value for n in walk(self.parsed[EA_INIT])
                     if n.key == "JPN" and isinstance(n.value, list)
                     and field(n.value, "bsm_ea_create_sphere") == "yes"
                     and any(field(b, "global.bsm_ea_token_east_asia_league") == "bsm_ea_sphere"
                             for b in blocks(n.value, "set_variable"))]
        joined = {n.key for body in east_asia for n in walk(body)
                  if isinstance(n.value, list) and field(n.value, "bsm_ea_init_add_member") == "yes"}
        self.require(group, len(east_asia) == 1, f"{EA_INIT}: missing JPN East Asia League creation/token")
        for tag in sorted(SUBJECTS - joined):
            self.require(group, False, f"{EA_INIT}: {tag} missing from JPN East Asia League initialization")

        currency = [n.value for n in walk(self.parsed[CURRENCY]) if isinstance(n.value, list)
                    and any(var_value(b, "bsm_nc_id") == "4" for b in blocks(n.value, "set_variable"))]
        self.require(group, any({"JPN", "JSH"} <= {n.value for n in walk(block(c, "limit"))
                                                   if n.key == "tag" and isinstance(n.value, str)}
                                for c in currency), f"{CURRENCY}: JPY (id 4) must match JPN and JSH")

        for relative, key in ((NTS, "target"), (JAP_AUTONOMY, "original_tag")):
            refs = [n.value for n in walk(self.parsed[relative])
                    if n.key == key and isinstance(n.value, str)]
            self.require(group, "JPN" in refs and "JAP" not in refs,
                         f"{relative}: expected {key} = JPN with no {key} = JAP")

    def check_gui(self):
        group = "contracts"
        gui = self.parsed[DIET_GUI]
        scripted = block(self.parsed[DIET_SCRIPT], "scripted_gui")
        parent = "_bsm_jpn_imperial_diet_window"
        entry = "_bsm_jpn_subject_entry"
        tabs = {f"_bsm_jpn_diet_tab_{i}": i for i in (1, 2)}
        windows = blocks(block(gui, "guiTypes"), "containerWindowType")
        for name in (*tabs, parent, entry):
            matches = [win for win in windows if field(win, "name") == name]
            total = sum(n.key == "containerWindowType" and isinstance(n.value, list)
                        and field(n.value, "name") == name for n in walk(gui))
            self.require(group, len(matches) == total == 1,
                         f"{DIET_GUI}: {name} must occur once directly under guiTypes")
        for n in walk(gui):
            self.require(group, n.key.lower() != "listboxtype" and (n.key, n.value) != ("hidden", "yes"),
                         f"{DIET_GUI}:{n.line}: forbidden {n.key}")
        for name, index in tabs.items():
            assignments = [n.value for n in scripted if isinstance(n.value, list)
                           and field(n.value, "window_name") == name]
            config = next(iter(assignments), [])
            self.require(group, len(assignments) == 1 and field(config, "parent_window_name") == parent,
                         f"{DIET_SCRIPT}: {name} needs its own scripted GUI attached to {parent}")
            ai = block(config, "ai_enabled")
            self.require(group, len(ai) == 1 and field(ai, "always") == "no",
                         f"{DIET_SCRIPT}: {name} needs ai_enabled = {{ always = no }}")
            visible = block(config, "visible")
            checks = blocks(visible, "check_variable")
            self.require(group, any(var_value(b, "JPN_diet_window_open") == "1" for b in checks)
                         and any(var_value(b, "JPN_diet_tab") == str(index) for b in checks),
                         f"{DIET_SCRIPT}: {name} visibility must require window open and tab {index}")
            if index == 2:
                ledger = block(block(config, "dynamic_lists"), "jpn_subject_ledger_grid")
                self.require(group, field(ledger, "country_scope_entry_container") == entry,
                             f"{DIET_SCRIPT}: subject grid must use {entry}")
        tab2 = next((win for win in windows if field(win, "name") == "_bsm_jpn_diet_tab_2"), [])
        scroll = next((n.value for n in walk(tab2) if n.key == "containerWindowType"
                       and isinstance(n.value, list) and field(n.value, "name") == "jpn_diet_subject_scroll"), [])
        grid = next((b for b in blocks(scroll, "gridboxType")
                     if field(b, "name") == "jpn_subject_ledger_grid"), [])
        self.require(group, field(scroll, "verticalScrollbar") == "right_vertical_slider"
                     and field(grid, "add_horizontal") == "no" and field(grid, "format") == "UPPER_LEFT",
                     f"{DIET_GUI}: subject ledger requires gridboxType, UPPER_LEFT and right_vertical_slider")
        title = next((n.value for n in walk(gui) if n.key == "instantTextboxType"
                      and isinstance(n.value, list) and field(n.value, "name") == "jpn_diet_title"), [])
        title_font = field(title, "font")
        self.require(group, isinstance(title_font, str) and "hoi_24header" in title_font,
                     f"{DIET_GUI}: Diet title requires hoi_24header")
        banners = self.parsed["common/decisions/categories/JPN_scenario_categories.txt"]
        banner = block(banners, "JPN_diet_shiga_category")
        self.require(group, field(banner, "scripted_gui") == "bsm_jpn_diet_decision_banner"
                     and bool(block(scripted, "bsm_jpn_diet_decision_banner")),
                     f"{DIET_SCRIPT}: missing JPN_diet_shiga_category banner binding")

    def check_script_contracts(self, owned):
        group = "contracts"
        try:
            effect_names = {item["name"] for item in json.loads(
                (ROOT / "documents/01_effects/effects.json").read_text())}
            trigger_names = {item["name"] for item in json.loads(
                (ROOT / "documents/04_triggers/triggers.json").read_text())}
        except (OSError, ValueError, KeyError) as error:
            self.require(group, False, f"cannot read effect/trigger dictionaries: {error}")
            effect_names, trigger_names = set(), set()
        effect_only = (effect_names | self.effects.keys() | VARIABLE_EFFECTS) - (
            trigger_names | self.triggers.keys())

        def visit(nodes, relative, scope=None, guarded=False, trigger=False, hot=False,
                  trigger_chain=frozenset(), effect_root=False):
            is_txt = relative.endswith(".txt")
            for i, n in enumerate(nodes):
                value = n.value
                where = f"{relative}:{n.line}"
                if is_txt and n.op in {"<=", ">="}:
                    self.require(group, False,
                                 f"{where}: invalid operator {n.op!r}; use compare = less_than_or_equals or greater_than_or_equals")
                if n.key == "NAND":
                    self.require(group, False, f"{where}: invalid trigger NAND; use NOT = {{ AND = {{ ... }} }}")
                if is_txt and (PARAM_MACRO.search(n.key)
                               or (isinstance(value, str) and PARAM_MACRO.search(value))):
                    self.require(group, False,
                                 f"{where}: parameterized $param$ macro syntax is unsupported in HOI4")
                if (is_txt and not trigger and not effect_root
                        and isinstance(value, list) and n.key in self.effects):
                    self.require(group, False,
                                 f"{where}: scripted effect {n.key} only accepts = yes")
                if (n.key in VARIABLE_EFFECTS and isinstance(value, list)
                        and any(part.key == "value" and isinstance(part.value, list) for part in value)):
                    self.require(group, False,
                                 f"{where}: {n.key} nested value = {{ ... }} math block is unsupported")
                self.require(group, n.key not in VANILLA_IDEOLOGIES
                             and (not isinstance(value, str) or value not in VANILLA_IDEOLOGIES),
                             f"{where}: vanilla ideology key {n.key} = {value}"
                             if isinstance(value, str) else f"{where}: vanilla ideology key {n.key}")
                if trigger and hot and n.key == "any_state":
                    self.require(group, False, f"{where}: any_state in a monthly/decision trigger")
                if hot and n.key == "every_country" and isinstance(value, list):
                    self.require(group, bool(block(value, "limit")), f"{where}: unguarded every_country")
                if trigger and n.key in effect_only:
                    self.require(group, False, f"{where}: {n.key} effect in a trigger")
                if trigger and n.key == "has_country_flag" and value == "UTP_jpn_accord_signed":
                    self.require(group, scope == "UTP", f"{where}: check UTP_jpn_accord_signed in UTP scope")
                if isinstance(value, str):
                    if trigger and value == "yes" and n.key in self.triggers and n.key not in trigger_chain:
                        visit(self.triggers[n.key], f"{relative} -> {n.key}", scope, guarded, True, hot,
                              trigger_chain | {n.key})
                    if hot and not trigger and value == "yes" and n.key in self.effect_bodies and n.key not in trigger_chain:
                        visit(self.effect_bodies[n.key], f"{relative} -> {n.key}", scope, guarded, False, True,
                              trigger_chain | {n.key})
                    if n.key in VARIABLE_EFFECTS:
                        if harvest_variable(value):
                            self.require(group, guarded, f"{where}: Harvest variable access has no rule guard")
                    continue

                if n.key in {"clamp_variable", "clamp_temp_variable"}:
                    self.require(group, isinstance(field(value, "var"), str) and bool(field(value, "var")),
                                 f"{where}: {n.key} requires var =")
                if n.key == "set_country_flag" and (fields(value, "days") or fields(value, "hours")):
                    self.require(group, isinstance(field(value, "flag"), str) and bool(field(value, "flag")),
                                 f"{where}: timed set_country_flag requires flag =")
                if n.key in VARIABLE_EFFECTS | {"check_variable"} and any(
                        harvest_variable(part.key) or harvest_variable(part.value) for part in value):
                    self.require(group, guarded, f"{where}: Harvest variable access has no rule guard")
                if n.key == "add_to_variable":
                    amount = var_value(value, "Cultural_Degree")
                    if amount is not None:
                        numeric = number(amount)
                        self.require(group, numeric.is_finite() and -1 <= numeric <= 1,
                                     f"{where}: Cultural_Degree delta outside [-1.0, 1.0]: {amount}")
                        clamped = any(field(b, "var") == "Cultural_Degree"
                                      and number(field(b, "min")) == -1 and number(field(b, "max")) == 1
                                      for b in blocks(nodes[i + 1:], "clamp_variable"))
                        self.require(group, clamped, f"{where}: Cultural_Degree needs a following [-1, 1] clamp")

                child_scope = scope
                if tag_scope(n.key):
                    child_scope = n.key
                elif n.key in {"FROM", "PREV", "ROOT", "THIS"} and n.key != "THIS":
                    child_scope = None
                elif (n.key.endswith("_scope") or n.key.startswith(
                        ("event_target:", "var:", "any_", "every_", "random_"))
                        or n.key.isdecimal()):
                    child_scope = None
                child_guard = guarded or (n.key in {"if", "else_if"}
                                          and guarantees_harvest(block(value, "limit")))
                child_trigger = trigger or n.key in TRIGGER_FIELDS
                child_hot = hot or n.key.startswith("on_monthly")
                if n.key in EVENT_TYPES:
                    explicit = {x.value for x in block(value, "trigger")
                                if x.key in {"tag", "original_tag"} and isinstance(x.value, str)}
                    if len(explicit) == 1:
                        child_scope = next(iter(explicit))
                visit(value, relative, child_scope, child_guard, child_trigger, child_hot, trigger_chain)

        for relative in owned:
            if relative in LEGACY_UNUSED:
                continue
            nodes = self.parsed[relative]
            visit(nodes, relative, "JPN" if relative == JPN_HISTORY else None,
                  trigger="/scripted_triggers/" in relative, hot="/decisions/" in relative,
                  effect_root=relative.startswith("common/scripted_effects/"))
            if relative in NO_LITERAL_FILES:
                for n in walk(nodes):
                    if n.key in {"title", "desc", "name", "text", "buttonText", "pdx_tooltip",
                                 "localization_key", "localisation_key", "custom_effect_tooltip",
                                 "custom_trigger_tooltip"} and isinstance(n.value, str):
                        if NON_ASCII.search(n.value):
                            self.require(group, False,
                                         f"{relative}:{n.line}: hardcoded non-ASCII literal in {n.key}: {n.value!r}")
        for eid in SUPER_EVENTS.keys() & self.event_definitions.keys():
            relative, node = self.event_definitions[eid]
            visit([node], relative)
        monthly_file = "common/on_actions/_bsm_jpn_on_actions.txt"
        monthly = block(block(self.parsed[monthly_file], "on_actions"), "on_monthly")
        self.require(group, bool(monthly), f"{monthly_file}: missing on_monthly JPN gate")
        for effect in blocks(monthly, "effect"):
            for node in effect:
                self.require(group, node.key == "if" and isinstance(node.value, list)
                             and field(block(node.value, "limit"), "original_tag") == "JPN",
                             f"{monthly_file}:{node.line}: monthly effect requires original_tag = JPN gate")

    def collect_localisation(self, owned):
        explicit = {"custom_effect_tooltip", "custom_trigger_tooltip", "custom_override_tooltip",
                    "custom_cost_text", "custom_cost_trigger_tooltip", "text", "desc", "title", "tooltip",
                    "localization_key", "localisation_key", "buttonText", "textTooltip", "instantText"}
        for relative in owned:
            if relative in LEGACY_UNUSED:
                continue
            parts = Path(relative).parts
            category = parts[1]
            nodes = self.parsed[relative]
            for n in walk(nodes):
                if n.key in explicit:
                    self.loc(n.value, relative)
                if n.key == "set_party_name" and isinstance(n.value, list):
                    for key in ("name", "long_name"):
                        self.loc(field(n.value, key), relative)
                if n.key == "set_cosmetic_tag" and isinstance(n.value, str):
                    self.loc(n.value, relative)
                    self.loc(n.value + "_DEF", relative)
                    self.loc(n.value + "_ADJ", relative)
            if category == "decisions":
                definitions = nodes if "categories" in parts else [
                    child for cat in nodes if isinstance(cat.value, list)
                    for child in cat.value if child.key != "icon"
                ]
                for node in definitions:
                    if isinstance(node.value, list):
                        self.names_and_desc(node.key, relative, node.value)
            if category == "ideas":
                for n in idea_definitions(nodes):
                    self.names_and_desc(n.key, relative, n.value)
            if category == "characters":
                for character in block(nodes, "characters"):
                    if isinstance(character.value, list):
                        self.loc(field(character.value, "name", character.key), relative)
                        for advisor in blocks(character.value, "advisor"):
                            self.loc(field(advisor, "name", field(advisor, "idea_token")), relative)
            if category == "autonomous_states":
                for autonomy in blocks(nodes, "autonomy_state"):
                    self.loc(field(autonomy, "id"), relative)
            if category == "dynamic_modifiers":
                for modifier in nodes:
                    if isinstance(modifier.value, list):
                        self.names_and_desc(modifier.key, relative, modifier.value)
            if category == "game_rules":
                for rule in nodes:
                    if isinstance(rule.value, list):
                        self.loc(field(rule.value, "name", rule.key), relative)
                        for option in blocks(rule.value, "option"):
                            option_id = field(option, "name")
                            if isinstance(option_id, str):
                                self.loc(field(option, "text", f"RULE_OPTION_{option_id}"), relative)
                                self.loc(field(option, "desc", f"RULE_OPTION_{option_id}_DESC"), relative)
        for suffix in SUPER_EVENTS.values():
            for ending in ("", "_REMARK", "_QUOTE"):
                key = f"sp_event_{suffix}{ending}"
                self.loc(key, SUPER_FILE)
        for tag in ("JPN", "JSH"):
            for ending in ("", "_DEF", "_ADJ"):
                self.loc(tag + ending, "starting country name")

    def check_localisation(self):
        problems = []
        definitions = defaultdict(list)
        relevant_keys = set(self.loc_keys)
        files = []
        for path in sorted((MOD / "localisation/japanese").rglob("*.yml")):
            relative = path.relative_to(MOD).as_posix()
            owned = bool(OWNED.search(path.stem))
            try:
                raw = path.read_bytes()
                lines = raw.decode("utf-8-sig").splitlines()
            except (OSError, UnicodeError) as error:
                problems.append(f"{relative}: cannot read UTF-8 localisation: {error}")
                continue
            files.append((relative, owned, raw, lines))
            if owned:
                relevant_keys.update(match[1] for line in lines if (match := LOC_KEY.match(line)))
        for relative, owned, raw, lines in files:
            header = next((line.strip() for line in lines
                           if line.strip() and not line.lstrip().startswith("#")), "")
            rows = []
            for index, line in enumerate(lines, 1):
                candidate = LOC_KEY.match(line)
                if not candidate or candidate[1] == "l_japanese":
                    continue
                key = candidate[1]
                relevant = key in relevant_keys or LOC_PREFIX.match(key)
                if relevant:
                    rows.append((index, line, key))
            if owned or rows:
                if not raw.startswith(b"\xef\xbb\xbf") or raw.startswith(b"\xef\xbb\xbf" * 2):
                    problems.append(f"{relative}: requires one UTF-8 BOM")
                if header != "l_japanese:":
                    problems.append(f"{relative}: expected l_japanese: header")
            if owned:
                row_numbers = {index for index, _, _ in rows}
                for index, line in enumerate(lines, 1):
                    if (line.strip() and not line.lstrip().startswith("#")
                            and line.strip() != "l_japanese:" and index not in row_numbers):
                        problems.append(f"{relative}:{index}: malformed localisation row")
            for index, line, key in rows:
                row = LOC_ROW.fullmatch(line)
                location = f"{relative}:{index}"
                definitions[key].append(location)
                if not row:
                    problems.append(f"{location}: malformed localisation for {key}")
                elif BAD_FORMAT.search(row[2]):
                    problems.append(f"{location}: invalid variable format for {key}")
                if row and not row[2].strip() and key in self.loc_keys:
                    problems.append(f"{location}: empty localisation for {key}")
        for key, locations in sorted(definitions.items()):
            if len(locations) > 1:
                problems.append(f"duplicate Japanese key {key}: {', '.join(locations)}")
        vanilla_keys = set(VANILLA_LOC_KEYS)
        if self.game_dir:
            for path in sorted((self.game_dir / "localisation/japanese").rglob("*.yml")):
                try:
                    for line in path.read_text(encoding="utf-8-sig").splitlines():
                        if (m := LOC_KEY.match(line)) and m[1] != "l_japanese":
                            vanilla_keys.add(m[1])
                except (OSError, UnicodeError):
                    pass
        missing = sorted(key for key in self.loc_keys
                         if not definitions[key] and key not in vanilla_keys)
        for key in missing:
            sources = sorted(self.loc_keys[key])
            problems.append(f"missing Japanese key {key} ({', '.join(sources)})")
        return problems, len(missing)

    def check_assets(self, owned):
        group = "assets"
        self.require(group, not (MOD / "gfx/interface/goals/bsm_jpn").exists(),
                     "forbidden procedural directory gfx/interface/goals/bsm_jpn still exists")
        requests = defaultdict(set)
        focus_icons = {}
        for relative, (tree_id, _icon_tag, _) in FOCUS_FILES.items():
            for fid, body in self.focus_trees.get(tree_id, {}).items():
                icons = []
                for n in body:
                    if n.key == "icon" and isinstance(n.value, str):
                        icons.append(n.value)
                    elif n.key == "icon" and isinstance(n.value, list):
                        icons.extend(value for value in fields(n.value, "value") if isinstance(value, str))
                self.require(group, bool(icons), f"{fid}: missing focus icon")
                for icon in icons:
                    self.require(group, not icon.startswith(("GFX_goal_bsm_jpn_", "GFX_goal_bsm_jsh_")),
                                 f"{fid}: forbidden procedural focus sprite {icon}")
                    self.require(group, focus_icons.get(icon, fid) == fid,
                                 f"{fid}: focus sprite {icon} reused by {focus_icons.get(icon)}")
                    focus_icons[icon] = fid
                    requests[icon].add(relative)
                    requests[icon + "_shine"].add(relative)

        for relative in owned:
            if relative in LEGACY_UNUSED:
                continue
            nodes = self.parsed[relative]
            if relative.startswith("common/ideas/"):
                for idea in idea_definitions(nodes):
                    picture = field(idea.value, "picture")
                    if isinstance(picture, str):
                        sprite = picture if picture.startswith("GFX_") else f"GFX_idea_{picture}"
                        requests[sprite].add(f"{relative}:{idea.line} ({idea.key})")
            if relative.startswith(("common/characters/", "history/countries/")):
                for n in walk(nodes):
                    if isinstance(n.value, str) and n.key in {"large", "small", "portrait", "picture"}:
                        requests[n.value].add(f"{relative}:{n.line}")
                for character in block(nodes, "characters"):
                    if isinstance(character.value, list) and blocks(character.value, "country_leader"):
                        civilian = block(block(character.value, "portraits"), "civilian")
                        self.require(group, isinstance(field(civilian, "large"), str)
                                     and bool(field(civilian, "large")),
                                     f"{relative}:{character.line}: {character.key} has no civilian large portrait")
        for eid, (_, n) in self.event_definitions.items():
            for picture in fields(n.value, "picture"):
                if isinstance(picture, str):
                    requests[picture].add(eid)
        super_gui = self.parsed["interface/BSM_super.gui"]
        super_script = self.parsed["common/scripted_guis/super_events.txt"]
        for suffix in SUPER_EVENTS.values():
            sprite = f"GFX_sp_event_{suffix}"
            image = f"Super_Event_Image_{suffix}"
            users = [n.value for n in walk(super_gui) if isinstance(n.value, list)
                     and field(n.value, "name") == image and field(n.value, "spriteType") == sprite]
            self.require(group, len(users) == 1, f"Super Event {suffix}: missing GUI image binding to {sprite}")
            flag = f"spflag_{suffix}"
            visibility = [n.value for n in walk(super_script)
                          if n.key == image + "_visible" and isinstance(n.value, list)]
            self.require(group, len(visibility) == 1
                         and field(visibility[0], "has_country_flag") == flag,
                         f"Super Event {suffix}: missing GUI visibility binding to {flag}")
            requests[sprite].add("interface/BSM_super.gui")

        sprites = self.sprite_index(requests)
        for name, sources in sorted(requests.items()):
            where = ", ".join(sorted(sources))
            if name.startswith("gfx/"):
                if self.game_dir is None and VANILLA_IDEA_TEX.match(name):
                    continue
                self.require(group, self.texture_exists(name), f"{where}: missing portrait texture {name}")
                continue
            matches = sprites.get(name, [])
            if not matches:
                if self.game_dir is None and name.startswith(VANILLA_SPRITE_PREFIXES):
                    continue
                suffix = " (vanilla assets unavailable; supply --game-dir)" if self.game_dir is None else ""
                self.require(group, False, f"{where}: missing sprite {name}{suffix}")
                continue
            textures = {sprite_texture(sprite) for _, sprite in matches}
            if name.startswith("GFX_bsm_jpn_art_"):
                self.require(group, len(matches) == 1,
                             f"{name}: expected unique art registration, found {[p for p, _ in matches]}")
            elif not (name in focus_icons or name.removesuffix("_shine") in focus_icons):
                self.require(group, len(matches) == 1 or len(textures) == 1,
                             f"{name}: duplicate or conflicting sprite definitions in {[p for p, _ in matches]}")
            for relative, sprite in matches:
                texture = sprite_texture(sprite)
                norm_tex = texture.replace("\\", "/") if isinstance(texture, str) else ""
                if self.game_dir is None and (VANILLA_EVENT_TEX.match(norm_tex) or VANILLA_IDEA_TEX.match(norm_tex)):
                    continue
                self.require(group, self.texture_exists(texture),
                             f"{relative}: {name} has missing texture {texture!r}")

        textures = defaultdict(list)
        for icon, fid in sorted(focus_icons.items()):
            base = sprites.get(icon, [])
            shine = sprites.get(icon + "_shine", [])
            base_texs = {sprite_texture(s) for _, s in base if isinstance(sprite_texture(s), str) and self.texture_exists(sprite_texture(s))}
            shine_texs = {sprite_texture(s) for _, s in shine if isinstance(sprite_texture(s), str) and self.texture_exists(sprite_texture(s))}
            self.require(group, bool(base_texs & shine_texs),
                         f"{fid}: {icon} / {icon}_shine lacks matching on-disk texture")
            valid_anim = any(
                bool(blocks(s, "animation"))
                and all(field(a, "animationmaskfile") in base_texs
                        and self.texture_exists(field(a, "animationtexturefile"))
                        for a in blocks(s, "animation"))
                for _, s in shine
            )
            self.require(group, valid_anim, f"{fid}: {icon}_shine has no valid animation or mask")
            if base_texs:
                textures[sorted(base_texs)[0]].append(fid)
        for texture, ids in sorted(textures.items()):
            self.require(group, len(ids) == 1, f"{texture}: shared focus icon for {', '.join(ids)}")
        for name in sorted(sprites):
            self.require(group, not name.startswith(("GFX_goal_bsm_jpn_", "GFX_goal_bsm_jsh_")),
                         f"{name}: forbidden legacy procedural focus sprite")

    def sprite_index(self, requests):
        index = defaultdict(list)
        mod_paths = {p.relative_to(MOD).as_posix(): p for p in (MOD / "interface").rglob("*.gfx")}
        roots = [(MOD, mod_paths)]
        if self.game_dir:
            vanilla = {p.relative_to(self.game_dir).as_posix(): p
                       for p in (self.game_dir / "interface").rglob("*.gfx")}
            roots.append((self.game_dir, {k: p for k, p in vanilla.items() if k not in mod_paths}))
        sprite_name = re.compile(r'\bname\s*=\s*"?([^\s"#{}]+)', re.I)
        for root, paths in roots:
            for relative, path in sorted(paths.items()):
                try:
                    source = path.read_text(encoding="utf-8-sig")
                    if not any(name in requests or name.startswith(("GFX_goal_bsm_jpn_", "GFX_goal_bsm_jsh_"))
                               for name in sprite_name.findall(source)):
                        continue
                    nodes = self.load(relative) if root == MOD else parse(source)
                except (OSError, ValueError, UnicodeError, RecursionError):
                    continue
                for n in walk(nodes):
                    if isinstance(n.value, list) and n.key.lower().endswith("spritetype"):
                        name = field(n.value, "name")
                        if isinstance(name, str):
                            index[name].append((relative, n.value))
        # Mod declarations take precedence over vanilla sprite names.
        for name, matches in index.items():
            if any(relative in mod_paths for relative, _ in matches):
                index[name] = [(relative, node) for relative, node in matches if relative in mod_paths]
        return index

    def texture_exists(self, texture):
        if not isinstance(texture, str):
            return False
        key = Path(texture.replace("\\", "/"))
        return not key.is_absolute() and ".." not in key.parts and any(
            (root / key).is_file() and (root / key).stat().st_size > 0
            for root in (MOD, self.game_dir) if root is not None
        )


VARIABLE_EFFECTS = {
    "set_variable", "set_temp_variable", "add_to_variable", "add_to_temp_variable",
    "subtract_from_variable", "subtract_from_temp_variable", "multiply_variable",
    "multiply_temp_variable", "divide_variable", "divide_temp_variable",
    "modulo_variable", "modulo_temp_variable", "clamp_variable", "clamp_temp_variable",
    "round_variable", "round_temp_variable", "clear_variable",
}


def var_value(nodes, name):
    direct = field(nodes, name)
    if direct is not None:
        return direct
    return field(nodes, "value") if field(nodes, "var") == name else None


def sprite_texture(nodes):
    return next((n.value for n in nodes if n.key.lower() == "texturefile"
                 and isinstance(n.value, str)), None)


def focus_tga(texture):
    path = Path(texture)
    if path.parent.as_posix() != "gfx/interface/goals/bsm_jpn" or path.suffix.lower() != ".tga":
        return False
    try:
        with (MOD / path).open("rb") as stream:
            header = stream.read(18)
    except OSError:
        return False
    if len(header) != 18 or header[2] not in (2, 10):
        return False
    width, height, bits_per_pixel, descriptor = unpack_from("<HHBB", header, 12)
    return (width, height, bits_per_pixel) == (96, 88, 32) and descriptor & 0x0F == 8


def harvest_variable(value):
    return isinstance(value, str) and bool(re.search(r"(?:^|[.:])bsm_harvest_", value, re.I))


def guarantees_harvest(nodes):
    for n in nodes:
        if not isinstance(n.value, list):
            continue
        if (n.key == "has_game_rule" and field(n.value, "rule") == "bsm_harvest_system_rule"
                and field(n.value, "option") == "BSM_HARVEST_ENABLED"):
            return True
        if n.key in {"AND", "hidden_trigger", "custom_trigger_tooltip"} and guarantees_harvest(n.value):
            return True
        if n.key == "OR" and n.value and all(guarantees_harvest([child]) for child in n.value):
            return True
    return False


def idea_definitions(nodes):
    for ideas in blocks(nodes, "ideas"):
        for category in ideas:
            if category.key != "hidden_ideas" and isinstance(category.value, list):
                yield from (idea for idea in category.value if isinstance(idea.value, list))


@dataclass
class Calls:
    events: set[tuple[str, str, int]]
    effects: set[str]


def event_calls(nodes):
    calls = Calls(set(), set())
    for n in nodes:
        if n.key in TRIGGER_FIELDS:
            continue
        if n.key in EVENT_TYPES:
            eid = field(n.value, "id") if isinstance(n.value, list) else n.value
            if isinstance(eid, str) and EVENT_ID.fullmatch(eid):
                calls.events.add((n.key, eid, n.line))
            continue
        if isinstance(n.value, list):
            if n.key in {"events", "random_events"}:
                for child in n.value:
                    eid = child.value if child.op else child.key
                    if isinstance(eid, str) and EVENT_ID.fullmatch(eid):
                        calls.events.add(("", eid, child.line))
            gate = block(n.value, "trigger" if n.key == "option" else "limit")
            if gate and not condition_options(gate, {}, {}):
                continue
            nested = event_calls(n.value)
            calls.events.update(nested.events)
            calls.effects.update(nested.effects)
            calls.effects.add(n.key)
        elif n.value == "yes":
            calls.effects.add(n.key)
    return calls


EMPTY = (frozenset(), frozenset())


def combine_conditions(parts):
    results = {EMPTY}
    for options in parts:
        results = {(a | c, b | d) for (a, b), (c, d) in product(results, options)
                   if not (a | c) & (b | d)}
    return results


def condition_options(nodes, focuses, triggers, peaceful=False, chain=frozenset()):
    """Return alternative positive and negative focus requirements for a trigger."""
    def evaluate(n, invert=False):
        value = n.value

        def truth(result):
            return {EMPTY} if result != invert else set()

        if n.key == "always" and isinstance(value, str):
            return truth(value == "yes")
        if n.key == "has_completed_focus" and isinstance(value, str) and focuses:
            if value not in focuses:
                return truth(False)
            required = frozenset({value})
            return {(frozenset(), required) if invert else (required, frozenset())}
        if peaceful and isinstance(value, str):
            if n.key in WAR_TRIGGERS:
                return truth(value == "no")
            if n.key == "has_global_flag" and value.startswith("bsm_fe_"):
                return truth(False)
            if n.key == "date":
                date = value.split(".")
                if len(date) == 3 and all(piece.isdecimal() for piece in date):
                    ending = (1956, 1, 1)
                    target = tuple(map(int, date))
                    return truth({"<": ending < target, "<=": ending <= target,
                                  ">": ending > target, ">=": ending >= target,
                                  "=": ending == target, "!=": ending != target}.get(n.op, False))
        if isinstance(value, list) and n.key == "count_triggers":
            try:
                amount = integer(field(value, "amount"))
            except ValueError:
                return set()
            children = [child for child in value if child.key != "amount"]
            count = len(children) - amount + 1 if invert else amount
            if count <= 0:
                return {EMPTY}
            return set().union(*(combine_conditions(evaluate(c, invert) for c in selection)
                                 for selection in combinations(children, count)))
        if isinstance(value, list) and (n.key in LOGICAL or tag_scope(n.key)
                                        or n.key in {"ROOT", "THIS", "FROM", "PREV"}):
            negate = invert ^ (n.key in {"NOT", "NOR", "NAND"})
            use_any = (n.key in {"OR", "NOR"}) ^ negate
            options = [evaluate(c, negate) for c in value if c.key not in {"tooltip", "text"}]
            return set().union(*options) if use_any else combine_conditions(options)
        if n.key in triggers and n.key not in chain and (isinstance(value, list) or value in {"yes", "no"}):
            body = triggers[n.key]
            if (value == "no") ^ invert:
                body = [Entry("NOT", "=", body, n.line)]
            return condition_options(body, focuses, triggers, peaceful, chain | {n.key})
        # Other runtime predicates are treated as potentially satisfiable.
        return {EMPTY}

    return combine_conditions(evaluate(n) for n in nodes)


def focus_routes(focuses, prereqs, excluded, triggers, peaceful=False):
    """Find compatible completion histories using AND across prerequisite blocks and OR within."""
    routes = defaultdict(set)
    rules = {}
    for fid, body in focuses.items():
        allow = block(body, "allow_branch")
        gate = block(body, "available")
        bypass = block(body, "bypass")
        eligible = condition_options(gate, focuses, triggers, peaceful)
        if bypass:
            eligible |= condition_options(bypass, focuses, triggers, peaceful)
        rules[fid] = combine_conditions((condition_options(allow, focuses, triggers, peaceful), eligible))

    changed = True
    while changed:
        changed = False
        for fid, alternatives in rules.items():
            for required, forbidden in alternatives:
                groups = [*prereqs[fid], *(frozenset({ref}) for ref in required)]
                choices = [set().union(*(routes.get(ref, set()) for ref in group)) for group in groups]
                for selection in product(*choices):
                    history = frozenset().union(*selection)
                    if fid in history or forbidden & history:
                        continue
                    route = history | {fid}
                    if any(excluded[tag] & route for tag in route):
                        continue
                    if any(previous <= route for previous in routes[fid]):
                        continue
                    routes[fid] = {previous for previous in routes[fid] if not route < previous}
                    routes[fid].add(route)
                    changed = True
    return routes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", type=Path, help="HOI4 installation containing interface/ and gfx/")
    parser.add_argument("--wait-for-localisation", type=int, default=0, metavar="SECONDS",
                        help="poll Japanese localisation every 5s while it has violations")
    args = parser.parse_args()
    if args.wait_for_localisation < 0:
        parser.error("--wait-for-localisation must be non-negative")
    defaults = [
        Path.home() / "Library/Application Support/Steam/steamapps/common/Hearts of Iron IV",
        Path.home() / ".local/share/Steam/steamapps/common/Hearts of Iron IV",
        Path.home() / ".steam/steam/steamapps/common/Hearts of Iron IV",
    ]
    game_dir = args.game_dir or next((path for path in defaults if (path / "interface").is_dir()), None)
    if game_dir and not all((game_dir / name).is_dir() for name in ("gfx", "interface")):
        parser.error(f"{game_dir} must contain interface/ and gfx/")

    audit = Verification(game_dir)
    owned = audit.check_syntax()
    audit.load_scripted_definitions()
    audit.check_focuses()
    audit.check_events()
    audit.check_guardrails()
    audit.check_gui()
    audit.check_script_contracts(owned)
    audit.check_assets(owned)
    audit.collect_localisation(owned)
    labels = {
        "syntax": "JPN/JSH script syntax and brace balance",
        "focus": "focus counts, geometry, prerequisites and peaceful 1956 route",
        "events": "event definitions, reachability, dispatch type and proposal timeouts",
        "assets": "sprites, textures, portraits and 1:1 focus shines",
        "contracts": "script and Diet GUI contracts",
        "guardrails": "cross-country and startup guardrails",
    }
    for group, label in labels.items():
        issues = list(dict.fromkeys(audit.errors[group]))
        status = f"FAIL ({len(issues)})" if issues else "PASS"
        print(f"{status} {label}", flush=True)
        for issue in issues:
            print(f"  {issue}")

    deadline = time.monotonic() + args.wait_for_localisation
    loc_problems, missing = audit.check_localisation()
    if loc_problems and args.wait_for_localisation:
        print(f"WAIT Japanese localisation (Track B1): {missing} missing keys; "
              f"rechecking for up to {args.wait_for_localisation}s", flush=True)
        while loc_problems and (remaining := deadline - time.monotonic()) > 0:
            time.sleep(min(5, remaining))
            loc_problems, missing = audit.check_localisation()
    if loc_problems:
        print(f"FAIL ({len(loc_problems)}) Japanese localisation: {missing} missing of "
              f"{len(audit.loc_keys)} required keys (Track B1)")
        for problem in loc_problems:
            print(f"  {problem}")
    else:
        print(f"PASS Japanese localisation: {len(audit.loc_keys)} required keys")
    return int(bool(loc_problems or any(audit.errors.values())))


if __name__ == "__main__":
    raise SystemExit(main())
