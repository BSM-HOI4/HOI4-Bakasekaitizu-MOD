"""Deterministic local image operations: matting, toning, HOI4 backgrounds, framing, BSM retro quantization, advisor cards, and DDS/PNG/TGA codecs."""

from __future__ import annotations

import io
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

from .cache import atomic_write_bytes
from .models import FramingSpec, GradingSpec
from .presets import BACKGROUND_GRADIENTS, NEUTRAL_MATTE_RGB

NATIVE_SIZE = (156, 210)
MASTER_SIZE = (624, 840)  # Exact 4x of NATIVE_SIZE
ADVISOR_SIZE = (65, 67)
BSM_RETRO_SIZE = (104, 140)
MIP_FLAG, MIP_CAPS = 0x20000, 0x400008


def _flattened_pixels(image: Image.Image) -> list[tuple[int, ...]]:
    if hasattr(image, "get_flattened_data"):
        return list(image.get_flattened_data())
    return list(image.getdata())


def load_image_rgba(path: Path | str) -> Image.Image:
    """Open an image file with EXIF orientation normalization and convert to RGBA."""
    with Image.open(path) as img:
        normalized = ImageOps.exif_transpose(img)
        return normalized.convert("RGBA")


def inspect_source(image: Image.Image) -> dict[str, Any]:
    """Measure source dimensions, grayscale status, mean chroma, and transparency."""
    rgba = image.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.uint8)
    alpha = arr[:, :, 3]
    visible = alpha > 16
    if not np.any(visible):
        visible = np.ones(alpha.shape, dtype=bool)
    rgb = arr[:, :, :3][visible].astype(np.float32)
    chroma = np.max(rgb, axis=1) - np.min(rgb, axis=1)
    mean_chroma = float(np.mean(chroma))
    p95_chroma = float(np.percentile(chroma, 95))
    min_alpha = int(alpha.min())
    max_alpha = int(alpha.max())
    transparent_ratio = float(np.mean(alpha < 16))
    return {
        "width": int(rgba.width),
        "height": int(rgba.height),
        "aspect_ratio": round(rgba.width / max(1, rgba.height), 4),
        "mean_chroma": round(mean_chroma, 3),
        "p95_chroma": round(p95_chroma, 3),
        "is_grayscale": bool(mean_chroma < 6.0 and p95_chroma < 14.0),
        "min_alpha": min_alpha,
        "max_alpha": max_alpha,
        "transparent_ratio": round(transparent_ratio, 4),
        "has_meaningful_alpha": bool(transparent_ratio >= 0.08),
    }


def crop_portrait(
    image: Image.Image,
    crop_box: tuple[float, float, float, float] | None = None,
) -> Image.Image:
    """Apply optional normalized crop_box=(x0, y0, x1, y1)."""
    if crop_box is None:
        return image.copy()
    w, h = image.size
    x0 = max(0, min(w - 1, int(round(crop_box[0] * w))))
    y0 = max(0, min(h - 1, int(round(crop_box[1] * h))))
    x1 = max(x0 + 1, min(w, int(round(crop_box[2] * w))))
    y1 = max(y0 + 1, min(h, int(round(crop_box[3] * h))))
    return image.crop((x0, y0, x1, y1))


def decontaminate_edges(rgba_img: Image.Image, radius: int = 5) -> Image.Image:
    """Propagate opaque core RGB outward across semi-transparent edges to prevent halos."""
    arr = np.asarray(rgba_img.convert("RGBA"), dtype=np.uint8).copy()
    alpha = arr[:, :, 3]
    rgb = arr[:, :, :3].astype(np.float32)

    known = alpha >= 245
    if not np.any(known) or np.all(known):
        return Image.fromarray(arr, mode="RGBA")

    fg_rgb = rgb.copy()
    known_mask = known.copy()
    shifts = [
        (-1, 0, 1.0),
        (1, 0, 1.0),
        (0, -1, 1.0),
        (0, 1, 1.0),
        (-1, -1, 0.707),
        (-1, 1, 0.707),
        (1, -1, 0.707),
        (1, 1, 0.707),
    ]
    h, w = alpha.shape
    for _ in range(max(1, radius)):
        need = ~known_mask
        if not np.any(need):
            break
        accum = np.zeros((h, w, 3), dtype=np.float32)
        weights = np.zeros((h, w), dtype=np.float32)
        for dy, dx, wt in shifts:
            src_y0 = max(0, -dy)
            src_y1 = h - max(0, dy)
            dst_y0 = max(0, dy)
            dst_y1 = h - max(0, -dy)
            src_x0 = max(0, -dx)
            src_x1 = w - max(0, dx)
            dst_x0 = max(0, dx)
            dst_x1 = w - max(0, -dx)

            k_slice = known_mask[src_y0:src_y1, src_x0:src_x1]
            w_slice = k_slice.astype(np.float32) * wt
            accum[dst_y0:dst_y1, dst_x0:dst_x1] += (
                fg_rgb[src_y0:src_y1, src_x0:src_x1] * w_slice[:, :, None]
            )
            weights[dst_y0:dst_y1, dst_x0:dst_x1] += w_slice

        update = need & (weights > 0)
        if not np.any(update):
            break
        fg_rgb[update] = accum[update] / weights[update, None]
        known_mask |= update

    edge_band = (alpha > 0) & (alpha < 245) & known_mask
    # Blend near 245 so core-to-edge transition has zero hard seam, while low-alpha pixels get full fg_rgb.
    keep_orig = np.clip((alpha.astype(np.float32) - 205.0) / 40.0, 0.0, 1.0)
    blended = fg_rgb * (1.0 - keep_orig[:, :, None]) + rgb * keep_orig[:, :, None]
    arr[:, :, :3][edge_band] = np.clip(np.round(blended[edge_band]), 0, 255).astype(np.uint8)
    # Zero RGB on fully transparent pixels to keep PNGs clean and compressible.
    arr[:, :, :3][alpha == 0] = 0
    return Image.fromarray(arr, mode="RGBA")


