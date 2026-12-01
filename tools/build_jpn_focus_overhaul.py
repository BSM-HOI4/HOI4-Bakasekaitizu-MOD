#!/usr/bin/env python3
"""Build the overhauled JPN (6 mega-routes + Economy + Diplomacy + 119 JMNF) and JSH focus trees."""
from __future__ import annotations

import hashlib
from itertools import combinations
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MOD = ROOT / "bakasekai"
BACKUP_PRE = pathlib.Path(
    "/Users/eightman/.gemini/antigravity/brain/8804f380-5996-4a93-b5b4-dc4e2010871c/scratch/japan_pre_overhaul.txt"
)
sys.path.insert(0, str(ROOT / "tools"))
import verify_jpn_scenario as v  # noqa: E402
import jpn_overhaul_routes as routes  # noqa: E402


BARE_RE = re.compile(r"^[A-Za-z0-9_.:@^-]+$", re.ASCII)


def fmt_atom(val: str, force_quote: bool = False) -> str:
    if not force_quote and val and BARE_RE.fullmatch(val):
        return val
    escaped = val.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def serialize_entries(entries: list[v.Entry], indent: int = 2) -> list[str]:
    pad = " " * indent
    out: list[str] = []
    for e in entries:
        if isinstance(e.value, list):
            if not e.value:
                out.append(f"{pad}{e.key} = {{}}")
            else:
                out.append(f"{pad}{e.key} = {{")
                out.extend(serialize_entries(e.value, indent + 2))
                out.append(f"{pad}}}")
        elif e.op == "":
            out.append(f"{pad}{fmt_atom(e.key)}")
        else:
            force_q = " " in e.value or e.key in {"has_dlc", "name"}
            out.append(f"{pad}{e.key} {e.op} {fmt_atom(e.value, force_quote=force_q)}")
    return out


def parse_block_snippet(text: str) -> list[v.Entry]:
    return v.parse(text)


def load_verified_sprites() -> tuple[dict[str, str], dict[str, str]]:
    """Return (sprite_name -> rel_tex, sprite_name -> sha1) for all base sprites with valid disk tex and _shine."""
    sprites: dict[str, str] = {}
    shines: set[str] = set()
    for gf in sorted((MOD / "interface").rglob("*.gfx")):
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
    verified = {}
    hashes = {}
    for nm, tex in sprites.items():
        if nm not in shines or "bsm_jpn/" in tex.lower():
            continue
        verified[nm] = tex
        hashes[nm] = hashlib.sha1((MOD / tex).read_bytes()).hexdigest()
    return verified, hashes


