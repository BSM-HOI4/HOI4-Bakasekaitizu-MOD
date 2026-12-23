"""Static checks for the 1936 Moresnet tree. Run with python3 tools/verify_moresnet.py."""
from collections import Counter
from itertools import combinations, permutations, product
from pathlib import Path
import re

from verify_london_scenario import LOC, bare, parse, scalar, values, walk
from verify_scenario_focus_layout import boxes_too_close, resolve

MOD = Path(__file__).resolve().parents[1] / "bakasekai"


def read(path):
    return parse((MOD / path).read_text(encoding="utf-8-sig"))


def by_id(nodes, key):
    rows = values(nodes, key)
    table = {scalar(row, "id"): row for row in rows}
    assert len(table) == len(rows) and None not in table
    return table


def references(nodes, key):
    return {n.value for n in walk(nodes) if n.key == key and isinstance(n.value, str)}


def layout(tree, focuses):
    shared = {}
    for path in (MOD / "common/national_focus").glob("hre_*.txt"):
        shared.update(by_id(read(path), "shared_focus"))
    imported = set(values(tree, "shared_focus"))
    assert len(imported) == 8 and imported <= shared.keys()
    while True:
        more = {k for k, v in shared.items() if references(v, "focus") & imported}
        if more <= imported:
            break
        imported |= more
    combined = dict(focuses)
    combined.update({k: shared[k] for k in imported})
    coords = {k: dict(x=int(scalar(v, "x", 0)), y=int(scalar(v, "y", 0)),
                      rel=scalar(v, "relative_position_id")) for k, v in combined.items()}
    for k in focuses:
        pos = resolve(coords, k)
        for other in combined:
            if k != other:
                assert not boxes_too_close(pos, resolve(coords, other)), (k, other, pos)
        for req in values(focuses[k], "prerequisite"):
            for parent in values(req, "focus"):
                assert resolve(coords, parent)[1] < pos[1], (k, parent)
    print(f"PASS placement of {len(focuses)} focuses against {len(imported)} shared focuses")


def routes(focuses, decisions, category):
    pairs = set()
    for k, body in focuses.items():
        for other in references(scalar(body, "mutually_exclusive", []), "focus"):
            assert k in references(scalar(focuses[other], "mutually_exclusive"), "focus")
            pairs.add(tuple(sorted((k, other))))
    assert len(pairs) == 4
    gate = scalar(focuses["NMR_ceremony"], "available")
    assert references(gate, "has_country_flag") == {"NMR_round"}
    count = 0
    for order in permutations(decisions, 2):
        flags = set(values(scalar(focuses["NMR_sleeve"], "completion_reward"), "set_country_flag"))
        for key in order:
            body = decisions[key]
            assert scalar(body, "fire_only_once") == "yes" and scalar(body, "cost") == "15"
            for node in (body, category):
                assert flags & set(values(scalar(scalar(node, "visible"), "OR"), "has_country_flag"))
            assert "NMR_round" not in flags
            effect = scalar(body, "complete_effect")
            first = scalar(effect, "if")
            branch = first if scalar(scalar(first, "limit"), "has_country_flag") in flags else scalar(effect, "else")
            flags.difference_update(values(branch, "clr_country_flag"))
            flags.update(values(branch, "set_country_flag"))
        assert flags == {"NMR_round"}
        for excluded in product(*sorted(pairs)):
            done = set()
            for k in sorted(focuses, key=lambda key: int(scalar(focuses[key], "y"))):
                if k in excluded:
                    continue
                if k == "NMR_ceremony":
                    assert "NMR_sleeve" in done
                for req in values(focuses[k], "prerequisite"):
                    assert done.intersection(values(req, "focus")), (excluded, k)
                done.add(k)
            assert "NMR_atlas" in done and len(done) == 38
            count += 1
    print(f"PASS {count} combinations of bureau decisions and focus branches")


