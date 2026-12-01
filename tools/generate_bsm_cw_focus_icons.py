#!/usr/bin/env python3
"""Generate custom 96x88 32bpp RGBA TGA focus icons + .gfx definitions + contact sheet PNG.

Uses only Python stdlib + ffmpeg (for decoding existing R56/BSM .dds base plates).
"""
from __future__ import annotations

import math
from pathlib import Path
import struct
import subprocess
import zlib

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "bakasekai"
OUT_DIR = MOD / "gfx/interface/goals/bsm_cw"
GFX_MAIN = MOD / "interface/BSM_cw_goals.gfx"
GFX_SHINE = MOD / "interface/BSM_cw_goals_shine.gfx"
PREVIEW_PNG = Path(
    "/Users/eightman/.gemini/antigravity/brain/df8dc983-68da-4b12-9b20-a16b43d0cf30/bsm_cw_icons_preview.png"
)

W, H = 96, 88
SW, SH = W * 2, H * 2  # 2x supersampled internal buffer

BASE_DDS = {
    "constitution": "gfx/interface/goals/generic/r56_goal_generic_constitution.dds",
    "democracy": "gfx/interface/goals/generic/r56_goal_generic_democracy.dds",
    "banking": "gfx/interface/goals/generic/r56_goal_generic_banking.dds",
    "shipbuilding": "gfx/interface/goals/generic/r56_goal_generic_shipbuilding.dds",
    "education": "gfx/interface/goals/generic/r56_goal_generic_education.dds",
    "city_chain_forts": "gfx/interface/goals/generic/r56_goal_generic_city_chain_forts.dds",
    "double_research": "gfx/interface/goals/generic/r56_goal_generic_double_research.dds",
    "air_jet_new": "gfx/interface/goals/generic/r56_goal_generic_air_jet_new.dds",
    "large_fleet": "gfx/interface/goals/generic/r56_goal_generic_large_fleet.dds",
    "extraction_gold": "gfx/interface/goals/generic/r56_goal_generic_extraction_gold.dds",
    "blue_navy": "gfx/interface/goals/generic/r56_goal_generic_blue_navy.dds",
    "agriculture": "gfx/interface/goals/generic/r56_goal_generic_agriculture.dds",
    "fortification": "gfx/interface/goals/generic/r56_goal_generic_fortification.dds",
    "propaganda": "gfx/interface/goals/goal_generic_propaganda.dds",
    "coastal_navy": "gfx/interface/goals/generic/r56_goal_generic_coastal_navy.dds",
    "airport": "gfx/interface/goals/generic/r56_goal_generic_airport.dds",
    "radio_development_2": "gfx/interface/goals/generic/r56_goal_generic_radio_development_2.dds",
    "peaceful_diplomacy": "gfx/interface/goals/generic/r56_goal_generic_peaceful_diplomacy.dds",
    "foreign_diplomacy": "gfx/interface/goals/generic/r56_goal_generic_foreign_diplomacy.dds",
    "radar2": "gfx/interface/goals/generic/r56_goal_generic_radar2.dds",
    "positive_trade_gold": "gfx/interface/goals/generic/r56_goal_generic_positive_trade_relations_gold.dds",
}

TAGS = ["GBR", "LON", "CAN", "ZAF", "AST", "HRH", "IND", "ERO", "MDV", "JEY", "GGY", "GIB", "IRE", "POS"]

