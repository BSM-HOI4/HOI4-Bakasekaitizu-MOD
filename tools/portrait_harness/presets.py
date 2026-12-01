"""Style prompts, Genspark model registry, and canonical HOI4 studio presets."""

from __future__ import annotations

from dataclasses import dataclass

# Neutral studio matte (#9a9688) for cutout_first stylization:
# warm mid-grey-taupe harmonizes with HOI4 portraits without coloring skin/edges
# and stays cleanly separable from human skin and dark suits/uniforms.
NEUTRAL_MATTE_RGB: tuple[int, int, int] = (154, 150, 136)
NEUTRAL_MATTE_HEX = "#9a9688"

DEFAULT_STYLE_REF_REL = "documents/portrait_experiment/originals/kido.decoded.png"


@dataclass(frozen=True)
class GensparkModelSpec:
    """Capabilities and CLI flag compatibility for a @genspark/cli img model."""

    name: str
    role: str
    max_refs: int
    tier_supported: bool = False
    thinking_level_supported: bool = False
    description: str = ""


GENSPARK_GENERATION_MODELS: dict[str, GensparkModelSpec] = {
    "gpt-image-2.5": GensparkModelSpec(
        name="gpt-image-2.5",
        role="Primary precision editing & identity-preserving HOI4 stylization",
        max_refs=4,
        tier_supported=True,
        description="Supports --tier flare|sunburst; sunburst preserves facial likeness best.",
    ),
    "nano-banana-2.1": GensparkModelSpec(
        name="nano-banana-2.1",
        role="Multi-reference Gemini image editing with HOI4 style reference",
        max_refs=14,
        thinking_level_supported=True,
        description="Supports up to 14 reference images and --thinking_level minimal|medium|high.",
    ),
    "gpt-image-2": GensparkModelSpec(
        name="gpt-image-2",
        role="Alternative face-preserving portrait editing",
        max_refs=4,
        description="Strong face preservation and multi-image reference editing.",
    ),
    "nano-banana-2-flash-lite": GensparkModelSpec(
        name="nano-banana-2-flash-lite",
        role="Fast low-cost draft portrait colorization/styling",
        max_refs=4,
        description="Default fast @genspark/cli model for quick previews.",
    ),
    "fal-ai/flux-3": GensparkModelSpec(
        name="fal-ai/flux-3",
        role="High-detail painterly portrait rendering with multi-ref layout control",
        max_refs=10,
        description="Native 2K/4K output with up to 10 reference images.",
    ),
    "fal-ai/bytedance/seedream/v5/pro": GensparkModelSpec(
        name="fal-ai/bytedance/seedream/v5/pro",
        role="Photorealistic archival restoration & colorization",
        max_refs=10,
        description="Flagship photorealism for realistic historical photo colorization.",
    ),
    "fal-ai/bytedance/seedream/v5/lite": GensparkModelSpec(
        name="fal-ai/bytedance/seedream/v5/lite",
        role="Fast photorealistic colorization",
        max_refs=4,
        description="Lightweight Seedream 5 editing.",
    ),
    "xai/grok-imagine-image": GensparkModelSpec(
        name="xai/grok-imagine-image",
        role="Alternative portrait stylization (up to 3 refs)",
        max_refs=3,
        description="Grok Imagine Image 2.0.",
    ),
    "qwen-image-3": GensparkModelSpec(
        name="qwen-image-3",
        role="Reference-image editing (1-3 refs)",
        max_refs=3,
        description="Qwen Image 3 editing.",
    ),
    "fal-ai/z-image/turbo": GensparkModelSpec(
        name="fal-ai/z-image/turbo",
        role="High-speed bulk drafts and style transfer",
        max_refs=2,
        description="Fast iteration model.",
    ),
}

GENSPARK_UTILITY_MODELS: dict[str, GensparkModelSpec] = {
    "fal-bria-rmbg": GensparkModelSpec(
        name="fal-bria-rmbg",
        role="AI background removal / cutout",
        max_refs=1,
        description="Clean subject segmentation preserving hair and collar boundaries.",
    ),
    "bbox-segment": GensparkModelSpec(
        name="bbox-segment",
        role="Target person extraction from group/scene photos",
        max_refs=1,
        description="Extracts a specific subject by bounding/text prompt.",
    ),
    "fal-ai/recraft-clarity-upscale": GensparkModelSpec(
        name="fal-ai/recraft-clarity-upscale",
        role="Clarity upscale for low-resolution archival photographs",
        max_refs=1,
        description="Restores sharp facial features on small source scans before colorization.",
    ),
    "fal-ai/image-editing/text-removal": GensparkModelSpec(
        name="fal-ai/image-editing/text-removal",
        role="Watermark/caption removal from archival scans",
        max_refs=1,
        description="Removes stamps/captions before portrait generation.",
    ),
    "flux-pro/outpaint": GensparkModelSpec(
        name="flux-pro/outpaint",
        role="Extend tight head crops down to shoulders/torso",
        max_refs=1,
        description="Outpaints cropped shoulders or clipped head tops.",
    ),
}

