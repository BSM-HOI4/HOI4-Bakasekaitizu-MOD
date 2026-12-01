#!/usr/bin/env python3
"""Generate the Plan C focus, portrait, event and flag assets offline.

The frozen IDs remain available while the script tracks are being integrated.
Existing textures are kept so finished artwork can replace generated art.
ffmpeg is optional and is used only to enlarge existing advisor portraits.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import shutil
import struct
import subprocess


MOD = Path(__file__).resolve().parents[1] / "bakasekai"
GOALS = Path("gfx/interface/goals/bsm_jpn")
IDEAS = Path("gfx/interface/ideas/japan")
LEADERS = Path("gfx/leaders/JPN")
FLAGS = Path("gfx/flags")
EVENTS = Path("gfx/sp_events")
FOCUS_GFX = Path("interface/BSM_jpn_goals.gfx")
SHINE_GFX = Path("interface/BSM_jpn_goals_shine.gfx")
OTHER_GFX = Path("interface/BSM_jpn_gfx.gfx")
SIZE = (96, 88)

# Section 4 of documents/JPN_1936_1956_plan_c_design.md, in tree order.
FOCUS_GROUPS = {
    "diet": """
        JPN_fate_of_japan JPN_audit_shiga_ledgers JPN_election_1936 JPN_restore_diet_order
    """,
    "civilian": """
        JPN_vote_civilian_party JPN_restore_strong_japan JPN_policy_conference
        JPN_koizumi_deregulation JPN_tanaka_archipelago_plan JPN_konoe_new_cabinet_order
        JPN_yen_diplomacy_offensive JPN_next_election JPN_welfare_and_civil_rights
        JPN_shiga_charter_prosperity
    """,
    "imperial": """
        JPN_vote_imperial_way_party JPN_emperors_true_intent JPN_imperial_way_path
        JPN_first_policy_conference JPN_second_policy_conference JPN_scolding
        JPN_regency_of_the_princes
    """,
    "shogunate": """
        JPN_rise_of_the_military JPN_military_supremacy_path JPN_tokugawa_grand_restoration
        JPN_council_of_elders_cabinet JPN_edo_bakufu_treasury JPN_samurai_and_ashigaru_order
        JPN_shogunate_pax_tokugawa
    """,
    "shinto": """
        JPN_vote_divine_party JPN_sacred_education JPN_invite_cute_leader JPN_embrace_pacifism
        JPN_embrace_expansionism JPN_syncretic_shinto_buddhism JPN_heavenly_palace_of_takamagahara
        JPN_oracle_radio_network JPN_divine_guardian_of_asia
    """,
    "meridian": """
        JPN_support_vertical_party JPN_kuril_garrison JPN_abandon_okinawa
        JPN_conceptualize_leadership JPN_vertical_education JPN_vertical_government
        JPN_invest_in_tall_cities JPN_go_vertical JPN_meridian_empire_pole_to_pole
    """,
    "science": """
        JPN_riken_technocracy_mandate JPN_technocratic_cabinet
        JPN_establish_special_research_ministry JPN_knowledge_intensive_grid
        JPN_cybernetic_futurism JPN_calculate_the_empire JPN_itokawa_rocket_era
    """,
    "culture": """
        JPN_civil_culture_republic JPN_subculture_constitution JPN_world_doujin_capital
        JPN_citizen_cultural_council
    """,
    "workers": """
        JPN_peoples_revolution JPN_dismantle_the_zaibatsu JPN_peoples_east_asia_council
        JPN_beloved_party_congress
    """,
    "crisis": """
        JPN_collapse JPN_true_prefectural_federation JPN_reboot_japan_question_mark
    """,
    "economy": """
        JPN_launch_three_year_plan JPN_zaibatsu_renegotiation JPN_bullet_train_shinkansen
        JPN_promote_cultural_activities JPN_zaibatsu_financial_hub
        JPN_zaibatsu_antimonopoly_welfare JPN_industrial_great_leap JPN_education_reform
        JPN_promote_mass_culture JPN_transjapan_industrial_zone JPN_manufacturing_revolution
        JPN_establish_family_courts JPN_sado_hishikari_mines JPN_okamoto_strategic_synthetics
        JPN_support_families JPN_shikoku_redevelopment_plan JPN_setouchi_hong_kong_charter
        JPN_continental_concessions_act JPN_complete_the_plan
    """,
    "military": """
        JMNF_great_disarmament JMNF_army_renewal JMNF_independent_air_force
        JMNF_naval_treaty_complete JMNF_establish_general_staff JMNF_fortify_cities
        JMNF_civil_military_airfield JMNF_air_officer_school JMNF_naval_general_staff
        JMNF_fortify_harbors JMNF_mechanized_infantry JMNF_enhance_tanks JMNF_air_support_focus
        JMNF_strat_bombing_focus JMNF_88_fleet_plan JMNF_sub_fleet_end
        JMNF_arctic_and_pacific_corps JMNF_officer_academy_reform JMNF_intel_reorganization
        JMNF_rocket_and_jet_dev JMNF_escort_hq JMNF_invest_in_island_ports
        JMNF_national_mobilization JMNF_ultimate_bomb JMNF_empire_rules_sea
        JMNF_tri_service_coordination JMNF_hq_relocation
    """,
    "diplomacy": """
        JPN_east_asia_league_summit JPN_china_crossroads JPN_cooperate_with_asia
        JPN_continental_intervention JPN_yen_bloc_hegemony JPN_south_pacific_horizon
        JPN_utp_chromium_and_ero_accord JPN_invade_paradise JPN_southern_seas_dominion
        JPN_island_union JPN_royal_hawaii_and_singapore JPN_indonesian_resource_charter
        JPN_revive_old_alliance JPN_lost_okinawa_and_aleutians JPN_bering_and_california_trade
        JPN_araska_pacific_campaign JPN_transpacific_gateway JPN_northern_frontier_diplomacy
        JPN_sakhalin_purchase_and_rus_pact JPN_northern_expedition_and_sbr JPN_guardian_of_okhotsk
    """,
    "horizon": """
        JPN_imperial_conference JPN_challenge_the_arctic JPN_gandara_containment_doctrine
        JPN_antarctic_shirase_successor JPN_non_aligned_pacific_league JPN_awakened_tech_accord
        JPN_postwar_tokyo_renaissance JPN_1956_eternal_horizon
    """,
    "shikoku": """
        JSH_83_municipal_assembly JSH_sanuki_awa_rail JSH_petition_to_tokyo
        JSH_south_pacific_dockyards JSH_udon_export_council JSH_iya_iyo_interior_mines
        JSH_emu_frontier_watch JSH_coral_sea_patrol JSH_federal_prefectural_charter
        JSH_southern_fortress_command JSH_reconcile_third_shikoku JSH_oceania_industrial_heartland
        JSH_joint_pacific_fleet JSH_shikoku_century
    """,
}

# RGB accent and default emblem for each branch.
THEMES = {
    "diet": ((159, 71, 64), "charter"),
    "civilian": ((64, 121, 156), "charter"),
    "imperial": ((141, 73, 65), "sun"),
    "shogunate": ((63, 125, 106), "gate"),
    "shinto": ((174, 107, 53), "sun"),
    "meridian": ((84, 101, 153), "meridian"),
    "science": ((66, 133, 142), "research"),
    "culture": ((142, 84, 139), "book"),
    "workers": ((168, 63, 62), "industry"),
    "crisis": ((117, 89, 117), "charter"),
    "economy": ((147, 124, 62), "coin"),
    "military": ((86, 115, 83), "fort"),
    "diplomacy": ((61, 122, 133), "compass"),
    "horizon": ((68, 93, 146), "compass"),
    "shikoku": ((59, 131, 99), "islands"),
}

MOTIFS = (
    ("rail", r"train|rail"),
    ("fleet", r"navy|naval|fleet|coral|escort|submarine|dock|port|sea|harbor"),
    ("air", r"air|jet|aircraft|bombing"),
    ("research", r"rocket|nuclear|bomb|riken|research|tech|radio|cyber|knowledge|radar|intel"),
    ("industry", r"arms|tanks|industrial|manufactur|synthetic|factory|mines"),
    ("fort", r"fortress|garrison|fortify|defen[cs]e|watch"),
    ("book", r"educat|culture|cultural|doujin|school|academy|comics"),
    ("coin", r"yen|financ|ledger|treasury|resource|export"),
    ("charter", r"charter|cabinet|assembly|election|petition"),
)

# Section 5.1 converted leader portraits (existing files are kept verbatim).
PORTRAITS = {
    "koyata_iwasaki": None,
    "kenji_miyamoto": None,
    "minoru_takano": None,
}

BANNERS = {
    "Shogunate": "shogunate",
    "Takamagahara": "shinto",
    "Shiga_Charter": "economy",
    "Meridian_Empire": "meridian",
}

# Section 2 lists ideology groups. In each size, use the matching existing
# flag where possible, then a route-appropriate JAP flag or the JPN base.
FLAG_SOURCES = {
    "GREATERJAPAN_empire": ("JAP_greater_emperor_dominant_fascism",),
    "JPN_constitutional_monarchy": ("JAP_emperor_dominant_neutrality",),
    "JPN_democratic_ideology": ("JAP_democratic_ideology", "JAP_democratic"),
    "JPN_philanthropy": ("JAP_pacific_union_democratic",),
    "JPN_rightneutrality": ("JAP_tokugawa_restored_neutrality",),
    "JPN_mythologicalism": ("JAP_emperor_dominant_fascism",),
    "JPN_longitudinalism": ("JAP_greater_tohokai_rule_fascism",),
    "JPN_technicalism": ("JAP_navy_dominant_fascism",),
    "JPN_intellectualism": ("JAP_tokugawa_restored_democratic",),
    "JPN_futurism": ("JAP_kokumin_fascism",),
    "JPN_civilism": ("JAP_us_occupation_democratic",),
    "JPN_communism_ideology": ("JAP_communism_ideology", "JAP_communism"),
    "JPN_direct_democracy": ("JAP_pacific_union_communism",),
    "JPN_stupidism": ("JAP_cosmetic",),
    "JPN_fascism_ideology": ("JAP_fascism_ideology", "JAP_fascism"),
    "JPN_neutrality_ideology": ("JAP_neutrality_ideology",),
}

TOKEN = re.compile(r'#[^\n]*|"(?:\\.|[^"\\])*"|[{}=]|[^\s{}="#]+')
FOCUS_BLOCKS = {"focus", "shared_focus", "joint_focus"}
# Legacy or shared pictures defined only by the base game's interface/ideas.gfx.
VANILLA_IDEAS = {
    "GFX_idea_POL_succesful_four_year_plan",
    "GFX_idea_generic_convoys",
    "GFX_idea_generic_devalue_currency",
    "GFX_idea_generic_supply_line",
}


def blocks(text, keys, fields):
    """Yield direct scalar properties of the requested Clausewitz blocks."""
    tokens = (m[0] for m in TOKEN.finditer(text) if not m[0].startswith("#"))
    stack = [("", {})]
    left, separator = "", ""
    for token in tokens:
        assigned = separator == "="
        if token == "{":
            stack.append((left if assigned else "", {}))
        elif token == "}" and len(stack) > 1:
            key, properties = stack.pop()
            if key.lower() in keys:
                yield properties
        elif assigned and left.lower() in fields:
            stack[-1][1][left.lower()] = token.strip('"')
        left, separator = separator, token


def script_values(path, key, pattern):
    if not path.is_file():
        return set()
    # Strip comments but leave '#' inside quoted strings intact.
    text = re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*', lambda m: "" if m[0][0] == "#" else m[0],
                  path.read_text(encoding="utf-8-sig"))
    match = re.compile(rf'\b{key}\s*=\s*(?:"({pattern})"|({pattern})(?=[\s}}]|$))')
    return {quoted or bare for quoted, bare in match.findall(text)}


def focus_manifest(path, tag, frozen):
    if not path.is_file():
        return frozen.copy(), 0
    properties = blocks(path.read_text(encoding="utf-8-sig"), FOCUS_BLOCKS, {"id", "icon"})
    live = {}
    for focus in properties:
        focus_id = focus.get("id", "")
        if re.fullmatch(r"[A-Za-z0-9_]+", focus_id):
            live[focus_id] = focus.get("icon")
    # Include a ready tree or a new focus already opting into this namespace.
    # Old-tree IDs with old icons are outside the frozen Plan C manifest.
    ready = frozen.keys() <= live.keys()
    default = "shikoku" if tag == "jsh" else "diet"
    manifest = frozen.copy()
    for focus_id, icon in live.items():
        if ready or icon == f"GFX_goal_bsm_{tag}_{focus_id}":
            manifest.setdefault(focus_id, default)
    return manifest, len(frozen.keys() & live.keys())


def registered_sprites(wanted):
    """Index relevant existing sprites, ignoring the file this tool regenerates."""
    result = {}
    names = re.compile("|".join(map(re.escape, sorted(wanted))), re.I)
    for path in sorted((MOD / "interface").rglob("*.gfx")):
        if path == MOD / OTHER_GFX:
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if not names.search(text):
            continue
        for sprite in blocks(text, {"spritetype", "quadtexturesprite"}, {"name", "texturefile"}):
            name = sprite.get("name", "").lower()
            if name in wanted:
                result.setdefault(name, sprite.get("texturefile"))
    return result


def rgba(rgb):
    return (*rgb, 255)


def mix(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


class Raster:
    """Rows of straight-alpha RGBA pixels in top-to-bottom order."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 4)

    def row(self, x0, x1, y, color):
        left = (y * self.width + x0) * 4
        right = (y * self.width + x1) * 4
        self.pixels[left:right] = bytes(color) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(y0, y1):
            self.row(x0, x1, y, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for dy in range(-ry, ry + 1):
            dx = int(rx * (1 - (dy / ry) ** 2) ** 0.5)
            self.row(cx - dx, cx + dx + 1, cy + dy, color)

    def polygon(self, vertices, color):
        edges = list(zip(vertices, vertices[1:] + vertices[:1]))
        for y in range(min(p[1] for p in vertices), max(p[1] for p in vertices)):
            spans = sorted(
                round(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
                for (x0, y0), (x1, y1) in edges if min(y0, y1) <= y < max(y0, y1)
            )
            for x0, x1 in zip(spans[::2], spans[1::2]):
                self.row(x0, x1, y, color)

    def tga(self):
        # Match the bottom-up BGRA layout of the existing HOI4 goal textures.
        header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0,
                             self.width, self.height, 32, 0x08)
        bgra = self.pixels[:]
        bgra[0::4], bgra[2::4] = self.pixels[2::4], self.pixels[0::4]
        stride = self.width * 4
        rows = (bgra[start:start + stride] for start in range(len(bgra) - stride, -1, -stride))
        return header + b"".join(rows)


# Each emblem is a set of filled polygons on a common 40x40 grid.
EMBLEMS = {
    "charter": [[(7, 5), (28, 5), (33, 10), (33, 35), (7, 35)],
                [(15, 14), (27, 14), (27, 16), (15, 16)],
                [(15, 21), (27, 21), (27, 23), (15, 23)],
                [(15, 28), (25, 28), (25, 30), (15, 30)]],
    "gate": [[(3, 7), (10, 10), (30, 10), (37, 7), (36, 14), (4, 14)],
             [(7, 19), (33, 19), (33, 23), (7, 23)],
             [(11, 15), (16, 15), (14, 35), (9, 35)],
             [(24, 15), (29, 15), (31, 35), (26, 35)]],
    "meridian": [[(18, 3), (22, 3), (22, 37), (18, 37)],
                 [(20, 4), (31, 20), (20, 36), (9, 20)],
                 [(20, 11), (26, 20), (20, 29), (14, 20)]],
    "research": [[(14, 4), (26, 4), (26, 8), (24, 8), (24, 17), (34, 32),
                  (31, 35), (9, 35), (6, 32), (16, 17), (16, 8), (14, 8)],
                 [(15, 25), (25, 25), (30, 31), (10, 31)]],
    "book": [[(4, 8), (17, 10), (20, 14), (23, 10), (36, 8), (36, 31),
              (22, 32), (20, 36), (18, 32), (4, 31)],
             [(19, 16), (21, 16), (21, 31), (19, 31)]],
    "industry": [[(4, 20), (16, 12), (16, 20), (26, 12), (26, 20), (31, 20),
                  (31, 5), (36, 5), (37, 35), (4, 35)],
                 [(10, 25), (29, 25), (29, 28), (10, 28)]],
    "fort": [[(5, 8), (11, 8), (11, 14), (17, 14), (17, 8), (23, 8), (23, 14),
              (29, 14), (29, 8), (35, 8), (35, 34), (5, 34)],
             [(17, 25), (20, 21), (23, 25), (23, 34), (17, 34)]],
    "compass": [[(20, 2), (24, 15), (37, 20), (24, 25), (20, 38), (16, 25),
                 (3, 20), (16, 15)]],
    "islands": [[(20, 7), (28, 13), (23, 23), (18, 24), (13, 18)],
                 [(8, 23), (13, 28), (12, 34), (5, 32), (4, 27)],
                 [(31, 19), (35, 22), (34, 29), (28, 28), (27, 24)]],
    "rail": [[(9, 7), (13, 7), (13, 33), (9, 33)],
             [(27, 7), (31, 7), (31, 33), (27, 33)],
             [(5, 10), (35, 10), (35, 14), (5, 14)],
             [(5, 18), (35, 18), (35, 22), (5, 22)],
             [(5, 26), (35, 26), (35, 30), (5, 30)]],
    "fleet": [[(4, 24), (37, 24), (30, 33), (10, 33)],
              [(12, 17), (29, 17), (29, 22), (12, 22)],
              [(18, 7), (22, 7), (22, 15), (18, 15)]],
    "air": [[(20, 3), (23, 8), (23, 17), (36, 25), (36, 29), (23, 25), (23, 31),
             (28, 35), (20, 33), (12, 35), (17, 31), (17, 25), (4, 29), (4, 25),
             (17, 17), (17, 8)]],
}

CUTOUTS = {"charter": 1, "meridian": 2, "research": 1, "book": 1, "industry": 1, "fort": 1}


def draw_emblem(image, motif, cx, cy, size, ink, field):
    if motif in {"sun", "coin"}:
        radius = round(size * 0.36)
        image.ellipse(cx, cy, radius, radius, ink)
        if motif == "coin":
            image.ellipse(cx, cy, radius - 3, radius - 3, field)
            image.ellipse(cx, cy, radius - 5, radius - 5, ink)
        return
    foreground = CUTOUTS.get(motif, len(EMBLEMS[motif]))
    for number, polygon in enumerate(EMBLEMS[motif]):
        vertices = [(cx + round((x - 20) * size / 40), cy + round((y - 20) * size / 40))
                    for x, y in polygon]
        image.polygon(vertices, ink if number < foreground else field)


def focus_icon(focus_id, theme):
    seed = sha256(focus_id.encode("ascii")).digest()
    accent, motif = THEMES[theme]
    words = focus_id.split("_", 1)[-1].lower().split("_")
    motif = next((symbol for symbol, pattern in MOTIFS if any(
        re.fullmatch(pattern + r"[a-z]*", word) for word in words
    )), motif)
    image = Raster(*SIZE)
    gold = rgba((219, 186, 120))
    ink = rgba((248, 229, 182))
    field = rgba(mix(accent, (18, 23, 31), 0.46))

    image.polygon([(14, 12), (82, 12), (90, 20), (90, 61), (79, 73), (48, 86),
                   (17, 73), (6, 61), (6, 20)], rgba((24, 22, 25)))
    image.polygon([(15, 14), (81, 14), (86, 20), (86, 59), (77, 70), (48, 82),
                   (19, 70), (10, 59), (10, 20)], gold)
    image.polygon([(17, 17), (79, 17), (83, 21), (83, 58), (75, 67), (48, 78),
                   (21, 67), (13, 58), (13, 21)], field)
    image.ellipse(48, 40, 23, 23, rgba(accent))
    image.ellipse(48, 40, 21, 21, field)
    draw_emblem(image, motif, 48, 40, 41, ink, field)

    # Coloured enamel in the six visible inlays distinguishes icons with the
    # same motif. Texture hashes are checked as a postcondition as well.
    for index, value in enumerate(seed[:6]):
        color = tuple(80 + ((value >> shift) & 3) * 52 for shift in (0, 2, 4))
        x = 32 + index * 6
        image.rect(x, 65, x + 4, 68, rgba(color))
    badge = rgba((226, 221, 201))
    image.ellipse(48, 12, 9, 7, gold)
    image.ellipse(48, 12, 7, 5, badge)
    image.ellipse(48, 12, 3, 3, rgba(accent))
    return image.tga()


def art_banner(theme):
    width, height = 600, 510
    image = Raster(width, height)
    accent, motif = THEMES[theme]
    dark = (17, 22, 32)
    for y in range(height):
        image.row(0, width, y, rgba(mix(accent, dark, 0.20 + 0.77 * y / height)))
    image.ellipse(300, 160, 110, 110, rgba(mix(accent, (252, 216, 154), 0.7)))
    image.polygon([(0, 279), (109, 205), (183, 239), (294, 162), (438, 253),
                   (503, 225), (600, 286), (600, 510), (0, 510)],
                  rgba(mix(accent, dark, 0.57)))
    image.polygon([(0, 347), (100, 288), (196, 323), (347, 267), (440, 293),
                   (521, 266), (600, 326), (600, 510), (0, 510)], rgba(dark))
    field = rgba(mix(accent, dark, 0.66))
    gold = rgba((228, 193, 127))
    image.ellipse(300, 198, 88, 88, gold)
    image.ellipse(300, 198, 84, 84, field)
    draw_emblem(image, motif, 300, 198, 145, gold, field)
    image.rect(0, 328, width, 330, gold)
    image.rect(12, 11, width - 12, 13, gold)
    return image.tga()


def idea_icon(name):
    image = Raster(60, 68)
    theme = "culture" if name == "GFX_JP_EB" else "diet"
    accent, motif = THEMES[theme]
    gold = rgba((219, 186, 120))
    field = rgba(mix(accent, (18, 23, 31), 0.46))
    image.ellipse(30, 34, 28, 30, rgba((24, 22, 25)))
    image.ellipse(30, 34, 26, 28, gold)
    image.ellipse(30, 34, 24, 26, field)
    draw_emblem(image, motif, 30, 34, 48, gold, field)
    return image.tga()


def portrait_placeholder(person):
    image = Raster(156, 210)
    seed = sha256(person.encode("ascii")).digest()
    umber = (70 + seed[0] // 6, 58 + seed[1] // 8, 50 + seed[2] // 7)
    for y in range(210):
        image.row(0, 156, y, rgba(mix(umber, (24, 26, 32), y / 210)))
    image.ellipse(78, 87, 54, 65, rgba(mix(umber, (195, 162, 111), 0.43)))
    image.polygon([(25, 187), (31, 147), (61, 127), (57, 110), (54, 91), (57, 63),
                   (74, 51), (88, 52), (101, 67), (103, 93), (99, 111), (95, 127),
                   (125, 147), (131, 187)], rgba((35, 34, 37)))
    image.rect(12, 194, 144, 196, rgba((188, 150, 98)))
    return image.tga()


def upscale_portrait(source):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not source.is_file():
        return None
    result = subprocess.run(
        [ffmpeg, "-v", "error", "-protocol_whitelist", "file,pipe", "-i", str(source),
         "-vf", "format=rgba,scale=156:210:force_original_aspect_ratio=decrease:flags=lanczos,"
                "pad=156:210:(ow-iw)/2:(oh-ih)/2:color=0x242229",
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgba", "pipe:1"],
        capture_output=True, check=False,
    )
    image = Raster(156, 210)
    if result.returncode or len(result.stdout) != len(image.pixels):
        return None
    image.pixels[:] = result.stdout
    return image.tga()


def put_missing(path, data):
    target = MOD / path
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def flag_source(folder, candidates):
    for stem in (*candidates, "JPN", "JAP"):
        path = FLAGS / folder / f"{stem}.tga"
        if (MOD / path).is_file():
            return (MOD / path).read_bytes()
    raise FileNotFoundError(f"No JPN or JAP source flag in {FLAGS / folder}")


def sprite_block(name, texture, shine=False):
    rel = texture.as_posix()
    lines = ["  spriteType = {", f'    name = "{name}"', f'    texturefile = "{rel}"']
    if shine:
        lines.append('    effectFile = "gfx/FX/buttonstate.lua"')
        for rotation in (-90, 90):
            lines.extend([
                "    animation = {",
                f'      animationmaskfile = "{rel}"',
                '      animationtexturefile = "gfx/interface/goals/shine_overlay.dds"',
                f"      animationrotation = {rotation}.0",
                "      animationlooping = no",
                "      animationtime = 0.75",
                "      animationdelay = 0",
                '      animationblendmode = "add"',
                '      animationtype = "scrolling"',
                "      animationrotationoffset = {",
                "        x = 0.0",
                "        y = 0.0",
                "      }",
                "      animationtexturescale = {",
                "        x = 1.0",
                "        y = 1.0",
                "      }",
                "    }",
            ])
        lines.append("    legacy_lazy_load = no")
    return "\n".join([*lines, "  }"])


def write_sprites(path, entries, shine=False):
    for texture in entries.values():
        if not (MOD / texture).is_file():
            raise FileNotFoundError(texture)
    blocks_text = [sprite_block(name, texture, shine) for name, texture in entries.items()]
    data = "\n".join(["# Generated by tools/generate_bsm_jpn_focus_icons.py",
                      "spriteTypes = {", *blocks_text, "}", ""]).encode("utf-8")
    target = MOD / path
    if not target.exists() or target.read_bytes() != data:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def generate_focuses():
    frozen = {focus_id: group for group, ids in FOCUS_GROUPS.items() for focus_id in ids.split()}
    jpn = {key: group for key, group in frozen.items() if group != "shikoku"}
    jsh = {key: group for key, group in frozen.items() if group == "shikoku"}
    if (len(jpn), len(jsh)) != (139, 14):
        raise ValueError("Expected 139 JPN and 14 JSH IDs in the frozen manifest")

    sprites = {}
    textures = set()
    for filename, tag, expected in (("japan.txt", "jpn", jpn), ("JSH.txt", "jsh", jsh)):
        manifest, live_count = focus_manifest(MOD / "common/national_focus" / filename, tag, expected)
        print(f"{filename}: {live_count}/{len(expected)} frozen IDs present; {len(manifest)} icons")
        for focus_id, theme in manifest.items():
            name = f"GFX_goal_bsm_{tag}_{focus_id}"
            texture = GOALS / f"{tag}_{focus_id}.tga"
            put_missing(texture, focus_icon(focus_id, theme))
            data = (MOD / texture).read_bytes()
            fmt = struct.unpack_from("<HHBB", data, 12)
            if data[1:3] != b"\x00\x02" or fmt[:3] != (*SIZE, 32) or fmt[3] & 15 != 8:
                raise ValueError(f"Expected a 96x88 32bpp RGBA TGA: {texture}")
            pixels = data[18 + data[0]:18 + data[0] + SIZE[0] * SIZE[1] * 4]
            checksum = sha256(pixels).digest()
            if len(pixels) != SIZE[0] * SIZE[1] * 4 or checksum in textures:
                raise ValueError(f"Truncated or duplicate focus image: {texture}")
            textures.add(checksum)
            sprites[name] = texture
    write_sprites(FOCUS_GFX, sprites)
    write_sprites(SHINE_GFX, {f"{name}_shine": texture for name, texture in sprites.items()}, True)


def generate_other_assets():
    idea_file = MOD / "common/ideas/BSM_jpn.txt"
    ideas = script_values(idea_file, "picture", r"GFX_idea_[A-Za-z0-9_]+")
    ideas.update("GFX_idea_" + name for name in
                 script_values(idea_file, "picture", r"JPN_[A-Za-z0-9_]+"))
    characters = MOD / "common/characters/JPN.txt"
    for size in ("large", "small"):
        ideas.update(script_values(characters, size, r"GFX_idea_JPN_[A-Za-z0-9_]+"))
    ideas -= VANILLA_IDEAS

    art = {
        "GFX_news_event_noomal": Path("gfx/event_pictures/jp_nomal.png"),
        "GFX_JP_EB": IDEAS / "GFX_JP_EB.tga",
        "GFX_Portrait_kyuichi_tokuda": LEADERS / "portrait_jap_kyuichi_tokuda.dds",
        "GFX_Portrait_JPN_ikki_kita": Path("gfx/leaders/SJP/portrait_SJP_kita_ikki.dds"),
        "GFX_Portrait_JPN_prince_yasuhito": Path("gfx/leaders/SJP/Portrait_PRO_Prince_Chichibu.dds"),
        "GFX_Portrait_JPN_akihito_regency_council": Path("gfx/leaders/SJP/portrait_SJP_Akihito_Council.dds"),
        "GFX_Portrait_JPN_princess_kikuko": Path("gfx/leaders/SJP/portrait_SJP_Princess_Kikuko.dds"),
        "GFX_Portrait_JPN_toyohiko_kagawa": LEADERS / "Portrait_JAP_Toyohiko_Kagawa.tga",
        "GFX_Portrait_JPN_takeo_miki": LEADERS / "Portrait_Japan_Takeo_Miki.dds",
        "GFX_Portrait_JPN_ikuo_oyama": LEADERS / "Portrait_JAP_Ikuo_Oyama.tga",
    }
    art.update({f"GFX_sp_event_JPN_{banner}": EVENTS / f"JPN_{banner}.tga" for banner in BANNERS})

    paths = set()
    for size in ("large", "small"):
        paths.update(script_values(characters, size, r"gfx/leaders/JPN/JPN_[A-Za-z0-9_]+\.tga"))
    paths.update((LEADERS / f"JPN_{person}.tga").as_posix() for person in PORTRAITS)
    placeholders = []
    for portrait in sorted(map(Path, paths)):
        art[f"GFX_Portrait_{portrait.stem}"] = portrait
        if (MOD / portrait).is_file():
            continue
        person = portrait.stem.removeprefix("JPN_")
        source = PORTRAITS.get(person)
        data = upscale_portrait(MOD / "gfx/interface/ideas" / source) if source else None
        if data is None:
            data = portrait_placeholder(person)
            placeholders.append(person)
        put_missing(portrait, data)

    for stem, candidates in FLAG_SOURCES.items():
        for folder, suffix in (("", ""), ("medium", "_medium"), ("small", "_small")):
            texture = FLAGS / folder / f"{stem}.tga"
            if not (MOD / texture).is_file():
                put_missing(texture, flag_source(folder, candidates))
            art[f"GFX_flag_{stem}{suffix}"] = texture

    registered = registered_sprites({name.lower() for name in art.keys() | ideas})
    for name in sorted(ideas):
        if name.lower() not in registered:
            art[name] = IDEAS / f"{name}.tga"

    for name, texture in art.items():
        if name.lower() in registered or (MOD / texture).is_file():
            continue
        if texture.parent == EVENTS:
            data = art_banner(BANNERS[texture.stem.removeprefix("JPN_")])
        elif texture.parent == IDEAS:
            data = idea_icon(name)
        else:
            raise FileNotFoundError(texture)
        put_missing(texture, data)

    write_sprites(OTHER_GFX, {name: texture for name, texture in art.items()
                             if name.lower() not in registered})
    print(f"{len(ideas)} idea references checked; {len(paths)} portraits; "
          f"{len(BANNERS)} banners; {len(FLAG_SOURCES) * 3} flags")
    if placeholders:
        print("New portrait placeholders: " + ", ".join(placeholders))


if __name__ == "__main__":
    generate_focuses()
    generate_other_assets()