BADGE_SPECS = [
    ("lon_city_treasury", "LON", "banking", "br"),
    ("lon_thames_docks", "LON", "shipbuilding", "br"),
    ("lon_mayor_renaissance", "LON", "education", "br"),
    ("lon_city_guard", "LON", "city_chain_forts", "br"),
    ("gbr_new_commonwealth", "GBR", "double_research", "br"),
    ("gbr_jet_horizon", "GBR", "air_jet_new", "br"),
    ("gbr_atlantic_citadel", "GBR", "large_fleet", "br"),
    ("zaf_witwatersrand_gold", "ZAF", "extraction_gold", "br"),
    ("zaf_simons_town_fleet", "ZAF", "blue_navy", "br"),
    ("hrh_wheat_stamps", "HRH", "agriculture", "br"),
    ("hrh_outback_rangers", "HRH", "fortification", "br"),
    ("ero_publishing_state", "ERO", "propaganda", "br"),
    ("ero_tasman_escort", "ERO", "coastal_navy", "br"),
    ("mdv_ocean_freeport", "MDV", "shipbuilding", "br"),
    ("mdv_atoll_fleet", "MDV", "blue_navy", "br"),
    ("jey_offshore_trust", "JEY", "banking", "br"),
    ("jey_granite_bastion", "JEY", "fortification", "br"),
    ("ggy_glasshouse_port", "GGY", "agriculture", "br"),
    ("ggy_cornet_fortress", "GGY", "city_chain_forts", "br"),
    ("ggy_jersey_milk", "GGY", "positive_trade_gold", "br"),
    ("ggy_milk_empire", "GGY", "banking", "br"),
    ("gib_rock_tunnels", "GIB", "fortification", "br"),
    ("gib_force_h_bastion", "GIB", "large_fleet", "br"),
    ("gib_north_front_jet", "GIB", "air_jet_new", "br"),
    ("ire_shannon_hub", "IRE", "airport", "br"),
    ("ire_sovereign_shield", "IRE", "coastal_navy", "br"),
    ("pos_pirate_radio", "POS", "radio_development_2", "br"),
    ("pos_estuary_clearing", "POS", "banking", "br"),
    ("pos_haven_vault", "POS", "banking", "bl"),
    ("pos_sea_fortress", "POS", "fortification", "br"),
]

DUAL_PACT_SPECS = [
    ("pact_gbr_lon", "GBR", "LON", "peaceful_diplomacy"),
    ("pact_jey_ggy", "JEY", "GGY", "peaceful_diplomacy"),
    ("pact_ast_hrh", "AST", "HRH", "foreign_diplomacy"),
    ("pact_mdv_ind", "MDV", "IND", "peaceful_diplomacy"),
    ("pact_ire_lon", "IRE", "LON", "foreign_diplomacy"),
    ("pact_gib_gbr", "GIB", "GBR", "foreign_diplomacy"),
    ("pact_pos_gbr", "POS", "GBR", "peaceful_diplomacy"),
    ("pact_can_gbr", "CAN", "GBR", "foreign_diplomacy"),
    ("pact_zaf_gbr", "ZAF", "GBR", "foreign_diplomacy"),
]


class ImageBuf:
    """Floating-point RGBA image buffer in top-down row order."""

    def __init__(self, w: int, h: int, rgba: list[tuple[float, float, float, float]] | None = None):
        self.w = w
        self.h = h
        if rgba is None:
            self.px = [(0.0, 0.0, 0.0, 0.0)] * (w * h)
        else:
            self.px = list(rgba)

    def copy(self) -> "ImageBuf":
        return ImageBuf(self.w, self.h, self.px)

    def sample_bilinear(self, u: float, v: float) -> tuple[float, float, float, float]:
        x = u * (self.w - 1)
        y = v * (self.h - 1)
        x0 = max(0, min(self.w - 2, int(math.floor(x))))
        y0 = max(0, min(self.h - 2, int(math.floor(y))))
        fx = max(0.0, min(1.0, x - x0))
        fy = max(0.0, min(1.0, y - y0))
        p00 = self.px[y0 * self.w + x0]
        p10 = self.px[y0 * self.w + x0 + 1]
        p01 = self.px[(y0 + 1) * self.w + x0]
        p11 = self.px[(y0 + 1) * self.w + x0 + 1]
        out = []
        for c in range(4):
            top = p00[c] * (1.0 - fx) + p10[c] * fx
            bot = p01[c] * (1.0 - fx) + p11[c] * fx
            out.append(top * (1.0 - fy) + bot * fy)
        return (out[0], out[1], out[2], out[3])

    def blend_over_pixel(self, idx: int, src: tuple[float, float, float, float]):
        sr, sg, sb, sa = src
        if sa <= 0.0:
            return
        dr, dg, db, da = self.px[idx]
        if sa >= 1.0:
            self.px[idx] = (sr, sg, sb, 1.0)
            return
        out_a = sa + da * (1.0 - sa)
        if out_a <= 1e-6:
            self.px[idx] = (0.0, 0.0, 0.0, 0.0)
            return
        r = (sr * sa + dr * da * (1.0 - sa)) / out_a
        g = (sg * sa + dg * da * (1.0 - sa)) / out_a
        b = (sb * sa + db * da * (1.0 - sa)) / out_a
        self.px[idx] = (r, g, b, out_a)

    def downsample_2x(self) -> "ImageBuf":
        nw, nh = self.w // 2, self.h // 2
        out = ImageBuf(nw, nh)
        for y in range(nh):
            sy = y * 2
            for x in range(nw):
                sx = x * 2
                s00 = self.px[sy * self.w + sx]
                s10 = self.px[sy * self.w + sx + 1]
                s01 = self.px[(sy + 1) * self.w + sx]
                s11 = self.px[(sy + 1) * self.w + sx + 1]
                a = 0.25 * (s00[3] + s10[3] + s01[3] + s11[3])
                if a <= 1e-5:
                    out.px[y * nw + x] = (0.0, 0.0, 0.0, 0.0)
                else:
                    # Premultiplied average to avoid dark fringes
                    r = 0.25 * (s00[0] * s00[3] + s10[0] * s10[3] + s01[0] * s01[3] + s11[0] * s11[3]) / a
                    g = 0.25 * (s00[1] * s00[3] + s10[1] * s10[3] + s01[1] * s01[3] + s11[1] * s11[3]) / a
                    b = 0.25 * (s00[2] * s00[3] + s10[2] * s10[3] + s01[2] * s01[3] + s11[2] * s11[3]) / a
                    out.px[y * nw + x] = (min(1.0, r), min(1.0, g), min(1.0, b), min(1.0, a))
        return out


