#!/usr/bin/env python3
"""Static Swiss scenario contracts. Run with python3 tools/verify_switzerland.py."""
import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
import re

from collections import defaultdict
from verify_london_scenario import LOC, bare, parse, positive_conditions, scalar, values, walk
from verify_scenario_focus_layout import boxes_too_close, resolve

MOD = Path(__file__).resolve().parents[1] / "bakasekai"

# Original weekly costs, grouped by value. Round each diplomatic focus up
# separately when halving it. The three newer branches keep their own pace.
DIPLOMATIC_WEEKS = {
    1: "last_day retaliation",
    2: "world_war",
    3: "breakdown",
    5: "swiss_hakuai passive dispatch contact",
    6: ("hurt no_harm no_defence maximum visitor sacred_empire pontiff crusade "
        "future_war someday cagliostro print_goat duce expedition lend_lease"),
    7: "peace faith reaffirm",
    8: "no_diplomacy minimum",
    9: "no_knowledge",
    10: ("swiss_forever swiss_kaikaku no_reason human love crusade_prep perpetual "
         "economic_control goat_rearmament austrian_union old_league triple_union "
         "italian_union neighbor_pressure europe end_neutrality debate"),
    11: "no_madness mystery_research",
    12: "no_instinct",
    13: "garbled",
    20: "italian_control",
}


def read(path):
    return path.read_text(encoding="utf-8-sig")


def scripts(directory):
    entries = []
    for path in sorted((MOD / directory).glob("bsm_swi*.txt")):
        body = parse(read(path))
        for entry in walk(body):
            # In this mod NOR scopes to Norway. In particular it drops state scope.
            assert entry.key != "NOR", f"{path}: use NOT with OR for negation"
            if isinstance(entry.value, str):
                assert not re.fullmatch(r"\$\w+\$", entry.value), (
                    f"{path}: unsupported scripted-effect argument {entry.value}")
        entries.extend(body)
    return entries


def unique(pairs):
    result = {}
    for key, value in pairs:
        assert key and key not in result, f"Missing or duplicate ID: {key}"
        result[key] = value
    return result


def values_flat(entries, key):
    return [entry for block in values(entries, key) for entry in block]


def verify_branches(focuses, prerequisites, exclusions):
    original = unique((name if name.startswith("swiss_") else "SWI_bsm_" + name, cost)
                      for cost, names in DIPLOMATIC_WEEKS.items() for name in names.split())
    branches = {"swiss_forever": set(original)}
    for key, prefix, count in [("industry", "ind", 12), ("civic", "civ", 12), ("academy", "acad", 10)]:
        root = "SWI_bsm_" + key
        members = {k for k in focuses if k == root or k.startswith("SWI_bsm_" + prefix + "_")}
        assert len(members) == count, f"{root}: expected {count}, found {len(members)}"
        branches[root] = members
    assert {k for k, groups in prerequisites.items() if not groups} == branches.keys(), "Wrong focus roots"
    assert len(focuses) == 85 and set.union(*branches.values()) == focuses.keys(), "Unexpected focus IDs"
    for root, members in branches.items():
        for k in members:
            refs = set().union(*prerequisites[k], exclusions[k])
            refs.update(e.value for e in walk(focuses[k])
                        if e.key in ("has_completed_focus", "complete_national_focus"))
            assert refs <= members, f"{k}: cross-branch references {refs - members}"
            cost, = values(focuses[k], "cost")
            assert int(cost) > 0, f"{k}: invalid cost {cost}"
            if k in original:
                expected = (original[k] + 1) // 2
                assert int(cost) == expected, f"{k}: expected cost {expected}, got {cost}"
        if root != "swiss_forever":
            # Count both ends of the single civic choice. Symmetry is checked below.
            assert sum(len(exclusions[k]) for k in members) == (2 if root == "SWI_bsm_civic" else 0), root
    return branches