# Measured against pixel-identical background regions in kido.decoded.png and pavel.decoded.png.
# Each entry is (vertical_fraction, (R, G, B)).
BACKGROUND_GRADIENTS: dict[str, dict[str, object]] = {
    "hoi4_classic": {
        "description": "Canonical HOI4/BSM warm parchment studio backdrop (measured from kido/pavel)",
        "stops": [
            (0.00, (208, 205, 190)),
            (0.07, (230, 227, 212)),
            (0.21, (221, 218, 202)),
            (0.43, (195, 192, 175)),
            (0.64, (156, 153, 135)),
            (0.85, (122, 119, 105)),
            (1.00, (96, 94, 83)),
        ],
        "horiz_bias": 24.0,
        "head_glow": (0.50, 0.24, 10.0),
        "shadow_rgb": (38, 36, 30),
    },
    "hoi4_dark": {
        "description": "Darker dramatic olive-slate studio backdrop for wartime/authoritarian leaders",
        "stops": [
            (0.00, (126, 128, 120)),
            (0.10, (142, 144, 135)),
            (0.40, (112, 114, 106)),
            (0.75, (74, 76, 70)),
            (1.00, (46, 48, 44)),
        ],
        "horiz_bias": 16.0,
        "head_glow": (0.50, 0.26, 8.0),
        "shadow_rgb": (18, 19, 17),
    },
    "kaiserreich": {
        "description": "Crisp cool-olive/steel studio backdrop inspired by Kaiserreich portraits",
        "stops": [
            (0.00, (186, 191, 184)),
            (0.12, (204, 209, 201)),
            (0.45, (164, 170, 162)),
            (0.80, (114, 120, 114)),
            (1.00, (82, 87, 82)),
        ],
        "horiz_bias": 20.0,
        "head_glow": (0.50, 0.24, 9.0),
        "shadow_rgb": (28, 30, 28),
    },
    "tno": {
        "description": "Moody dark teal-charcoal studio backdrop with subtle warm upper glow",
        "stops": [
            (0.00, (74, 86, 86)),
            (0.15, (88, 102, 101)),
            (0.50, (60, 71, 71)),
            (0.85, (36, 43, 44)),
            (1.00, (24, 28, 30)),
        ],
        "horiz_bias": 12.0,
        "head_glow": (0.50, 0.25, 11.0),
        "shadow_rgb": (10, 12, 14),
    },
}

STYLE_PROMPTS: dict[str, str] = {
    "hoi4_vanilla": (
        "Transform this portrait into an authentic Hearts of Iron IV official 1930s-1940s "
        "painted leader portrait. Preserve the exact facial identity, bone structure, eyes, "
        "glasses/mustache if present, hair shape, head angle, and uniform/clothing details "
        "from the target subject. Render with realistic historical skin tones, natural muted "
        "1930s colors, soft oil-painted studio brushwork, subtle painterly specular highlights "
        "on skin and fabric, and directional studio lighting from the upper-right."
    ),
    "hoi4_kaiserreich": (
        "Transform this portrait into a crisp Kaiserreich-style painted historical portrait. "
        "Preserve the exact facial likeness, expression, pose, and attire from the target "
        "subject. Use slightly sharper brushstroke definition, refined fabric folds, balanced "
        "cool-warm chiaroscuro lighting from the upper-right, and realistic period colors."
    ),
    "hoi4_photo_colorize": (
        "Colorize and subtly restore this historical black-and-white portrait photograph while "
        "strictly preserving the original photographic likeness, skin texture, facial "
        "features, pose, and uniform/suit details. Use natural, understated 1930s-1940s skin "
        "tones, realistic eye and hair color, and authentic period fabric hues without modern "
        "AI plastic smoothing or re-drawing."
    ),
    "hoi4_dark_command": (
        "Transform this portrait into a dramatic wartime Hearts of Iron IV military command "
        "painted portrait. Preserve the exact facial identity, expression, pose, and uniform "
        "insignia. Render with deeper shadows on the left side, sculpted upper-right key "
        "lighting, rich muted historical colors, and classical oil-painted brush texture."
    ),
}


def build_stylize_prompt(
    *,
    style_preset: str,
    pipeline_order: str,
    has_style_ref: bool,
    subject_notes: str = "",
    custom_prompt: str = "",
) -> str:
    """Build an unambiguous prompt for Genspark portrait colorization/stylization."""
    parts: list[str] = []
    if style_preset == "custom":
        if not custom_prompt.strip():
            raise ValueError("custom style_preset requires custom_prompt")
        parts.append(custom_prompt.strip())
    elif style_preset == "passthrough":
        return ""
    else:
        parts.append(STYLE_PROMPTS[style_preset])

    if pipeline_order == "cutout_first":
        parts.append(
            f"Keep the background completely flat, solid, uniform neutral grey-taupe "
            f"({NEUTRAL_MATTE_HEX}) with NO gradients, NO props, NO borders, and NO shadows "
            f"cast onto the background."
        )
    else:
        parts.append(
            "Keep the background clean, plain, and uncluttered without text, frames, or "
            "extra objects behind the subject."
        )

    if has_style_ref:
        parts.append(
            "Reference image roles: Image 1 is the target person whose face, identity, "
            "head angle, and clothing must be preserved faithfully; Image 2 (and any "
            "additional reference) is ONLY a painting-style and lighting reference — do NOT "
            "copy the face, hair, or outfit from Image 2."
        )

    if subject_notes.strip():
        parts.append(f"Historical color and detail notes: {subject_notes.strip()}.")

    if custom_prompt.strip() and style_preset != "custom":
        parts.append(custom_prompt.strip())

    parts.append(
        "Head-and-shoulders studio portrait framing, centered head, no text, no watermark, "
        "no decorative frame."
    )
    return " ".join(parts)


VLM_QA_PROMPT = (
    "Inspect Image 1 (source photo) and Image 2 (final 156x210 HOI4 portrait). "
    "Return ONLY valid JSON with keys: "
    "\"identity_preserved\" (bool), \"likeness_score\" (1-5), "
    "\"colorization_natural\" (bool), \"halo_or_cutout_artifacts\" (bool), "
    "\"framing_ok\" (bool), \"issues\" (list of concise strings), \"verdict\" (\"PASS\"|\"WARN\"|\"FAIL\")."
)