def decode_dds_centered_2x(rel_path: str, scale: float = 1.0, tint: tuple[float, float, float] | None = None) -> ImageBuf:
    p = MOD / rel_path
    hdr = p.read_bytes()[:20]
    dh, dw = struct.unpack("<II", hdr[12:20])
    res = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(p), "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
        capture_output=True,
        check=True,
    )
    raw = res.stdout
    src = ImageBuf(dw, dh)
    for i in range(dw * dh):
        o = i * 4
        r, g, b, a = raw[o] / 255.0, raw[o + 1] / 255.0, raw[o + 2] / 255.0, raw[o + 3] / 255.0
        if tint is not None:
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            r = r * 0.45 + lum * tint[0] * 0.65
            g = g * 0.45 + lum * tint[1] * 0.65
            b = b * 0.45 + lum * tint[2] * 0.65
        src.px[i] = (min(1.0, r), min(1.0, g), min(1.0, b), a)

    # Fit centered onto SW x SH canvas with optional scale
    dst = ImageBuf(SW, SH)
    tw = dw * 2.0 * scale
    th = dh * 2.0 * scale
    ox = (SW - tw) * 0.5
    oy = (SH - th) * 0.5
    for y in range(SH):
        v = (y - oy) / (th - 1.0) if th > 1 else 0.5
        if v < 0.0 or v > 1.0:
            continue
        for x in range(SW):
            u = (x - ox) / (tw - 1.0) if tw > 1 else 0.5
            if u < 0.0 or u > 1.0:
                continue
            dst.px[y * SW + x] = src.sample_bilinear(u, v)
    return dst


def load_flag_tga(tag: str) -> ImageBuf:
    b = (MOD / "gfx/flags" / f"{tag}.tga").read_bytes()
    idlen, imgtype = b[0], b[2]
    assert imgtype == 2, f"Unsupported TGA type {imgtype} for {tag}"
    w, h, bpp, desc = struct.unpack("<HHBB", b[12:18])
    assert bpp == 32, f"Expected 32bpp for {tag}"
    top_down = bool(desc & 0x20)
    alpha_bits = desc & 0x0F
    data_offset = 18 + idlen
    # Detect if alpha channel is completely zero (e.g. desc=0x00)
    raw_alphas = b[data_offset + 3: data_offset + w * h * 4: 4]
    force_opaque = (alpha_bits == 0) or (max(raw_alphas) == 0)
    px = [(0.0, 0.0, 0.0, 1.0)] * (w * h)
    for row in range(h):
        src_row = row if top_down else (h - 1 - row)
        row_off = data_offset + row * w * 4
        dst_off = src_row * w
        for col in range(w):
            o = row_off + col * 4
            bl, gr, rd, al = b[o], b[o + 1], b[o + 2], b[o + 3]
            a = 1.0 if force_opaque else (al / 255.0)
            px[dst_off + col] = (rd / 255.0, gr / 255.0, bl / 255.0, a)
    return ImageBuf(w, h, px)