def verify_tree():
    tree, = values(scripts("common/national_focus"), "focus_tree")
    assert scalar(tree, "id") == "swiss_tree"
    assert "SWI" in values(walk(scalar(tree, "country")), "tag")
    focuses = unique((scalar(f, "id"), f) for f in values(tree, "focus"))
    layout = {k: {"x": int(scalar(f, "x")), "y": int(scalar(f, "y")),
                  "rel": scalar(f, "relative_position_id")} for k, f in focuses.items()}
    xy = {k: resolve(layout, k) for k in focuses}
    for a, b in combinations(xy, 2):
        assert not boxes_too_close(xy[a], xy[b]), f"Overlap: {a}, {b}"
    prerequisites = {}
    exclusions = {}
    for key, f in focuses.items():
        assert scalar(f, "completion_reward"), f"Missing reward: {key}"
        prerequisites[key] = [set(values(p, "focus")) for p in values(f, "prerequisite")]
        exclusions[key] = set(values(values_flat(f, "mutually_exclusive"), "focus"))
    branches = verify_branches(focuses, prerequisites, exclusions)

    # Each prerequisite block is OR. Multiple blocks are AND. Forward-only
    # edges also rule out cycles. Branch at exclusions, not at optional rewards.
    routes = {frozenset()}
    for key in sorted(focuses, key=lambda k: xy[k][1]):
        groups, rivals = prerequisites[key], exclusions[key]
        for group in groups:
            assert group and group <= focuses.keys(), (key, group)
            assert all(xy[p][1] < xy[key][1] for p in group), f"Back edge at {key}"
        assert key not in rivals and all(key in exclusions.get(r, ()) for r in rivals), key
        extended = {r | {key} for r in routes if not r & rivals and all(g & r for g in groups)}
        assert extended, f"No compatible prerequisites: {key}"
        if rivals:
            routes |= extended
        else:
            routes = {r for r in routes if r | {key} not in extended} | extended
    routes = {r for r in routes if not any(r < other for other in routes)}
    projections = {root: {r & members for r in routes} for root, members in branches.items()}
    diplomacy = projections["swiss_forever"]
    assert len(diplomacy) == 7 and sum("swiss_hakuai" in r for r in diplomacy) == 4
    assert sum("swiss_kaikaku" in r for r in diplomacy) == 3
    civic = projections["SWI_bsm_civic"]
    assert len(civic) == 2 and all(len(r) == 11 for r in civic), "Both civic choices must rejoin"
    assert all(len(projections[k]) == 1 for k in ("SWI_bsm_industry", "SWI_bsm_academy"))
    assert len(routes) == 14, "Expected all seven diplomatic routes with both civic choices"
    assert prerequisites["SWI_bsm_reaffirm"] == [{"SWI_bsm_faith", "SWI_bsm_visitor"}]
    assert prerequisites["SWI_bsm_europe"] == [
        {"SWI_bsm_goat_rearmament", "SWI_bsm_triple_union", "SWI_bsm_neighbor_pressure"}]
    end = scalar(focuses["SWI_bsm_end_neutrality"], "completion_reward")
    assert float(scalar(end, "add_war_support")) == 0.70
    print(f"PASS swiss_tree: {len(focuses)} focuses, 4 independent roots, (4 + 3) x 2 routes, "
          "51 diplomatic costs, layout, OR joins, rewards")
    return focuses, routes


def verify_mercenaries(decisions, ideas):
    hire = decisions["SWI_bsm_hire_mercenaries"]
    effect = list(walk(scalar(hire, "complete_effect")))
    amount = int(scalar(effect, "add_manpower"))
    total = "global.SWI_bsm_mercenary_total"
    increment = scalar(values_flat(effect, "add_to_variable"), total)
    threshold, = [e for e in values_flat(effect, "check_variable") if e.key == total]
    population = 0
    for path in (MOD / "history/states").glob("*.txt"):
        text = re.sub(r"#.*", "", read(path))
        if re.search(r"\bowner\s*=\s*SWI\b", text):
            population += int(re.search(r"\bmanpower\s*=\s*(\d+)", text)[1])
    assert float(increment) * 10000 == amount
    assert threshold.op == ">" and float(threshold.value) * 10000 == population, (
        f"Mercenary population gate must exceed {population / 10000} ten-thousands")
    assert 163 * amount <= population < 164 * amount, population
    assert scalar(values_flat(effect, "NOT"), "has_global_flag") == scalar(
        effect, "set_global_flag") == "SWI_bsm_census_audited"
    charges = values(effect, "add_timed_idea")
    assert {scalar(c, "idea") for c in charges} == set(values(walk(scalar(hire, "available")), "has_idea"))
    assert all(scalar(c, "days") == "90" for c in charges)
    modifiers = [scalar(ideas[scalar(c, "idea")], "modifier") for c in charges]
    assert all(scalar(m, "civilian_factory_use") == "1" for m in modifiers)
    assert {float(scalar(m, "consumer_goods_factor")) for m in modifiers} == {0.25, 0.50}
    print(f"PASS mercenaries: {population:,} inhabitants, contract 164, 90-day payments")


def field(nodes, key):
    return bare(scalar(nodes, key))