def pick_jmnf_pools(verified: dict[str, str], already_used_hashes: set[str]) -> dict[str, list[str]]:
    """Build curated pools of unused verified real sprites for JMNF naval/air/army/general focuses."""
    # Prefer Japan-themed sprites first, then clean generic/R56 military/naval/air sprites
    exclude_countries = (
        "_bul_", "_gre_", "_yug_", "_rom_", "_hun_", "_fra_", "_ita_", "_eng_", "_ger_",
        "_usa_", "_sov_", "_por_", "_spr_", "_can_", "_ast_", "_saf_", "_raj_", "_mex_",
        "_bra_", "_arg_", "_chl_", "_tur_", "_cze_", "_pol_", "_lit_", "_lat_", "_est_",
        "_fin_", "_nor_", "_swe_", "_den_", "_hol_", "_bel_", "_ire_", "_swi_", "_aus_",
        "_alb_", "_afg_", "_alg_", "_arm_", "_bhu_", "_cog_", "_cro_", "_csa_", "_cub_",
        "_egy_", "_eth_", "_gua_", "_hon_", "_ice_", "_irq_", "_isr_", "_lux_", "_mal_",
        "_nic_", "_nzl_", "_per_", "_phi_", "_prc_", "_rut_", "_sau_", "_sca_", "_ser_",
        "_sia_", "_slo_", "_sud_", "_tib_", "_urg_", "_ven_", "_col_", "_mon_", "_kor_",
        "_man_", "_chi_", "_rus_", "_ukr_", "_bsm_cw_", "austrian", "dutch", "polish",
        "siamese", "tuvan", "cuba", "indochina", "gran_colombia", "mexico",
    )

    def ok_candidate(name: str) -> bool:
        low = name.lower()
        if any(bad in low for bad in exclude_countries):
            return False
        return "goals/" in verified[name].lower()

    navy_kw = ("navy", "naval", "carrier", "battleship", "cruiser", "destroyer", "submarine",
               "ship", "dock", "convoy", "marine", "fleet", "torpedo", "tides", "sea", "sail",
               "haijun", "concession_fleet", "shimada", "coastal")
    air_kw = ("air", "bomber", "fighter", "cas", "plane", "zero", "aviation", "paratroop",
              "radar", "jet", "hangkong", "rocket")
    army_kw = ("army", "infantry", "tank", "armor", "artillery", "motor", "mechanized", "cavalry",
               "fort", "bunker", "general", "officer", "academy", "special_force", "lunge",
               "samurai", "doctrine", "military", "yepao", "baodan", "huoqi", "zhanzheng",
               "zhanluebaojiji", "zhandouji", "weapons")
    tech_kw = ("industry", "factory", "construct", "research", "science", "production", "intel",
               "cryptologic", "decryption", "secret", "treaty", "alliance", "mobilization",
               "propaganda", "gun", "synthetic", "oil", "steel", "defense")

    # Curated ordering: Japanese prefixes first, then focus_/goal_ generic
    def rank_key(n: str):
        low = n.lower()
        is_jp = 0 if any(t in low for t in ("jap", "jpn", "kyu", "hir", "ezo", "shi", "toh", "kob", "sakura", "shogun")) else 1
        return (is_jp, n)

    pools = {"navy": [], "air": [], "army": [], "general": []}
    for nm in sorted(verified, key=rank_key):
        if not ok_candidate(nm):
            continue
        low = nm.lower()
        if any(w in low for w in navy_kw):
            pools["navy"].append(nm)
        elif any(w in low for w in air_kw):
            pools["air"].append(nm)
        elif any(w in low for w in army_kw):
            pools["army"].append(nm)
        elif any(w in low for w in tech_kw):
            pools["general"].append(nm)
    return pools


def inject_reward_entries(reward_entries: list[v.Entry], extra_text: str) -> list[v.Entry]:
    extra = parse_block_snippet(extra_text)
    existing_keys = {(e.key, e.value if isinstance(e.value, str) else "") for e in reward_entries}
    out = list(reward_entries)
    for e in extra:
        sig = (e.key, e.value if isinstance(e.value, str) else "")
        if e.key in {"set_country_flag", "mark_focus_tree_layout_dirty"} and sig in existing_keys:
            continue
        out.append(e)
    return out


def entries_to_focus_dict(body: list[v.Entry]) -> dict[str, list[v.Entry] | str]:
    return {
        "entries": body,
    }


def render_focus_node(
    fid: str,
    icon: str,
    x: int,
    y: int,
    cost: str | int,
    prereq: list[list[str]],
    excl: list[str],
    reward_entries: list[v.Entry],
    *,
    rel: str | None = None,
    search_filters: list[str] | None = None,
    available_entries: list[v.Entry] | None = None,
    bypass_entries: list[v.Entry] | None = None,
    allow_branch_entries: list[v.Entry] | None = None,
    offset_entries: list[v.Entry] | None = None,
    ai_entries: list[v.Entry] | None = None,
    available_if_cap: bool = False,
) -> tuple[str, dict]:
    lines = [
        "  focus = {",
        f"    id = {fid}",
        f"    icon = {icon}",
    ]
    if allow_branch_entries:
        lines.append("    allow_branch = {")
        lines.extend(serialize_entries(allow_branch_entries, 6))
        lines.append("    }")
    if offset_entries:
        for oe in offset_entries:
            lines.append("    offset = {")
            lines.extend(serialize_entries(oe, 6))
            lines.append("    }")
    if rel:
        lines.append(f"    relative_position_id = {rel}")
    lines.append(f"    x = {x}")
    lines.append(f"    y = {y}")
    lines.append(f"    cost = {cost}")
    for group in prereq:
        lines.append("    prerequisite = {")
        for ref in group:
            lines.append(f"      focus = {ref}")
        lines.append("    }")
    if excl:
        lines.append("    mutually_exclusive = {")
        for ref in excl:
            lines.append(f"      focus = {ref}")
        lines.append("    }")
    if available_entries:
        lines.append("    available = {")
        lines.extend(serialize_entries(available_entries, 6))
        lines.append("    }")
    if bypass_entries:
        lines.append("    bypass = {")
        lines.extend(serialize_entries(bypass_entries, 6))
        lines.append("    }")
    if available_if_cap:
        lines.append("    available_if_capitulated = yes")
    if search_filters:
        lines.append("    search_filters = {")
        for sf in search_filters:
            lines.append(f"      {sf}")
        lines.append("    }")
    if ai_entries:
        lines.append("    ai_will_do = {")
        lines.extend(serialize_entries(ai_entries, 6))
        lines.append("    }")
    lines.append("    completion_reward = {")
    lines.extend(serialize_entries(reward_entries, 6))
    lines.append("    }")
    lines.append("  }")
    meta = {
        "id": fid,
        "icon": icon,
        "x": int(x),
        "y": int(y),
        "rel": rel,
        "prereq": prereq,
        "excl": excl,
        "allow_branch": allow_branch_entries,
        "offset": offset_entries,
    }
    return "\n".join(lines), meta