def write_tga_96x88(img: ImageBuf, out_path: Path):
    """Write 96x88 32bpp uncompressed BGRA bottom-up TGA matching HOI4 goals."""
    assert img.w == W and img.h == H
    out_path.parent.mkdir(parents=True, exist_ok=True)
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, W, H, 32, 0x08)
    body = bytearray(W * H * 4)
    idx = 0
    for y in range(H - 1, -1, -1):  # bottom-up
        row_start = y * W
        for x in range(W):
            r, g, b, a = img.px[row_start + x]
            body[idx] = max(0, min(255, int(round(b * 255.0))))
            body[idx + 1] = max(0, min(255, int(round(g * 255.0))))
            body[idx + 2] = max(0, min(255, int(round(r * 255.0))))
            body[idx + 3] = max(0, min(255, int(round(a * 255.0))))
            idx += 4
    out_path.write_bytes(header + bytes(body))


def shield_sdf(nx: float, ny: float) -> float:
    """Signed distance-like value for a classic HOI4 heater shield in [-1, 1]^2 (negative inside)."""
    ax = abs(nx)
    # Top arched edge slightly curved down at center? Classic slight arch: top_y = -0.92 + 0.06*(1-nx^2)
    top_edge = -0.94 + 0.05 * (nx * nx)
    if ny < 0.0:
        # Upper half: straight slight-taper sides
        half_w = 0.94 - 0.03 * (ny + 1.0)
        dx = ax - half_w
        dy = top_edge - ny
        if dy > 0 and dx > 0:
            return math.hypot(dx, dy)
        return max(dx, dy)
    else:
        # Lower pointed Gothic curve narrowing toward (0, 1.02)
        t = min(1.2, ny / 1.02)
        half_w = max(0.0, 0.91 * (1.0 - (t ** 1.65)))
        if t <= 1.0:
            # Approximate Euclidean distance smoothly via slope scaling
            return (ax - half_w) * 0.85
        return math.hypot(ax, ny - 1.02)


def stamp_shield(
    canvas: ImageBuf,
    flag: ImageBuf,
    cx: float,
    cy: float,
    half_w: float,
    half_h: float,
    tilt_deg: float = 0.0,
    gold_color: tuple[float, float, float] = (0.86, 0.69, 0.30),
    wave_amp: float = 0.07,
):
    """Draw drop shadow + metallic beveled heater shield filled with wave-shaded flag."""
    ang = math.radians(-tilt_deg)
    ca, sa = math.cos(ang), math.sin(ang)

    pad = int(max(half_w, half_h) * 1.55) + 12
    x0 = max(0, int(cx - pad))
    x1 = min(canvas.w - 1, int(cx + pad))
    y0 = max(0, int(cy - pad))
    y1 = min(canvas.h - 1, int(cy + pad))

    # Pass 1: Soft dark drop shadow offset slightly down-right
    sh_ox, sh_oy = 3.5, 5.0
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx = (x - (cx + sh_ox))
            dy = (y - (cy + sh_oy))
            rx = (dx * ca - dy * sa) / half_w
            ry = (dx * sa + dy * ca) / half_h
            d = shield_sdf(rx, ry)
            if d < 0.22:
                s_alpha = max(0.0, min(1.0, (0.22 - d) / 0.22)) * 0.55
                canvas.blend_over_pixel(y * canvas.w + x, (0.04, 0.04, 0.05, s_alpha))

    # Pass 2: Crisp dark outer rim + metallic beveled gold frame + shaded flag interior
    rim_outer = 0.14
    rim_gold = 0.10
    rim_inner = -0.02
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx = x - cx
            dy = y - cy
            rx = (dx * ca - dy * sa) / half_w
            ry = (dx * sa + dy * ca) / half_h
            d = shield_sdf(rx, ry)
            if d > rim_outer:
                continue
            aa = max(0.0, min(1.0, (rim_outer - d) * 18.0))
            if d > rim_gold:
                # Dark bronze outline
                col = (0.14, 0.10, 0.06, aa)
            elif d > rim_inner:
                # Metallic beveled gold highlight from upper-left
                bevel_dir = (-rx * 0.55 - ry * 0.65)
                lit = 0.85 + 0.35 * bevel_dir
                r = min(1.0, max(0.15, gold_color[0] * lit))
                g = min(1.0, max(0.10, gold_color[1] * lit))
                b = min(1.0, max(0.05, gold_color[2] * lit))
                col = (r, g, b, aa)
            else:
                # Interior flag with cloth wave + inner vignette
                u = max(0.0, min(1.0, (rx + 0.94) / 1.88))
                v = max(0.0, min(1.0, (ry + 0.94) / 1.96))
                fr, fg, fb, _fa = flag.sample_bilinear(u, v)
                wave = 1.0 + wave_amp * math.sin(u * 6.5 - v * 2.2) - 0.10 * ry - 0.08 * (rx * rx)
                # Subtle inner bevel shadow near edge
                edge_shadow = max(0.74, min(1.0, (-d) * 9.0))
                shade = wave * edge_shadow
                col = (
                    min(1.0, max(0.0, fr * shade)),
                    min(1.0, max(0.0, fg * shade)),
                    min(1.0, max(0.0, fb * shade)),
                    1.0,
                )
            canvas.blend_over_pixel(y * canvas.w + x, col)