def main():
    tree = scalar(read("common/national_focus/bsm_moresnet.txt"), "focus_tree")
    focuses = by_id(tree, "focus")
    events = read("events/bsm_moresnet.txt")
    event_ids = by_id(events, "country_event")
    chars = scalar(read("common/characters/NMR.txt"), "characters")
    traits = scalar(read("common/country_leader/bsm_nmr_traits.txt"), "leader_traits")
    history = read("history/countries/NMR - Neutral Moresnet.txt")
    ideas = scalar(scalar(read("common/ideas/bsm_moresnet.txt"), "ideas"), "country")
    decisions = {n.key: n.value for n in scalar(read("common/decisions/bsm_moresnet.txt"), "NMR_bureau")}
    category = scalar(read("common/decisions/categories/bsm_moresnet.txt"), "NMR_bureau")
    assert (len(focuses), len(event_ids), len(chars), len(ideas), len(decisions)) == (42, 19, 9, 8, 4)
    assert set(values(history, "recruit_character")) == {n.key for n in chars}
    assert references(chars, "has_completed_focus") <= focuses.keys()
    assert {t.key for node in walk(chars + events) if node.key == "traits" for t in node.value} == {n.key for n in traits}
    assert references(tree, "add_ideas") == {n.key for n in ideas}
    calls = [scalar(n.value, "id") for n in walk(tree + events) if n.key == "country_event" and not scalar(n.value, "title")]
    assert set(calls) == set(event_ids)
    for key, tag in [("NMR_west", "BLX"), ("NMR_east", "DEU")]:
        branch = scalar(scalar(focuses[key], "completion_reward"), "if")
        assert scalar(scalar(branch, "limit"), "country_exists") == tag
        assert scalar(scalar(scalar(branch, "limit"), "NOT"), "has_war_with") == tag
        assert scalar(scalar(scalar(branch, tag), "country_event"), "id") == "nmr.9"
    yes, no = values(event_ids["nmr.9"], "option")
    assert references(yes, "relation") == {"non_aggression_pact"} and not references(no, "relation")
    assert references(yes, "id") == {"nmr.10"} and references(no, "id") == {"nmr.11"}
    for route, number, who in [("ballot", 14, "peter_kofferschlager"), ("clerk", 15, "wilhelm_kyll")]:
        event = f"nmr.{number}"
        assert references(scalar(focuses["NMR_" + route], "completion_reward"), "id") == {event}
        change, keep = values(event_ids[event], "option")
        promote = scalar(change, "add_country_leader_role")
        assert scalar(promote, "character") == "NMR_" + who
        assert scalar(promote, "promote_leader") == "yes" and not references(keep, "character")
        assert scalar(scalar(promote, "country_leader"), "ideology") == "urban_civicism"
    sprites = scalar(read("interface/bsm_moresnet.gfx"), "spriteTypes")
    paths = {bare(scalar(n.value, "name")): bare(scalar(n.value, "texturefile")) for n in sprites}
    for number in (16, 18, 19):
        path = MOD / paths[scalar(event_ids[f"nmr.{number}"], "picture")]
        assert path.read_bytes()[16:24] == bytes.fromhex("000000d2000000b0"), path
    advisor = scalar(chars, "NMR_pierre_amidieu_du_clos")
    portrait = MOD / bare(next(iter(references(advisor, "small"))))
    assert portrait.read_bytes()[16:24] == bytes.fromhex("0000004100000043")
    print("PASS 2 leadership choices, 3 historical event photos and Longwy advisor photo")
    required = {"NMR_focus", "NMR_good_post"} | {t.key for t in traits}
    for k in [*focuses, *decisions, "NMR_bureau", *(n.key for n in chars + ideas)]:
        required.update([k, k + "_desc"])
    for key in ("title", "desc", "name", "tooltip", "custom_effect_tooltip"):
        required.update(references(tree + events + sum(decisions.values(), []), key))
    loc = Counter()
    for path in (MOD / "localisation/japanese").rglob("*.yml"):
        loc.update(LOC.findall(path.read_text(encoding="utf-8-sig", errors="replace")))
    problems = {k: loc[k] for k in required if loc[k] != 1}
    assert not problems, problems
    print(f"PASS 9 characters, 19 events, diplomatic replies, 8 spirits, {len(required)} Japanese keys")
    layout(tree, focuses)
    routes(focuses, decisions, category)


if __name__ == "__main__":
    main()