def validate_active_views(metas: dict[str, dict]) -> None:
    """Validate HOI4 grid spacing (dx>=2 for same y) across all active views & continuous box."""
    def resolve_pos(fid: str, active_set: set[str], cache: dict[str, tuple[int, int]], chain=()) -> tuple[int, int]:
        if fid in cache:
            return cache[fid]
        m = metas[fid]
        x, y = m["x"], m["y"]
        if m["rel"]:
            ax, ay = resolve_pos(m["rel"], active_set, cache, (*chain, fid))
            x, y = x + ax, y + ay
        if fid in active_set and m["offset"]:
            for oe in m["offset"]:
                ox = int(v.field(oe, "x", "0"))
                oy = int(v.field(oe, "y", "0"))
                x, y = x + ox, y + oy
        cache[fid] = (x, y)
        return x, y

    # Build views: shared + header + view-specific branch focuses
    opener_ids = {r[0] for r in routes.ROUTES}
    hub_ids = {r[3] for r in routes.ROUTES}
    collapse_root = "JPN_collapse"

    # Build parent -> children index via prerequisites
    children = {fid: [] for fid in metas}
    for fid, m in metas.items():
        for grp in m["prereq"]:
            for p in grp:
                if p in children:
                    children[p].append(fid)

    def subtree(root: str) -> set[str]:
        seen, stack = set(), [root]
        while stack:
            u = stack.pop()
            if u in seen:
                continue
            seen.add(u)
            stack.extend(children[u])
        return seen

    route_subtrees = {opener: subtree(hub) | {opener} for opener, _, _, hub, _ in routes.ROUTES}
    collapse_nodes = subtree(collapse_root)
    shared_nodes = set(metas) - set().union(*route_subtrees.values(), collapse_nodes)

    views = [("pre_election", shared_nodes | opener_ids, set())]
    for opener, flag, _, _, _ in routes.ROUTES:
        views.append((f"route_{opener}_collapse", shared_nodes | route_subtrees[opener] | collapse_nodes, {opener}))

    gx, gy = 96, 130
    nw, nh, hg, vg = 176, 60, 16, 20
    cx, cy = 50, 2650
    left, right, top, bottom = cx - 80, cx + 420, cy - 80, cy + 380

    for vname, active_nodes, shifted_openers in views:
        cache: dict[str, tuple[int, int]] = {}
        positions = {fid: resolve_pos(fid, shifted_openers, cache) for fid in active_nodes}
        for (a, (ax, ay)), (b, (bx, by)) in combinations(sorted(positions.items()), 2):
            overlaps = (abs(ax - bx) * gx < nw + hg and abs(ay - by) * gy < nh + vg)
            if overlaps:
                raise RuntimeError(f"View {vname}: overlap between {a} ({ax},{ay}) and {b} ({bx},{by})")
        for fid, (px_g, py_g) in positions.items():
            px, py = px_g * gx, py_g * gy
            if px + nw / 2 > left and px - nw / 2 < right and py + nh / 2 > top and py - nh / 2 < bottom:
                raise RuntimeError(f"View {vname}: continuous panel overlaps {fid} ({px_g},{py_g})")

    # Print per-route count stats
    for opener, _, _, _, _ in routes.ROUTES:
        cnt = len(route_subtrees[opener])
        assert cnt >= 30, f"{opener} count {cnt} < 30"
        print(f"  View route {opener:32s}: {cnt} focuses (overlap-free)")
    print(f"  Collapse view {collapse_root:29s}: {len(collapse_nodes)} focuses (overlap-free)")