def add_anomaly_aura(canvas: ImageBuf, cx: float, cy: float, radius: float):
    """Blend a crisp teal-cyan & gold Fallen-Empire energy ring behind radar."""
    for y in range(canvas.h):
        for x in range(canvas.w):
            dist = math.hypot(x - cx, y - cy)
            band = math.exp(-((dist - radius) ** 2) / (2.0 * (radius * 0.22) ** 2))
            core = math.exp(-(dist ** 2) / (2.0 * (radius * 0.65) ** 2)) * 0.28
            glow = min(1.0, band * 0.68 + core)
            if glow > 0.02:
                # Cyan-teal aura with gold shimmer near inner ring
                col = (0.18 + 0.32 * core, 0.85, 0.92, glow * 0.65)
                canvas.blend_over_pixel(y * canvas.w + x, col)


def stamp_center_gold_rivet(canvas: ImageBuf, cx: float, cy: float, r: float):
    for y in range(max(0, int(cy - r - 4)), min(canvas.h, int(cy + r + 5))):
        for x in range(max(0, int(cx - r - 4)), min(canvas.w, int(cx + r + 5))):
            d = math.hypot(x - cx, y - cy)
            if d <= r + 1.8:
                aa = max(0.0, min(1.0, (r + 1.8 - d) * 0.9))
                if d > r - 2.0:
                    col = (0.16, 0.11, 0.06, aa)
                else:
                    nx = (x - cx) / r
                    ny = (y - cy) / r
                    shine = 1.0 - 0.35 * nx - 0.45 * ny
                    col = (min(1.0, 0.92 * shine), min(1.0, 0.76 * shine), min(1.0, 0.34 * shine), aa)
                canvas.blend_over_pixel(y * canvas.w + x, col)


def write_png_rgb(rgb_bytes: bytes, w: int, h: int, path: Path):
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    rows = []
    stride = w * 3
    for y in range(h):
        rows.append(b"\x00" + rgb_bytes[y * stride: (y + 1) * stride])
    raw = zlib.compress(b"".join(rows), 6)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