def blocks(nodes, key):
    return [v for v in values(nodes, key) if isinstance(v, list)]


def sprite_texture(nodes):
    return next((bare(n.value) for n in nodes if n.key.lower() == "texturefile"), None)


class SwissSprites:
    def __init__(self, game_dir):
        self.game_dir = game_dir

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
                    if not any(name in requests
                               for name in sprite_name.findall(source)):
                        continue
                    nodes = parse(source)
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

def verify_icons(focuses, ideas, decisions, categories, game_dir):
    # Check the actual mod / game sprite resolution, including the focus shine.
    # The two original focus paintings and their spirits keep their own IDs.
    refs = {key: scalar(body, "icon") for table in (focuses, decisions, categories)
            for key, body in table.items()}
    refs.update((key, "GFX_idea_" + scalar(body, "picture")) for key, body in ideas.items())
    assert refs["swiss_forever"] == "GFX_goals_swi_1" and refs["swiss_hakuai"] == "GFX_goals_swi_2"
    assert refs["swi_chosa"] == "GFX_idea_swi_1" and refs["swi_hakuai"] == "GFX_idea_swi_2"
    assert len(refs) == len(set(refs.values())) == 144
    names = set(refs.values()) | {refs[k] + "_shine" for k in focuses}
    audit = SwissSprites(game_dir)
    sprites = audit.sprite_index(names)
    missing = names - sprites.keys()
    if game_dir:
        assert not missing, f"Unknown Swiss sprites: {sorted(missing)}"
    textures = {}
    for name in names - missing:
        paths = {sprite_texture(s) for _, s in sprites[name]}
        assert len(paths) == 1 and None not in paths, (name, paths)
        path, = paths
        if game_dir or path.endswith(".png"):
            assert audit.texture_exists(path), (name, path)
        textures[name] = path
    for key in focuses:
        base = refs[key]
        shine = base + "_shine"
        if base in missing or shine in missing:
            continue
        assert textures[base] == textures[shine], key
        for _, sprite in sprites[shine]:
            layers = blocks(sprite, "animation")
            assert layers and all(field(a, "animationmaskfile") == textures[base] for a in layers), key
            if game_dir:
                assert all(audit.texture_exists(field(a, "animationtexturefile")) for a in layers), key
    for table in (focuses, ideas, decisions, categories):
        paths = [textures[refs[k]] for k in table if refs[k] in textures]
        assert len(set(paths)) == len(paths), f"Duplicate Swiss texture in {next(iter(table))}"
    if not game_dir:
        print(f"SKIP full icon check: {len(missing)} unresolved sprite IDs, supply --game-dir")
    else:
        print(f"PASS {len(refs)} distinct Swiss icon references, {len(focuses)} matching focus shines")