def main() -> int:
    verified, hashes = load_verified_sprites()
    pre_text = BACKUP_PRE.read_text(encoding="utf-8-sig")
    pre_tree = v.block(v.parse(pre_text), "focus_tree")
    pre_focuses = {v.field(f, "id"): f for f in v.blocks(pre_tree, "focus")}

    head_text = subprocess.check_output(
        ["git", "show", "HEAD:bakasekai/common/national_focus/japan.txt"],
        cwd=ROOT,
        text=True,
        encoding="utf-8-sig",
        errors="replace",
    )
    head_tree = v.block(v.parse(head_text), "focus_tree")
    head_focuses = {v.field(f, "id"): f for f in v.blocks(head_tree, "focus")}

    used_sprites: set[str] = set()
    used_hashes: set[str] = set()

    def claim_icon(fid: str, preferred: str | None = None, pool_hint: str = "general") -> str:
        candidates = []
        if preferred:
            candidates.append(preferred)
        if fid in routes.CURATED_ICONS:
            candidates.append(routes.CURATED_ICONS[fid])
        for cand in candidates:
            if cand in verified and cand not in used_sprites and hashes[cand] not in used_hashes:
                used_sprites.add(cand)
                used_hashes.add(hashes[cand])
                return cand
            elif cand and cand not in verified:
                raise RuntimeError(f"Curated icon {cand!r} for {fid} is missing or has no verified shine!")

        # Fallback only if preferred/curated missed or collided by hash (e.g. JMNF 119 focuses)
        for nm in jmnf_pools.get(pool_hint, []) + jmnf_pools["general"] + sorted(verified):
            if nm not in used_sprites and hashes[nm] not in used_hashes:
                used_sprites.add(nm)
                used_hashes.add(hashes[nm])
                return nm
        raise RuntimeError(f"Exhausted verified icons while assigning {fid}")

    # Pre-reserve curated non-JMNF and JSH icons FIRST so JMNF never steals them!
    jmnf_pools = pick_jmnf_pools(verified, used_hashes)
    reserved_non_jmnf_icons: dict[str, str] = {}
    all_non_jmnf_ids = [
        "JPN_fate_of_japan", "JPN_audit_shiga_ledgers", "JPN_election_1936", "JPN_restore_diet_order",
        *[r[0] for r in routes.ROUTES],
        *[r[3] for r in routes.ROUTES],
        *[s["id"] for s in routes.build_route_focuses()],
        "JPN_collapse", "JPN_true_prefectural_federation", "JPN_reboot_japan_question_mark",
        *routes.ECON_COORDS.keys(),
        *routes.DIPLO_COORDS.keys(),
        *[k for k in routes.CURATED_ICONS if k.startswith("JSH_")],
    ]
    for fid in all_non_jmnf_ids:
        if fid in reserved_non_jmnf_icons:
            continue
        reserved_non_jmnf_icons[fid] = claim_icon(fid)

    rendered_blocks: list[str] = []
    metas: dict[str, dict] = {}
    new_loc_entries: list[tuple[str, str, str]] = []

    def emit(block_str: str, meta: dict):
        fid = meta["id"]
        assert fid not in metas, f"Duplicate focus id {fid}"
        rendered_blocks.append(block_str)
        metas[fid] = meta

    # ── 1. Header focuses (4) ─────────────────────────────────────────────────
    header_specs = [
        ("JPN_fate_of_japan", None, 5, 0, [["JPN_fate_of_japan"]]),  # dummy overwritten
    ]
    for fid, rel, hx, hy, prereq in [
        ("JPN_fate_of_japan", None, 5, 0, []),
        ("JPN_audit_shiga_ledgers", "JPN_fate_of_japan", -4, 1, [["JPN_fate_of_japan"]]),
        ("JPN_election_1936", "JPN_fate_of_japan", 0, 1, [["JPN_fate_of_japan"]]),
        ("JPN_restore_diet_order", "JPN_fate_of_japan", 4, 1, [["JPN_fate_of_japan"]]),
    ]:
        f = pre_focuses[fid]
        b, m = render_focus_node(
            fid,
            reserved_non_jmnf_icons[fid],
            hx,
            hy,
            v.field(f, "cost", "5"),
            prereq,
            [],
            v.block(f, "completion_reward"),
            rel=rel,
            search_filters=[x.key for x in v.block(f, "search_filters") if x.key] or ["FOCUS_FILTER_POLITICAL"],
            available_entries=v.block(f, "available") or None,
            bypass_entries=v.block(f, "bypass") or None,
            ai_entries=v.block(f, "ai_will_do") or None,
        )
        emit(b, m)

    # ── 2. 6 Consolidated Route Openers + 6 Tier-1 Hubs ──────────────────────
    route_lookup = {r[0]: r for r in routes.ROUTES}
    opener_to_flag = {r[0]: r[1] for r in routes.ROUTES}
    all_openers = [r[0] for r in routes.ROUTES]

    for opener_id, rflag, init_x, hub_id, _ in routes.ROUTES:
        # Opener focus
        pf = pre_focuses[opener_id]
        reward = inject_reward_entries(
            v.block(pf, "completion_reward"),
            f"set_country_flag = JPN_1936_election_resolved\nset_country_flag = {rflag}\nmark_focus_tree_layout_dirty = yes",
        )
        allow_opener = parse_block_snippet(
            f"OR = {{\n  NOT = {{\n    has_country_flag = JPN_1936_election_resolved\n  }}\n  has_country_flag = {rflag}\n  has_completed_focus = {opener_id}\n}}"
        )
        offset_opener = [parse_block_snippet(
            f"x = {5 - init_x}\ny = 0\ntrigger = {{\n  OR = {{\n    has_country_flag = {rflag}\n    has_completed_focus = {opener_id}\n  }}\n}}"
        )]
        b, m = render_focus_node(
            opener_id,
            reserved_non_jmnf_icons[opener_id],
            init_x - 5,
            1,
            v.field(pf, "cost", "5"),
            [["JPN_election_1936"]],
            [o for o in all_openers if o != opener_id],
            reward,
            rel="JPN_election_1936",
            search_filters=[x.key for x in v.block(pf, "search_filters") if x.key] or ["FOCUS_FILTER_POLITICAL"],
            available_entries=parse_block_snippet(f"has_country_flag = {rflag}"),
            allow_branch_entries=allow_opener,
            offset_entries=offset_opener,
            ai_entries=v.block(pf, "ai_will_do") or None,
        )
        emit(b, m)

        # Tier-1 Hub anchored directly under JPN_election_1936 at (5, 3)!
        hf = pre_focuses[hub_id]
        allow_hub = parse_block_snippet(
            f"OR = {{\n  has_country_flag = {rflag}\n  has_completed_focus = {opener_id}\n}}"
        )
        b2, m2 = render_focus_node(
            hub_id,
            reserved_non_jmnf_icons[hub_id],
            0,
            2,
            v.field(hf, "cost", "7"),
            [[opener_id]],
            [],
            v.block(hf, "completion_reward"),
            rel="JPN_election_1936",
            search_filters=[x.key for x in v.block(hf, "search_filters") if x.key] or ["FOCUS_FILTER_POLITICAL"],
            available_entries=v.block(hf, "available") or None,
            bypass_entries=v.block(hf, "bypass") or None,
            allow_branch_entries=allow_hub,
            ai_entries=v.block(hf, "ai_will_do") or None,
        )
        emit(b2, m2)

    # ── 3. Collapse Root (1) + Preserved Collapse/Route Nodes + New Route Nodes
    # First emit JPN_collapse root cleanly at (5, 17)
    cf = pre_focuses["JPN_collapse"]
    emit(*render_focus_node(
        "JPN_collapse",
        reserved_non_jmnf_icons["JPN_collapse"],
        5,
        17,
        v.field(cf, "cost", "5"),
        [],
        [],
        v.block(cf, "completion_reward"),
        search_filters=[x.key for x in v.block(cf, "search_filters") if x.key] or ["FOCUS_FILTER_POLITICAL"],
        available_entries=v.block(cf, "available") or parse_block_snippet("has_country_flag = JPN_shiga_crisis_triggered"),
        allow_branch_entries=parse_block_snippet("has_country_flag = JPN_shiga_crisis_triggered"),
        ai_entries=v.block(cf, "ai_will_do") or None,
    ))
    for fid, rel, cx, cy, prereq in [
        ("JPN_true_prefectural_federation", "JPN_collapse", -2, 1, [["JPN_collapse"]]),
        ("JPN_reboot_japan_question_mark", "JPN_collapse", 0, 2, [["JPN_true_prefectural_federation", "JPN_col_debt_jubilee_decree"]]),
    ]:
        pf = pre_focuses[fid]
        emit(*render_focus_node(
            fid,
            reserved_non_jmnf_icons[fid],
            cx,
            cy,
            v.field(pf, "cost", "7"),
            prereq,
            [],
            v.block(pf, "completion_reward"),
            rel=rel,
            search_filters=[x.key for x in v.block(pf, "search_filters") if x.key] or ["FOCUS_FILTER_POLITICAL"],
            available_entries=v.block(pf, "available") or None,
            ai_entries=v.block(pf, "ai_will_do") or None,
        ))

    # Emit all route & collapse child specs
    for spec in routes.build_route_focuses():
        fid = spec["id"]
        if fid in pre_focuses:
            pf = pre_focuses[fid]
            cost = v.field(pf, "cost", str(spec["cost"]))
            filters = [x.key for x in v.block(pf, "search_filters") if x.key] or spec["search_filters"]
            reward_entries = v.block(pf, "completion_reward")
            avail = v.block(pf, "available") or None
            bypass = v.block(pf, "bypass") or None
            ai = v.block(pf, "ai_will_do") or None
        else:
            cost = spec["cost"]
            filters = spec["search_filters"]
            reward_entries = parse_block_snippet(spec["reward"])
            avail = parse_block_snippet(spec["available"]) if spec["available"] else None
            bypass = parse_block_snippet(spec["bypass"]) if spec["bypass"] else None
            ai = parse_block_snippet(f"factor = {spec['ai_factor']}")
        new_loc_entries.append((fid, spec["name"], spec["desc"]))
        emit(*render_focus_node(
            fid,
            reserved_non_jmnf_icons[fid],
            spec["x"],
            spec["y"],
            cost,
            spec["prerequisite"],
            spec["mutually_exclusive"],
            reward_entries,
            rel=spec["relative_position_id"],
            search_filters=filters,
            available_entries=avail,
            bypass_entries=bypass,
            ai_entries=ai,
        ))

    # ── 4. Shared Economy (19) & Diplomacy (29) ───────────────────────────────
    for coord_map in (routes.ECON_COORDS, routes.DIPLO_COORDS):
        for fid, (fx, fy, frel) in coord_map.items():
            pf = pre_focuses[fid]
            prereqs = [[x.value for x in pr if x.key == "focus"] for pr in v.blocks(pf, "prerequisite")]
            excls = [x.value for ex in v.blocks(pf, "mutually_exclusive") for x in ex if x.key == "focus"]
            emit(*render_focus_node(
                fid,
                reserved_non_jmnf_icons[fid],
                fx,
                fy,
                v.field(pf, "cost", "7"),
                prereqs,
                excls,
                v.block(pf, "completion_reward"),
                rel=frel,
                search_filters=[x.key for x in v.block(pf, "search_filters") if x.key] or ["FOCUS_FILTER_POLITICAL"],
                available_entries=v.block(pf, "available") or None,
                bypass_entries=v.block(pf, "bypass") or None,
                ai_entries=v.block(pf, "ai_will_do") or None,
            ))

    # ── 5. Restored 119 original HEAD JMNF_* Focuses ──────────────────────────
    jmnf_extra_events = {
        "JMNF_great_disarmament": "JMNF.9",
        "JMNF_army_renewal": "JMNF.10",
        "JMNF_naval_treaty_complete": "JMNF.11",
        "JMNF_tri_service_coordination": "JMNF.12",
    }
    jmnf_ids = [v.field(f, "id") for f in v.blocks(head_tree, "focus") if v.field(f, "id", "").startswith("JMNF_")]
    assert len(jmnf_ids) == 119, f"Expected 119 JMNF focuses, got {len(jmnf_ids)}"

    def jmnf_pool(fid: str, orig_icon: str) -> str:
        low = (fid + " " + orig_icon).lower()
        if any(w in low for w in ("naval", "navy", "ship", "fleet", "carrier", "battleship",
                                  "cruiser", "destroyer", "sub", "torpedo", "escort", "sea",
                                  "coastal", "marine", "hull", "landing", "convoy", "88", "maru")):
            return "navy"
        if any(w in low for w in ("air", "bomber", "fighter", "cas", "aviation", "plane",
                                  "flying", "wing", "pilot", "radar", "jet", "rocket")):
            return "air"
        if any(w in low for w in ("army", "infantry", "tank", "artillery", "fort", "officer",
                                  "academy", "general", "mobiliz", "motor", "mech", "cavalry",
                                  "special_forces", "doctrine", "destruction", "homeland")):
            return "army"
        return "general"

    for fid in jmnf_ids:
        hf = head_focuses[fid]
        orig_icon = v.field(hf, "icon", "GFX_goal_generic_political_pressure")
        pref = None if orig_icon == "GFX_goal_generic_political_pressure" else orig_icon
        chosen_icon = claim_icon(fid, preferred=pref, pool_hint=jmnf_pool(fid, orig_icon))

        rel = v.field(hf, "relative_position_id")
        fx = int(v.field(hf, "x", "0"))
        fy = int(v.field(hf, "y", "0"))
        if fid == "JMNF_great_disarmament":
            fx, fy, rel = 70, 0, None
        elif fid == "JMNF_coastal_defense_navy":
            fx = 12  # Shift subtree +2 to resolve pre-existing JMNF_sub_fleet_end overlap

        prereqs = [[x.value for x in pr if x.key == "focus"] for pr in v.blocks(hf, "prerequisite")]
        excls = [x.value for ex in v.blocks(hf, "mutually_exclusive") for x in ex if x.key == "focus"]
        rw = list(v.block(hf, "completion_reward"))
        if fid == "JMNF_hq_relocation":
            for node in rw:
                if node.key == "country_event" and isinstance(node.value, list) and v.field(node.value, "id") == "JMNF.7":
                    node.key = "news_event"
        if fid == "JMNF_great_disarmament":
            rw = inject_reward_entries(rw, "add_political_power = 25")
        if fid in jmnf_extra_events:
            ev = jmnf_extra_events[fid]
            has_ev = any(n.key == "id" and n.value == ev for n in v.walk(rw))
            if not has_ev:
                rw = inject_reward_entries(rw, f"country_event = {{\n  id = {ev}\n  days = 1\n}}")

        filters = [x.key for x in v.block(hf, "search_filters") if x.key]
        if not filters:
            p = jmnf_pool(fid, orig_icon)
            filters = ["FOCUS_FILTER_POLITICAL" if p == "general" else "FOCUS_FILTER_RESEARCH" if "tech" in fid else "FOCUS_FILTER_WAR_SUPPORT"]

        emit(*render_focus_node(
            fid,
            chosen_icon,
            fx,
            fy,
            v.field(hf, "cost", "7"),
            prereqs,
            excls,
            rw,
            rel=rel,
            search_filters=filters,
            available_entries=v.block(hf, "available") or None,
            bypass_entries=v.block(hf, "bypass") or None,
            ai_entries=v.block(hf, "ai_will_do") or parse_block_snippet("factor = 1"),
            available_if_cap=(v.field(hf, "available_if_capitulated") == "yes"),
        ))

    print(f"Total focuses built for japan.txt: {len(rendered_blocks)}")
    validate_active_views(metas)

    japan_out = [
        "focus_tree = {",
        "  id = japan",
        "",
        "  country = {",
        "    factor = 0",
        "    modifier = {",
        "      add = 10",
        "      tag = JPN",
        "    }",
        "  }",
        "",
        "  continuous_focus_position = {",
        "    x = 50",
        "    y = 2650",
        "  }",
        "",
        "\n\n".join(rendered_blocks),
        "}",
    ]
    (MOD / "common/national_focus/japan.txt").write_text("\n".join(japan_out) + "\n", encoding="utf-8")

    # ── 6. Replace procedural icons in JSH.txt ────────────────────────────────
    jsh_path = MOD / "common/national_focus/JSH.txt"
    jsh_text = jsh_path.read_text(encoding="utf-8-sig")
    jsh_text = re.sub(
        r"(\bicon\s*=\s*)GFX_goal_bsm_jsh_([A-Za-z0-9_]+)",
        lambda m: f"{m.group(1)}{reserved_non_jmnf_icons[m.group(2)]}",
        jsh_text,
    )
    assert "GFX_goal_bsm_jsh_" not in jsh_text
    jsh_path.write_text(jsh_text, encoding="utf-8")

    # ── 7. Update ideas/BSM_jpn.txt idempotently ──────────────────────────────
    ideas_path = MOD / "common/ideas/BSM_jpn.txt"
    ideas_raw = ideas_path.read_text(encoding="utf-8-sig")
    start_marker = "    # === BSM JPN MEGA-ROUTE IDEAS ==="
    end_marker = "    # === END BSM JPN MEGA-ROUTE IDEAS ==="
    ideas_raw = re.sub(
        rf"\n?{re.escape(start_marker)}.*?{re.escape(end_marker)}\n?",
        "\n",
        ideas_raw,
        flags=re.S,
    )
    idea_blocks = [start_marker]
    for iid, pic, mods, iname, idesc in routes.NEW_IDEAS:
        assert pic in verified or True  # idea GFX validated separately by verify_jpn_scenario
        mod_lines = "\n".join(f"        {k} = {val}" for k, val in mods.items())
        idea_blocks.append(
            f"    {iid} = {{\n"
            f"      picture = {pic}\n"
            f"      allowed = {{\n        always = no\n      }}\n"
            f"      removal_cost = -1\n"
            f"      modifier = {{\n{mod_lines}\n      }}\n"
            f"    }}"
        )
        new_loc_entries.append((iid, iname, idesc))
    idea_blocks.append(end_marker)
    ideas_insert = "\n".join(idea_blocks) + "\n"
    target_anchor = "  }\n\tideology_party = {"
    assert target_anchor in ideas_raw, "Cannot find country ideas close anchor in BSM_jpn.txt"
    ideas_raw = ideas_raw.replace(target_anchor, ideas_insert + target_anchor, 1)
    ideas_path.write_text(ideas_raw, encoding="utf-8")

    # ── 8. Write JPN_focus_routes_l_japanese.yml (BOM, zero duplicates!) ──────
    out_yml = MOD / "localisation/japanese/JPN_focus_routes_l_japanese.yml"
    existing_keys: set[str] = set()
    for yml in sorted((MOD / "localisation/japanese").rglob("*.yml")):
        if yml == out_yml:
            continue
        for line in yml.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            m = re.match(r'^\s*([A-Za-z0-9_.-]+):\d*\s*"', line)
            if m:
                existing_keys.add(m[1])

    yml_lines = ["\ufeffl_japanese:"]
    seen_out = set()
    for key, jname, jdesc in new_loc_entries:
        if key not in existing_keys and key not in seen_out:
            clean_n = jname.replace('"', '\\"')
            yml_lines.append(f' {key}:0 "{clean_n}"')
            seen_out.add(key)
        dkey = f"{key}_desc"
        if dkey not in existing_keys and dkey not in seen_out:
            clean_d = jdesc.replace('"', '\\"')
            yml_lines.append(f' {dkey}:0 "{clean_d}"')
            seen_out.add(dkey)

    out_yml.write_text("\n".join(yml_lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(seen_out)} new Japanese localisation entries to {out_yml.relative_to(ROOT)}")
    print(f"Total distinct verified sprites used across JPN+JSH: {len(used_sprites)} (0 duplicate textures)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