# Minimal 5x7 ASCII font for preview sheet labels
FONT5X7 = {
    "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "B": [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
    "C": [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
    "D": [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
    "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    "G": [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F],
    "H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "I": [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "J": [0x07, 0x02, 0x02, 0x02, 0x12, 0x12, 0x0C],
    "K": [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
    "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
    "N": [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
    "O": [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
    "Q": [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
    "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    "U": [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "V": [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
    "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
    "X": [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
    "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
    "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "2": [0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F],
    "3": [0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E],
    "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
    "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    "6": [0x0E, 0x10, 0x10, 0x1E, 0x11, 0x11, 0x0E],
    "7": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
    "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
    "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x01, 0x0E],
    "_": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F],
    " ": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
}


def draw_text(buf: bytearray, bw: int, bh: int, x0: int, y0: int, text: str, rgb=(220, 224, 230)):
    cx = x0
    for ch in text.upper():
        glyph = FONT5X7.get(ch, FONT5X7[" "])
        for ry in range(7):
            py = y0 + ry
            if 0 <= py < bh:
                bits = glyph[ry]
                for rx in range(5):
                    if bits & (1 << (4 - rx)):
                        px = cx + rx
                        if 0 <= px < bw:
                            o = (py * bw + px) * 3
                            buf[o], buf[o + 1], buf[o + 2] = rgb
        cx += 6


def build_contact_sheet(rendered: list[tuple[str, ImageBuf]]):
    cols = 9
    rows = math.ceil(len(rendered) / cols)
    cell_w, cell_h = 138, 120
    pw, ph = cols * cell_w, rows * cell_h
    rgb = bytearray([30, 36, 43] * (pw * ph))  # #1e242b dark HOI4 slate
    for idx, (label, img) in enumerate(rendered):
        col = idx % cols
        row = idx // cols
        cx0 = col * cell_w
        cy0 = row * cell_h
        # Subtle cell border
        for x in range(cx0, cx0 + cell_w):
            for y in (cy0, cy0 + cell_h - 1):
                o = (y * pw + x) * 3
                rgb[o], rgb[o + 1], rgb[o + 2] = 48, 56, 66
        for y in range(cy0, cy0 + cell_h):
            for x in (cx0, cx0 + cell_w - 1):
                o = (y * pw + x) * 3
                rgb[o], rgb[o + 1], rgb[o + 2] = 48, 56, 66

        ix0 = cx0 + (cell_w - W) // 2
        iy0 = cy0 + 8
        for y in range(H):
            for x in range(W):
                sr, sg, sb, sa = img.px[y * W + x]
                o = ((iy0 + y) * pw + (ix0 + x)) * 3
                br, bg, bb = rgb[o] / 255.0, rgb[o + 1] / 255.0, rgb[o + 2] / 255.0
                rgb[o] = int(round((sr * sa + br * (1.0 - sa)) * 255.0))
                rgb[o + 1] = int(round((sg * sa + bg * (1.0 - sa)) * 255.0))
                rgb[o + 2] = int(round((sb * sa + bb * (1.0 - sa)) * 255.0))

        short = label.replace("BSM_cw_", "")
        if len(short) > 21:
            short = short[:21]
        draw_text(rgb, pw, ph, cx0 + 6, cy0 + 102, short)
    write_png_rgb(bytes(rgb), pw, ph, PREVIEW_PNG)


def emit_gfx_files(manifest: list[tuple[str, str]]):
    main_lines = ["spriteTypes = {"]
    shine_lines = ["spriteTypes = {"]
    for sprite_name, rel_tex in manifest:
        main_lines.append("  SpriteType = {")
        main_lines.append(f'    name = "{sprite_name}"')
        main_lines.append(f'    texturefile = "{rel_tex}"')
        main_lines.append("  }")

        shine_lines.append("  SpriteType = {")
        shine_lines.append(f'    name = "{sprite_name}_shine"')
        shine_lines.append(f'    texturefile = "{rel_tex}"')
        shine_lines.append('    effectFile = "gfx/FX/buttonstate.lua"')
        for rot in ("-90.0", "90.0"):
            shine_lines.append("    animation = {")
            shine_lines.append(f'      animationmaskfile = "{rel_tex}"')
            shine_lines.append('      animationtexturefile = "gfx/interface/goals/shine_overlay.dds"')
            shine_lines.append(f"      animationrotation = {rot}")
            shine_lines.append("      animationlooping = no")
            shine_lines.append("      animationtime = 0.75")
            shine_lines.append("      animationdelay = 0")
            shine_lines.append('      animationblendmode = "add"')
            shine_lines.append('      animationtype = "scrolling"')
            shine_lines.append("      animationrotationoffset = { x = 0.0 y = 0.0 }")
            shine_lines.append("      animationtexturescale = { x = 1.0 y = 1.0 }")
            shine_lines.append("    }")
        shine_lines.append("    legacy_lazy_load = no")
        shine_lines.append("  }")

    main_lines.append("}")
    shine_lines.append("}")
    GFX_MAIN.write_text("\n".join(main_lines) + "\n", encoding="utf-8")
    GFX_SHINE.write_text("\n".join(shine_lines) + "\n", encoding="utf-8")


def main():
    flags = {tag: load_flag_tga(tag) for tag in TAGS}
    bases_crest = decode_dds_centered_2x(BASE_DDS["constitution"], scale=1.03, tint=(0.95, 0.80, 0.45))
    bases_cache = {k: decode_dds_centered_2x(v, scale=0.98) for k, v in BASE_DDS.items()}

    manifest: list[tuple[str, str]] = []
    rendered: list[tuple[str, ImageBuf]] = []

    # 1. Crest icons (14 nations)
    for tag in TAGS:
        buf = bases_crest.copy()
        stamp_shield(buf, flags[tag], cx=SW * 0.5, cy=SH * 0.49, half_w=42.0, half_h=45.0, tilt_deg=0.0)
        final = buf.downsample_2x()
        fname = f"BSM_cw_{tag.lower()}_charter.tga"
        rel_tex = f"gfx/interface/goals/bsm_cw/{fname}"
        write_tga_96x88(final, OUT_DIR / fname)
        manifest.append((f"GFX_BSM_cw_{tag.lower()}_charter", rel_tex))
        rendered.append((fname[:-4], final))

    # 2. Badge motif icons (26 landmarks)
    for slug, tag, base_key, corner in BADGE_SPECS:
        buf = bases_cache[base_key].copy()
        cx = SW * 0.72 if corner == "br" else SW * 0.28
        cy = SH * 0.72
        stamp_shield(buf, flags[tag], cx=cx, cy=cy, half_w=30.0, half_h=30.0, tilt_deg=0.0)
        final = buf.downsample_2x()
        fname = f"BSM_cw_{slug}.tga"
        rel_tex = f"gfx/interface/goals/bsm_cw/{fname}"
        write_tga_96x88(final, OUT_DIR / fname)
        manifest.append((f"GFX_BSM_cw_{slug}", rel_tex))
        rendered.append((fname[:-4], final))

    # 3. Dual pact icons (9 bilateral accords)
    for slug, t1, t2, base_key in DUAL_PACT_SPECS:
        buf = decode_dds_centered_2x(BASE_DDS[base_key], scale=1.02, tint=(0.88, 0.80, 0.62))
        stamp_shield(buf, flags[t1], cx=SW * 0.34, cy=SH * 0.52, half_w=32.0, half_h=34.0, tilt_deg=-8.0)
        stamp_shield(buf, flags[t2], cx=SW * 0.66, cy=SH * 0.52, half_w=32.0, half_h=34.0, tilt_deg=8.0)
        stamp_center_gold_rivet(buf, cx=SW * 0.50, cy=SH * 0.68, r=10.5)
        final = buf.downsample_2x()
        fname = f"BSM_cw_{slug}.tga"
        rel_tex = f"gfx/interface/goals/bsm_cw/{fname}"
        write_tga_96x88(final, OUT_DIR / fname)
        manifest.append((f"GFX_BSM_cw_{slug}", rel_tex))
        rendered.append((fname[:-4], final))

    # 4. Anomaly watch icons (14 Fallen Empire crisis detectors)
    radar_base = bases_cache["radar2"]
    for tag in TAGS:
        buf = ImageBuf(SW, SH)
        add_anomaly_aura(buf, cx=SW * 0.48, cy=SH * 0.44, radius=56.0)
        for i in range(SW * SH):
            buf.blend_over_pixel(i, radar_base.px[i])
        stamp_shield(
            buf,
            flags[tag],
            cx=SW * 0.72,
            cy=SH * 0.72,
            half_w=30.0,
            half_h=30.0,
            gold_color=(0.35, 0.82, 0.86),
        )
        final = buf.downsample_2x()
        fname = f"BSM_cw_{tag.lower()}_anomaly.tga"
        rel_tex = f"gfx/interface/goals/bsm_cw/{fname}"
        write_tga_96x88(final, OUT_DIR / fname)
        manifest.append((f"GFX_BSM_cw_{tag.lower()}_anomaly", rel_tex))
        rendered.append((fname[:-4], final))

    emit_gfx_files(manifest)
    build_contact_sheet(rendered)
    print(f"Generated {len(manifest)} TGA icons in {OUT_DIR.relative_to(ROOT)}")
    print(f"Wrote {GFX_MAIN.relative_to(ROOT)} and {GFX_SHINE.relative_to(ROOT)}")
    print(f"Wrote preview contact sheet: {PREVIEW_PNG}")


if __name__ == "__main__":
    main()