def verify(game_dir=None):
    categories = unique((e.key, e.value) for e in scripts("common/decisions/categories"))
    groups = scripts("common/decisions")
    assert {e.key for e in groups if e.value} == categories.keys()
    decisions = unique((d.key, d.value) for group in groups for d in group.value)
    ideas = unique((i.key, i.value) for i in values_flat(
        values_flat(scripts("common/ideas"), "ideas"), "country"))
    verify_mercenaries(decisions, ideas)
    focuses, routes = verify_tree()
    verify_icons(focuses, ideas, decisions, categories, game_dir)
    event_file = scripts("events")
    events = unique((scalar(e, "id"), e) for e in values(event_file, "country_event"))
    namespaces = set(values(event_file, "add_namespace"))
    assert all(k.split(".")[0] in namespaces and values(e, "option") for k, e in events.items())
    # Letting a diplomatic request time out must not surrender a country.
    for event in ["swi_mystery.4", "swi_mystery.5", "swi_mystery.6", "swi_mystery.7",
                  "bsm_swi_unions.3", "bsm_swi_unions.6"]:
        first = scalar(events[event], "option")
        assert scalar(first, "name") == event + ".b" and not values(first, "trigger"), event
    scripts_by_id = unique((e.key, e.value) for kind in ["scripted_effects", "scripted_triggers"]
                           for e in scripts("common/" + kind))
    required = set()
    for focus in focuses.values():
        required.update(scalar(b, "name") for b in values(walk(focus), "add_tech_bonus"))
    for table in [focuses, categories, decisions, ideas]:
        for key in table:
            required.update((key, key + "_desc"))
    for event in events.values():
        required.add(scalar(event, "title"))
        required.update(scalar(d, "text") if isinstance(d, list) else d for d in values(event, "desc"))
        required.update(scalar(o, "name") for o in values(event, "option"))
    roots = focuses | categories | decisions | {"on_actions": scripts("common/on_actions")}
    callers = roots | events | scripts_by_id
    links = {key: set() for key in callers}
    timed_flags = {}
    for key, body in callers.items():
        for e in walk(body):
            v = e.value
            if e.key == "set_country_flag" and isinstance(v, list) and values(v, "days"):
                flag = scalar(v, "flag")
                assert flag and scalar(v, "value") == "1", (key, flag)
                timed_flags[flag] = int(scalar(v, "days"))
            if e.key == "country_event":
                target = scalar(v, "id") if isinstance(v, list) else v
                assert target in events, (key, target)
                links[key].add(target)
            if e.key.startswith("SWI_bsm_") and (v in ("yes", "no") or isinstance(v, list)):
                assert e.key in scripts_by_id, (key, e.key)
                links[key].add(e.key)
            if not isinstance(v, str):
                continue
            if e.key in ("has_completed_focus", "complete_national_focus"):
                assert v in focuses, (key, v)
            if e.key in ("idea", "add_idea", "remove_idea", "add_ideas", "remove_ideas", "has_idea"):
                if v.startswith(("SWI_bsm_", "swi_")):
                    assert v in ideas, (key, v)
            if e.key in ("custom_effect_tooltip", "tooltip"):
                required.add(bare(v))
            if e.key == "set_cosmetic_tag" and "_bsm_" in v:
                required.update((v, v + "_DEF", v + "_ADJ"))
    for flag, days in [("SWI_bsm_italian_consent", 365), ("SWI_bsm_mercenary_recent_customer", 365),
                       ("SWI_bsm_mercenary_fair_open", 120)]:
        assert timed_flags.get(flag) == days, flag
    reached = set(roots)
    while more := set().union(*(links[k] for k in reached)) - reached:
        reached |= more
    assert events.keys() <= reached, f"Unreachable events: {events.keys() - reached}"
    flags = {scalar(v, "flag") if isinstance(v, list) else v for key in reached
             for v in values(walk(callers[key]), "set_country_flag")}
    needed = {v for f in focuses.values() for v in values(
        positive_conditions(scalar(f, "available", [])), "has_country_flag")}
    assert needed <= flags, f"Unproduced focus gate flags: {needed - flags}"
    for key, gate in [("cantons", "hurt"), ("referendums", "debate"),
                      ("mystery_institute", "mystery_research")]:
        visible = scalar(categories["SWI_bsm_" + key], "visible")
        assert "SWI_bsm_" + gate in values(positive_conditions(visible), "has_completed_focus"), (
            f"Missing focus gate: {key} requires {gate}")
    for key in ["SWI_bsm_hire_mercenaries", "SWI_bsm_mercenary_fair"]:
        visible = scalar(decisions[key], "visible")
        assert "SWI_bsm_no_instinct" in values(values_flat(walk(visible), "NOT"), "has_completed_focus")
    for group in groups:
        for d in group.value:
            conditions = [c for body in [categories[group.key], d.value]
                          for k in ["visible", "available"] for c in scalar(body, k, [])]
            gates = set(values(positive_conditions(conditions), "has_completed_focus"))
            assert any(gates <= r for r in routes), f"Incompatible decision gates: {d.key}"
    jp = MOD / "localisation/japanese"
    for path in [*jp.glob("bsm_swi*.yml"), jp / "bakasekai/swi_l_japanese.yml"]:
        assert path.read_bytes().startswith(b"\xef\xbb\xbfl_japanese:"), path
        required.update(LOC.findall(read(path)))
    counts = Counter(k for p in jp.rglob("*.yml") for k in LOC.findall(read(p)))
    bad = {k: counts[k] for k in required if counts[k] != 1}
    assert not bad, f"Missing or duplicate Japanese keys: {bad}"
    print(f"PASS {len(events)} events, {len(ideas)} ideas, {len(categories)} categories, "
          f"{len(decisions)} decisions, {len(required)} Japanese keys")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", type=Path, help="HOI4 installation for base game icon checks")
    args = parser.parse_args()
    locations = ("Library/Application Support/Steam", ".local/share/Steam", ".steam/steam")
    installs = (Path.home() / path / "steamapps/common/Hearts of Iron IV" for path in locations)
    game_dir = args.game_dir or next((path for path in installs if (path / "interface").is_dir()), None)
    if game_dir and not all((game_dir / name).is_dir() for name in ("gfx", "interface")):
        parser.error(f"{game_dir} must contain interface/ and gfx/")
    verify(game_dir)