def _vectorized_border_flood(
    bg_candidate: np.ndarray,
    seed_mask: np.ndarray,
) -> np.ndarray:
    """Fast 4-connected flood-fill from seed_mask constrained to bg_candidate."""
    mask = seed_mask & bg_candidate
    while True:
        expanded = mask.copy()
        expanded[1:] |= mask[:-1]
        expanded[:-1] |= mask[1:]
        expanded[:, 1:] |= mask[:, :-1]
        expanded[:, :-1] |= mask[:, 1:]
        next_mask = expanded & bg_candidate
        if np.array_equal(next_mask, mask):
            return mask
        mask = next_mask


def _build_border_background_field(arr_rgb: np.ndarray) -> tuple[np.ndarray, float]:
    """Estimate row-adaptive studio background RGB field from image borders."""
    h, w, _ = arr_rgb.shape
    strip_w = max(3, min(12, int(round(w * 0.035))))
    strip_h = max(3, min(12, int(round(h * 0.035))))
    y_inset = min(3, max(0, h // 40))
    x_inset = min(3, max(0, w // 40))

    top_strip = arr_rgb[y_inset : min(h, y_inset + strip_h), x_inset : max(x_inset + 1, w - x_inset), :]
    top_med = np.median(top_strip.reshape(-1, 3), axis=0)
    top_diffs = np.linalg.norm(top_strip - top_med[None, None, :], axis=2)
    top_mad = float(np.median(top_diffs))

    left_rows = np.median(arr_rgb[:, x_inset : min(w, x_inset + strip_w), :], axis=1)
    right_rows = np.median(arr_rgb[:, max(0, w - x_inset - strip_w) : max(1, w - x_inset), :], axis=1)

    def clean_side(side_rows: np.ndarray) -> np.ndarray:
        out = side_rows.copy()
        ref = out[0].copy()
        stopped = False
        last_valid = out[0].copy()
        for y in range(h):
            if stopped:
                out[y] = last_valid
                continue
            step = float(np.linalg.norm(out[y] - ref))
            # Allow gradual studio vertical lighting shifts, stop if coat/shoulder enters border.
            if y > int(h * 0.55) and step > 28.0:
                stopped = True
                out[y] = last_valid
            elif y > 5 and step > 45.0:
                stopped = True
                out[y] = last_valid
            else:
                ref = 0.75 * ref + 0.25 * out[y]
                last_valid = out[y]
        # Box-smooth vertically to suppress border noise.
        kernel = min(15, max(3, h // 18))
        pad = kernel // 2
        padded = np.pad(out, ((pad, pad), (0, 0)), mode="edge")
        smoothed = np.zeros_like(out)
        for idx in range(kernel):
            smoothed += padded[idx : idx + h]
        return smoothed / float(kernel)

    left_curve = clean_side(left_rows)
    right_curve = clean_side(right_rows)

    x_frac = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
    bg_field = left_curve[:, None, :] * (1.0 - x_frac) + right_curve[:, None, :] * x_frac
    # Blend in top_med at the very top rows.
    top_weight = np.clip(1.0 - np.arange(h, dtype=np.float32) / max(1.0, strip_h * 2.0), 0.0, 1.0)[:, None, None]
    bg_field = bg_field * (1.0 - 0.35 * top_weight) + top_med[None, None, :] * (0.35 * top_weight)
    return bg_field, max(1.5, top_mad)


def _border_matte_cutout(
    image: Image.Image,
    *,
    fixed_backdrop_rgb: tuple[int, int, int] | None = None,
    tolerance: float | None = None,
) -> Image.Image:
    """Remove studio or neutral matte background via edge-gated vectorized border flood-fill."""
    rgba = image.convert("RGBA")
    orig_w, orig_h = rgba.size
    max_dim = 360
    scale = min(1.0, max_dim / max(orig_w, orig_h))
    work_w = max(16, int(round(orig_w * scale)))
    work_h = max(16, int(round(orig_h * scale)))
    work = rgba.resize((work_w, work_h), Image.Resampling.BILINEAR) if scale < 1.0 else rgba

    rgb = np.asarray(work, dtype=np.float32)[:, :, :3]
    if fixed_backdrop_rgb is not None:
        corner = np.concatenate(
            [
                rgb[2 : max(4, work_h // 18), 2 : max(4, work_w // 12)].reshape(-1, 3),
                rgb[2 : max(4, work_h // 18), -max(4, work_w // 12) : -2].reshape(-1, 3),
            ],
            axis=0,
        )
        corner_med = np.median(corner, axis=0)
        target = np.asarray(fixed_backdrop_rgb, dtype=np.float32)
        if float(np.linalg.norm(corner_med - target)) < 32.0:
            bg_field = np.broadcast_to(corner_med[None, None, :], rgb.shape).copy()
        else:
            bg_field = np.broadcast_to(target[None, None, :], rgb.shape).copy()
        tol_hard = float(tolerance if tolerance is not None else 24.0)
        tol_soft = tol_hard + 12.0
    else:
        bg_field, mad = _build_border_background_field(rgb)
        base_tol = max(12.0, min(22.0, mad * 2.5 + 9.0))
        tol_hard = float(tolerance if tolerance is not None else base_tol)
        tol_soft = tol_hard + 9.0

    dist = np.linalg.norm(rgb - bg_field, axis=2)

    # Edge-barrier guard stops flood-fill from bleeding across sharp face/ear/collar contours.
    gx = np.linalg.norm(np.diff(rgb, axis=1, prepend=rgb[:, :1]), axis=2)
    gy = np.linalg.norm(np.diff(rgb, axis=0, prepend=rgb[:1, :]), axis=2)
    grad = np.maximum(gx, gy)
    edge_limit = 16.0 if fixed_backdrop_rgb is not None else 14.0

    seed = np.zeros((work_h, work_w), dtype=bool)
    seed[:6, :] = True
    seed[: int(work_h * 0.65), :6] = True
    seed[: int(work_h * 0.65), -6:] = True

    hard_bg = _vectorized_border_flood((dist <= tol_hard) & (grad <= edge_limit), seed)

    # Clear thin outer photo bezel (<= 3px) only where adjacent interior pixel is confirmed background.
    if work_h > 8 and work_w > 8:
        hard_bg[:3, :] |= hard_bg[3:4, :]
        upper_h = int(work_h * 0.65)
        hard_bg[:upper_h, :3] |= hard_bg[:upper_h, 3:4]
        hard_bg[:upper_h, -3:] |= hard_bg[:upper_h, -4:-3]

    # Soft boundary band adjacent to hard_bg where dist is within tol_soft.
    soft_band = _vectorized_border_flood(dist <= tol_soft, hard_bg) & (~hard_bg)

    alpha = np.full((work_h, work_w), 255.0, dtype=np.float32)
    alpha[hard_bg] = 0.0
    if np.any(soft_band):
        alpha[soft_band] = np.clip(
            (dist[soft_band] - tol_hard) / max(1.0, tol_soft - tol_hard) * 255.0,
            0.0,
            255.0,
        )

    alpha_img = Image.fromarray(np.round(alpha).astype(np.uint8), mode="L")
    if (work_w, work_h) != (orig_w, orig_h):
        alpha_img = alpha_img.resize((orig_w, orig_h), Image.Resampling.BILINEAR)
    alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(radius=0.65))

    result = rgba.copy()
    result.putalpha(alpha_img)
    return decontaminate_edges(result, radius=6)


def local_remove_background(image: Image.Image, engine: str = "auto") -> tuple[Image.Image, str]:
    """Extract foreground portrait locally, returning (cutout_rgba, method_used)."""
    info = inspect_source(image)
    if info["has_meaningful_alpha"]:
        return decontaminate_edges(image.convert("RGBA"), radius=5), "existing_alpha"

    if engine in ("auto", "rembg"):
        try:
            import rembg  # type: ignore[import-not-found]

            removed = rembg.remove(image.convert("RGBA")).convert("RGBA")
            return decontaminate_edges(removed, radius=5), "rembg"
        except ImportError:
            if engine == "rembg":
                raise RuntimeError("rembg engine requested but `rembg` package is not installed.")

    return _border_matte_cutout(image), "border_matte"


def extract_matte_from_backdrop(
    image: Image.Image,
    *,
    backdrop_rgb: tuple[int, int, int] = NEUTRAL_MATTE_RGB,
    tolerance: float = 28.0,
) -> Image.Image:
    """Remove known neutral studio backdrop (#9a9688) after cutout_first stylization."""
    return _border_matte_cutout(
        image,
        fixed_backdrop_rgb=backdrop_rgb,
        tolerance=tolerance,
    )


def transfer_alpha_mask(stylized: Image.Image, cutout_rgba: Image.Image) -> Image.Image:
    """Transfer stage-2 cutout alpha mask onto stylized RGB output."""
    stylized_rgba = stylized.convert("RGBA")
    alpha = cutout_rgba.convert("RGBA").getchannel("A")
    if alpha.size != stylized_rgba.size:
        alpha = alpha.resize(stylized_rgba.size, Image.Resampling.LANCZOS)
    out = stylized_rgba.copy()
    out.putalpha(alpha)
    return decontaminate_edges(out, radius=5)


def composite_on_neutral_matte(
    cutout_rgba: Image.Image,
    *,
    canvas_size: tuple[int, int] = (768, 1024),
    matte_rgb: tuple[int, int, int] = NEUTRAL_MATTE_RGB,
) -> Image.Image:
    """Place a cutout onto a clean 3:4 neutral studio matte before Genspark stylization."""
    fg = cutout_rgba.convert("RGBA")
    cw, ch = canvas_size
    canvas = Image.new("RGBA", canvas_size, (*matte_rgb, 255))

    alpha = np.asarray(fg.getchannel("A"))
    ys, xs = np.where(alpha > 20)
    if len(xs) == 0:
        return canvas
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    cropped = fg.crop((x0, y0, x1, y1))

    target_h = int(round(ch * 0.90))
    scale = min(cw * 0.94 / max(1, cropped.width), target_h / max(1, cropped.height))
    new_w = max(1, int(round(cropped.width * scale)))
    new_h = max(1, int(round(cropped.height * scale)))
    resized = cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)

    paste_x = (cw - new_w) // 2
    paste_y = ch - new_h
    canvas.paste(resized, (paste_x, paste_y), resized.getchannel("A"))
    return canvas


def _soft_painterly_smooth(rgb_f: np.ndarray, strength: float = 0.28) -> np.ndarray:
    """Edge-aware 3x3 bilateral-style smoothing on float32 RGB [0, 255] without OpenCV."""
    h, w, _ = rgb_f.shape
    lum = 0.299 * rgb_f[:, :, 0] + 0.587 * rgb_f[:, :, 1] + 0.114 * rgb_f[:, :, 2]
    padded_rgb = np.pad(rgb_f, ((1, 1), (1, 1), (0, 0)), mode="edge")
    padded_lum = np.pad(lum, ((1, 1), (1, 1)), mode="edge")

    accum = np.zeros_like(rgb_f)
    wsum = np.zeros((h, w), dtype=np.float32)
    sigma_r2 = 2.0 * (18.0 ** 2)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            spatial = 1.0 if (dy == 0 and dx == 0) else (0.7 if dy == 0 or dx == 0 else 0.5)
            nbr_rgb = padded_rgb[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]
            nbr_lum = padded_lum[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]
            diff2 = (nbr_lum - lum) ** 2
            wt = spatial * np.exp(-diff2 / sigma_r2)
            accum += nbr_rgb * wt[:, :, None]
            wsum += wt

    smoothed = accum / np.maximum(wsum[:, :, None], 1e-6)
    return rgb_f * (1.0 - strength) + smoothed * strength


def local_colorize_portrait(image: Image.Image, style_preset: str) -> tuple[Image.Image, str]:
    """Deterministic luminance-preserving historical portrait colorization & subtle painterly pass."""
    rgba = image.convert("RGBA")
    if style_preset == "passthrough":
        return rgba, "passthrough"

    info = inspect_source(rgba)
    arr = np.asarray(rgba, dtype=np.float32)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]

    if not info["is_grayscale"]:
        if style_preset in ("hoi4_vanilla", "hoi4_kaiserreich", "hoi4_dark_command"):
            painted = _soft_painterly_smooth(rgb, strength=0.22)
            out = arr.copy()
            out[:, :, :3] = np.clip(np.round(painted), 0, 255)
            return Image.fromarray(out.astype(np.uint8), mode="RGBA"), "local_painterly_preserve"
        return rgba, "already_color"

    h, w, _ = arr.shape
    fg = alpha > 20
    if not np.any(fg):
        fg = np.ones((h, w), dtype=bool)
    ys, xs = np.where(fg)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    fg_w = max(1, x1 - x0)
    fg_h = max(1, y1 - y0)

    # Find upper-half horizontal center of mass so asymmetric shoulders don't shift face center.
    upper_fg = fg & (np.arange(h)[:, None] <= y0 + int(0.48 * fg_h))
    if np.any(upper_fg):
        _, uxs = np.where(upper_fg)
        cx = float(np.mean(uxs))
    else:
        cx = 0.5 * (x0 + x1)

    has_cutout = not np.all(fg)
    cy = y0 + (0.37 if has_cutout else 0.38) * fg_h
    rx = max(8.0, (0.28 if has_cutout else 0.20) * fg_w)
    ry = max(10.0, (0.28 if has_cutout else 0.23) * fg_h)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ellip = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    face_spatial = np.exp(-0.5 * np.power(ellip, 1.6))

    lum = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    # Gate skin away from dark hair/beard and away from bright white collars below chin.
    skin_lum_gate = np.clip((lum - 0.19) / 0.16, 0.0, 1.0) * np.clip((0.95 - lum) / 0.12, 0.0, 1.0)
    above_collar = np.clip(((y0 + (0.67 if has_cutout else 0.62) * fg_h) - yy) / max(1.0, 0.09 * fg_h), 0.0, 1.0)
    skin_w = face_spatial * skin_lum_gate * above_collar

    # Subtle cheek warmth in midtones.
    midtone_bell = np.sin(np.pi * np.clip(lum, 0.0, 1.0))
    skin_mult = np.stack(
        [
            1.11 + 0.05 * midtone_bell,
            0.94 + 0.01 * midtone_bell,
            0.79 - 0.02 * midtone_bell,
        ],
        axis=2,
    )
    # Normalize RGB multipliers so Rec.601 luminance stays faithful to source.
    skin_l_norm = (
        0.299 * skin_mult[:, :, 0] + 0.587 * skin_mult[:, :, 1] + 0.114 * skin_mult[:, :, 2]
    )
    skin_mult = skin_mult / np.maximum(skin_l_norm[:, :, None], 1e-4)

    # Uniform / suit / hair baseline multipliers.
    hair_dark_w = np.clip((0.35 - lum) / 0.22, 0.0, 1.0) * (1.0 - skin_w)
    torso_w = np.clip((yy - (y0 + 0.60 * fg_h)) / max(1.0, 0.10 * fg_h), 0.0, 1.0)
    white_cloth_w = np.clip((lum - 0.72) / 0.15, 0.0, 1.0)

    # Dark suit/coat gets subtle historical charcoal-navy/olive tint; dark hair gets warm umber.
    cloth_mult = np.array([0.98, 0.99, 1.02], dtype=np.float32)
    if style_preset == "hoi4_dark_command":
        cloth_mult = np.array([0.97, 1.01, 0.96], dtype=np.float32)
    cloth_mult /= float(0.299 * cloth_mult[0] + 0.587 * cloth_mult[1] + 0.114 * cloth_mult[2])

    hair_mult = np.array([1.03, 0.99, 0.94], dtype=np.float32)
    hair_mult /= float(0.299 * hair_mult[0] + 0.587 * hair_mult[1] + 0.114 * hair_mult[2])

    ivory_mult = np.array([1.02, 1.00, 0.95], dtype=np.float32)
    ivory_mult /= float(0.299 * ivory_mult[0] + 0.587 * ivory_mult[1] + 0.114 * ivory_mult[2])

    base_mult = np.ones((h, w, 3), dtype=np.float32)
    base_mult = base_mult * (1.0 - hair_dark_w[:, :, None]) + hair_mult[None, None, :] * hair_dark_w[:, :, None]
    suit_blend = torso_w * (1.0 - white_cloth_w) * (1.0 - skin_w)
    base_mult = base_mult * (1.0 - suit_blend[:, :, None]) + cloth_mult[None, None, :] * suit_blend[:, :, None]
    ivory_blend = white_cloth_w * (1.0 - skin_w)
    base_mult = base_mult * (1.0 - ivory_blend[:, :, None]) + ivory_mult[None, None, :] * ivory_blend[:, :, None]

    final_mult = base_mult * (1.0 - skin_w[:, :, None]) + skin_mult * skin_w[:, :, None]
    colored_rgb = (lum[:, :, None] * 255.0) * final_mult

    if style_preset in ("hoi4_vanilla", "hoi4_kaiserreich", "hoi4_dark_command"):
        colored_rgb = _soft_painterly_smooth(colored_rgb, strength=0.25)

    out = arr.copy()
    out[:, :, :3] = np.where(
        fg[:, :, None],
        np.clip(np.round(colored_rgb), 0, 255),
        rgb,
    )
    return Image.fromarray(out.astype(np.uint8), mode="RGBA"), "local_heuristic_toning"


def generate_background(
    preset: str,
    *,
    size: tuple[int, int] = MASTER_SIZE,
    custom_file: str | Path | None = None,
) -> Image.Image:
    """Generate canonical HOI4 studio backdrop matching measured BSM reference gradients."""
    w, h = size
    if preset == "custom":
        if not custom_file:
            raise ValueError("background_preset='custom' requires background_file")
        with Image.open(custom_file) as bg_img:
            fitted = ImageOps.fit(bg_img.convert("RGB"), size, method=Image.Resampling.LANCZOS)
            return fitted.convert("RGBA")

    spec = BACKGROUND_GRADIENTS[preset]
    stops: list[tuple[float, tuple[int, int, int]]] = spec["stops"]  # type: ignore[assignment]
    horiz_bias = float(spec["horiz_bias"])  # type: ignore[arg-type]
    gx, gy, glow_amp = spec["head_glow"]  # type: ignore[misc]

    y_frac = np.linspace(0.0, 1.0, h, dtype=np.float32)
    stop_y = np.asarray([s[0] for s in stops], dtype=np.float32)
    stop_rgb = np.asarray([s[1] for s in stops], dtype=np.float32)

    base = np.zeros((h, w, 3), dtype=np.float32)
    for ch in range(3):
        col = np.interp(y_frac, stop_y, stop_rgb[:, ch])
        base[:, :, ch] = col[:, None]

    # Upper-right directional studio key-light gradient peaking at mid-head height (y ~ 0.43).
    x_norm = np.linspace(-0.5, 0.5, w, dtype=np.float32)[None, :]
    y_bell = np.exp(-(((y_frac - 0.43) / 0.22) ** 2))[:, None]
    base += (x_norm * horiz_bias * y_bell)[:, :, None]

    # Subtle outer frame bezel vignette matching original portrait edges (~2% border).
    edge_x = np.minimum(np.linspace(0.0, 1.0, w, dtype=np.float32), np.linspace(1.0, 0.0, w, dtype=np.float32))
    edge_y = np.minimum(y_frac, 1.0 - y_frac)
    bezel = np.minimum(
        np.clip(edge_x[None, :] / 0.018, 0.0, 1.0),
        np.clip(edge_y[:, None] / 0.018, 0.0, 1.0),
    )
    base -= ((1.0 - bezel) * 18.0)[:, :, None]

    # Subtle warm studio glow behind upper-center head.
    yy = y_frac[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    r2 = ((xx - gx) / 0.34) ** 2 + ((yy - gy) / 0.28) ** 2
    glow = glow_amp * np.exp(-r2)
    base += glow[:, :, None]

    # Deterministic micro-grain for canvas authenticity.
    rng = np.random.default_rng(19360101)
    grain = rng.normal(0.0, 1.15, size=(h, w, 1)).astype(np.float32)
    base = np.clip(np.round(base + grain), 0, 255).astype(np.uint8)
    rgba = np.dstack([base, np.full((h, w), 255, dtype=np.uint8)])
    return Image.fromarray(rgba, mode="RGBA")


def _compute_foreground_bbox(fg_rgba: Image.Image, alpha_threshold: int = 20) -> tuple[int, int, int, int]:
    alpha = np.asarray(fg_rgba.getchannel("A"))
    ys, xs = np.where(alpha > alpha_threshold)
    if len(xs) == 0:
        return 0, 0, fg_rgba.width, fg_rgba.height
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def _compute_head_center_x(fg_rgba: Image.Image, bbox: tuple[int, int, int, int]) -> float:
    x0, y0, x1, y1 = bbox
    alpha = np.asarray(fg_rgba.getchannel("A"))
    upper_y1 = y0 + max(1, int(round((y1 - y0) * 0.48)))
    sub = alpha[y0:upper_y1, x0:x1] > 20
    if not np.any(sub):
        return 0.5 * (x0 + x1)
    _, xs = np.where(sub)
    return float(x0 + np.mean(xs))


def compose_portrait(
    cutout_rgba: Image.Image,
    *,
    background_preset: str,
    background_file: str | Path | None = None,
    framing: FramingSpec | None = None,
    grading: GradingSpec | None = None,
    master_size: tuple[int, int] = MASTER_SIZE,
    native_size: tuple[int, int] = NATIVE_SIZE,
) -> tuple[Image.Image, Image.Image, dict[str, Any]]:
    """Frame cutout over HOI4 studio background at 4x master and downsample to 156x210."""
    framing = framing or FramingSpec()
    grading = grading or GradingSpec()
    mw, mh = master_size

    fg = cutout_rgba.convert("RGBA")
    bbox = _compute_foreground_bbox(fg)
    head_cx = _compute_head_center_x(fg, bbox)
    bx0, by0, bx1, by1 = bbox
    fg_w = max(1, bx1 - bx0)
    fg_h = max(1, by1 - by0)

    # Crop horizontally centered around head/shoulders so placement aligns head at canvas center.
    cropped = fg.crop(bbox)
    head_rel_x = (head_cx - bx0) / fg_w

    target_top = framing.headroom * mh
    available_h = max(1.0, mh - target_top) if framing.anchor_bottom else mh * (1.0 - 2 * framing.headroom)
    base_scale_h = available_h / fg_h
    base_scale_w = (mw * 1.12) / fg_w
    scale = min(base_scale_h, base_scale_w)
    if framing.anchor_bottom and fg_h * scale < available_h * 0.98:
        # Ensure torso reaches bottom edge without leaving floating space.
        scale = max(scale, available_h / fg_h)
    scale *= framing.zoom

    scaled_w = max(1, int(round(fg_w * scale)))
    scaled_h = max(1, int(round(fg_h * scale)))
    fg_scaled = cropped.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)

    paste_x = int(round((mw * 0.5) - (head_rel_x * scaled_w) + framing.offset_x * mw))
    if framing.anchor_bottom:
        paste_y = int(round(mh - scaled_h + framing.offset_y * mh))
        # Clamp top so headroom isn't collapsed unless zoom > 1.05 pushes closer.
        min_top = int(round(max(2.0, (framing.headroom - 0.04) * mh)))
        if paste_y < min_top and framing.zoom <= 1.05:
            paste_y = min_top
    else:
        paste_y = int(round(target_top + framing.offset_y * mh))

    bg = generate_background(
        background_preset,
        size=master_size,
        custom_file=background_file,
    )
    bg_arr = np.asarray(bg, dtype=np.float32)

    fg_layer = Image.new("RGBA", master_size, (0, 0, 0, 0))
    fg_layer.paste(fg_scaled, (paste_x, paste_y), fg_scaled.getchannel("A"))
    fg_arr = np.asarray(fg_layer, dtype=np.float32)

    # Subtle studio drop shadow behind subject (down-left from upper-right light).
    shadow_strength = max(0.0, min(0.8, framing.drop_shadow))
    if shadow_strength > 0:
        shadow_alpha_img = fg_layer.getchannel("A").filter(ImageFilter.GaussianBlur(radius=10.0))
        shifted_shadow = ImageChops.offset(shadow_alpha_img, -10, 8)
        s_arr = (np.asarray(shifted_shadow, dtype=np.float32) / 255.0) * shadow_strength
        shadow_rgb = np.asarray(
            BACKGROUND_GRADIENTS.get(background_preset, BACKGROUND_GRADIENTS["hoi4_classic"])["shadow_rgb"],
            dtype=np.float32,
        )
        bg_arr[:, :, :3] = bg_arr[:, :, :3] * (1.0 - s_arr[:, :, None]) + shadow_rgb[None, None, :] * s_arr[:, :, None]

    # Ambient light-wrap along inner foreground silhouette rim.
    fg_a = fg_arr[:, :, 3] / 255.0
    if framing.light_wrap > 0:
        bg_blurred = np.asarray(
            Image.fromarray(np.clip(np.round(bg_arr[:, :, :3]), 0, 255).astype(np.uint8)).filter(
                ImageFilter.GaussianBlur(radius=18.0)
            ),
            dtype=np.float32,
        )
        eroded = np.asarray(
            fg_layer.getchannel("A").filter(ImageFilter.MinFilter(size=7)).filter(ImageFilter.GaussianBlur(radius=2.0)),
            dtype=np.float32,
        ) / 255.0
        rim = np.clip(fg_a - eroded, 0.0, 1.0) * max(0.0, min(0.5, framing.light_wrap))
        fg_arr[:, :, :3] = fg_arr[:, :, :3] * (1.0 - rim[:, :, None]) + bg_blurred * rim[:, :, None]

    comp_rgb = bg_arr[:, :, :3] * (1.0 - fg_a[:, :, None]) + fg_arr[:, :, :3] * fg_a[:, :, None]

    if grading.enabled:
        comp_rgb = _apply_studio_grading(comp_rgb, grading)

    master_rgba = np.dstack(
        [np.clip(np.round(comp_rgb), 0, 255).astype(np.uint8), np.full((mh, mw), 255, dtype=np.uint8)]
    )
    master_img = Image.fromarray(master_rgba, mode="RGBA")
    native_img = master_img.resize(native_size, Image.Resampling.LANCZOS)

    placed_bbox = _compute_foreground_bbox(fg_layer)
    meta = {
        "master_size": list(master_size),
        "native_size": list(native_size),
        "source_fg_bbox": list(bbox),
        "placed_bbox_master": list(placed_bbox),
        "headroom_ratio": round(placed_bbox[1] / mh, 4),
        "bottom_gap_px_master": int(mh - placed_bbox[3]),
        "foreground_coverage": round(float(np.mean(fg_a > 0.25)), 4),
        "scale_factor": round(scale, 4),
    }
    return master_img, native_img, meta


def _apply_studio_grading(rgb_f: np.ndarray, grading: GradingSpec) -> np.ndarray:
    """Apply subtle warm studio color cohesion, contrast, saturation, and fine canvas grain."""
    out = rgb_f.copy()
    if grading.saturation != 1.0:
        lum = (0.299 * out[:, :, 0] + 0.587 * out[:, :, 1] + 0.114 * out[:, :, 2])[:, :, None]
        out = lum + (out - lum) * float(grading.saturation)
    if grading.warmth != 0.0:
        w = float(grading.warmth)
        out[:, :, 0] *= 1.0 + 0.30 * w
        out[:, :, 1] *= 1.0 + 0.12 * w
        out[:, :, 2] *= 1.0 - 0.35 * w
    if grading.contrast != 1.0:
        out = (out - 127.5) * float(grading.contrast) + 127.5
    if grading.canvas_grain > 0:
        h, w_px, _ = out.shape
        rng = np.random.default_rng(19390901)
        grain = rng.normal(0.0, 255.0 * grading.canvas_grain * 0.35, size=(h, w_px, 1)).astype(np.float32)
        out += grain
    return np.clip(out, 0.0, 255.0)


def apply_bsm_retro_profile(source: Image.Image) -> Image.Image:
    """Exact replica of BSM production `r104x140_c256_fs` retro quantization profile.

    Matches `tools/portrait_experiment/run_experiment.py` (downsample BOX on RGBa ->
    256-color visible-pixel Median Cut -> Floyd-Steinberg dither -> Nearest 156x210 ->
    byte-exact original alpha preservation).
    """
    rgba = source.convert("RGBA")
    if rgba.size != NATIVE_SIZE:
        rgba = rgba.resize(NATIVE_SIZE, Image.Resampling.LANCZOS)

    reduced = rgba.convert("RGBa").resize(BSM_RETRO_SIZE, Image.Resampling.BOX).convert("RGBA")
    visible = [p[:3] for p in _flattened_pixels(reduced) if p[3] > 0]
    if not visible:
        raise ValueError("Cannot apply BSM retro profile to completely transparent portrait")

    seed = Image.new("RGB", (len(visible), 1))
    seed.putdata(visible)
    indexed = seed.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    indices = sorted(index for _, index in indexed.getcolors(maxcolors=256))
    table = indexed.getpalette()
    entries = [table[3 * index : 3 * index + 3] for index in indices]

    palette = Image.new("P", (1, 1))
    palette.putpalette(sum(entries + [entries[-1]] * (256 - len(entries)), []))

    rgb = reduced.convert("RGB").quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")
    display = rgb.resize(NATIVE_SIZE, Image.Resampling.NEAREST).convert("RGBA")
    display.putalpha(rgba.getchannel("A"))
    return display


def generate_small_advisor(
    master_portrait: Image.Image,
    *,
    tilt_deg: float = -4.5,
    size: tuple[int, int] = ADVISOR_SIZE,
) -> Image.Image:
    """Create a 65x67 tilted framed advisor portrait matching BSM small icon conventions."""
    cw, ch = size[0] * 4, size[1] * 4  # Render at 4x (260x268) for crisp tilted frame AA.
    src = master_portrait.convert("RGBA")
    # Focus slightly closer to upper bust for readable small icons.
    crop_h = int(round(src.height * 0.84))
    crop_w = int(round(src.width * 0.90))
    left = (src.width - crop_w) // 2
    cropped = src.crop((left, 0, left + crop_w, crop_h))

    inner_w, inner_h = 176, 206
    photo = ImageOps.fit(cropped, (inner_w, inner_h), method=Image.Resampling.LANCZOS)

    # Subtle warm dark vignette near inner photo border.
    px, py = np.meshgrid(
        np.linspace(-1.0, 1.0, inner_w, dtype=np.float32),
        np.linspace(-1.0, 1.0, inner_h, dtype=np.float32),
    )
    vignette = 1.0 - 0.16 * np.clip(px**2 * 0.6 + py**2 * 0.6, 0.0, 1.0)
    p_arr = np.asarray(photo, dtype=np.float32)
    p_arr[:, :, :3] = np.clip(np.round(p_arr[:, :, :3] * vignette[:, :, None]), 0, 255)
    photo = Image.fromarray(p_arr.astype(np.uint8), mode="RGBA")

    # Frame around photo (4px dark outer border + 2px warm highlight/sepia rim).
    frame_w, frame_h = inner_w + 12, inner_h + 12
    card = Image.new("RGBA", (frame_w, frame_h), (24, 22, 18, 255))
    inner_bevel = Image.new("RGBA", (inner_w + 4, inner_h + 4), (72, 66, 56, 255))
    card.paste(inner_bevel, (4, 4))
    card.paste(photo, (6, 6))

    # Place card onto padded 4x canvas and rotate smoothly.
    canvas_card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ox = (cw - frame_w) // 2
    oy = (ch - frame_h) // 2
    canvas_card.paste(card, (ox, oy))
    rotated_card = canvas_card.rotate(tilt_deg, resample=Image.Resampling.BICUBIC, expand=False)

    # Soft drop shadow derived from rotated card alpha.
    shadow_alpha = rotated_card.getchannel("A").filter(ImageFilter.GaussianBlur(radius=6.0))
    shadow_alpha = shadow_alpha.point(lambda v: int(round(v * 0.68)))
    shadow_shifted = ImageChops.offset(shadow_alpha, -5, 5)
    shadow_layer = Image.new("RGBA", (cw, ch), (8, 8, 8, 0))
    shadow_layer.putalpha(shadow_shifted)

    combined = Image.alpha_composite(shadow_layer, rotated_card)
    small = combined.resize(size, Image.Resampling.LANCZOS)

    # Enforce transparent 1px corner pixels as required by HOI4 small advisor slot masks.
    s_arr = np.asarray(small, dtype=np.uint8).copy()
    for cy, cx in ((0, 0), (0, size[0] - 1), (size[1] - 1, 0), (size[1] - 1, size[0] - 1)):
        s_arr[cy, cx, 3] = 0
    return Image.fromarray(s_arr, mode="RGBA")


def _mip_images(image: Image.Image, count: int) -> list[Image.Image]:
    levels = [image.convert("RGBA")]
    for _ in range(1, count):
        w, h = levels[-1].size
        if w == 1 and h == 1:
            break
        nw, nh = max(1, w // 2), max(1, h // 2)
        levels.append(levels[-1].convert("RGBa").resize((nw, nh), Image.Resampling.BOX).convert("RGBA"))
    return levels


def encode_dds_rgba32(image: Image.Image, mipmaps: int = 1) -> bytes:
    """Encode an uncompressed BGRA RGBA32 DDS matching BSM's verified DDS convention."""
    rgba = image.convert("RGBA")
    buf = io.BytesIO()
    rgba.save(buf, format="DDS")
    raw_dds = buf.getvalue()
    header = bytearray(raw_dds[:128])
    if mipmaps > 1:
        levels = _mip_images(rgba, mipmaps)
        struct.pack_into("<I", header, 8, struct.unpack_from("<I", header, 8)[0] | MIP_FLAG)
        struct.pack_into("<I", header, 108, struct.unpack_from("<I", header, 108)[0] | MIP_CAPS)
        struct.pack_into("<I", header, 28, len(levels))
        payload = b"".join(lvl.tobytes("raw", "BGRA") for lvl in levels)
    else:
        struct.pack_into("<I", header, 28, 1)
        payload = rgba.tobytes("raw", "BGRA")
    return bytes(header) + payload


def encode_portrait_bytes(image: Image.Image, fmt: str, *, dds_mipmaps: int = 1) -> bytes:
    """Encode portrait image to PNG, uncompressed RGBA32 DDS, or RLE-free/RLE TGA."""
    lower = fmt.lower().lstrip(".")
    rgba = image.convert("RGBA")
    if lower == "dds":
        return encode_dds_rgba32(rgba, mipmaps=dds_mipmaps)
    buf = io.BytesIO()
    if lower == "png":
        rgba.save(buf, format="PNG")
    elif lower == "tga":
        rgba.save(buf, format="TGA", compression="tga_rle")
    else:
        raise ValueError(f"Unsupported portrait format: {fmt}")
    return buf.getvalue()


def verify_encoded_bytes(raw: bytes, expected: Image.Image, fmt: str) -> None:
    """Re-open encoded portrait bytes and assert exact dimensions and pixel equality."""
    lower = fmt.lower().lstrip(".")
    expected_fmt = {"png": "PNG", "dds": "DDS", "tga": "TGA"}[lower]
    exp_rgba = expected.convert("RGBA")
    with Image.open(io.BytesIO(raw)) as reopened:
        if reopened.format != expected_fmt:
            raise ValueError(f"Format mismatch: expected {expected_fmt}, got {reopened.format}")
        if reopened.size != exp_rgba.size:
            raise ValueError(f"Size mismatch: expected {exp_rgba.size}, got {reopened.size}")
        if reopened.convert("RGBA").tobytes() != exp_rgba.tobytes():
            raise ValueError(f"Pixel roundtrip mismatch for {expected_fmt}")
    if lower == "dds":
        if raw[:4] != b"DDS ":
            raise ValueError("Invalid DDS magic")
        if struct.unpack_from("<I", raw, 88)[0] != 32:
            raise ValueError("DDS pixel format is not 32-bit RGBA")


def save_portrait_formats(
    image: Image.Image,
    stem_path: Path,
    formats: list[str] | tuple[str, ...],
    *,
    dds_mipmaps: int = 1,
) -> dict[str, Path]:
    """Atomically write and roundtrip-verify portrait in each requested format."""
    written: dict[str, Path] = {}
    for fmt in formats:
        ext = fmt.lower().lstrip(".")
        raw = encode_portrait_bytes(image, ext, dds_mipmaps=dds_mipmaps)
        verify_encoded_bytes(raw, image, ext)
        target = stem_path.with_suffix(f".{ext}")
        atomic_write_bytes(target, raw)
        written[ext] = target
    return written
