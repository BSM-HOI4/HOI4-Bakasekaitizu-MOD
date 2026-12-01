"""Data models and path/identifier validation for the HOI4 portrait harness."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

VALID_BACKENDS = ("genspark", "local", "manual")
VALID_ORDERS = ("cutout_first", "colorize_first")
VALID_STYLE_PRESETS = (
    "hoi4_vanilla",
    "hoi4_kaiserreich",
    "hoi4_photo_colorize",
    "hoi4_dark_command",
    "passthrough",
    "custom",
)
VALID_BG_PRESETS = ("hoi4_classic", "hoi4_dark", "kaiserreich", "tno", "custom")
VALID_UPSCALE_MODES = ("auto", "always", "never")
VALID_REMATTE_MODES = ("auto", "rmbg", "chroma", "reuse", "skip")
VALID_PRIMARY_VARIANTS = ("bsm", "clean")
VALID_EXPORT_FORMATS = ("png", "dds", "tga")
VALID_STAGE_NAMES = (
    "ingest",
    "cutout",
    "stylize",
    "rematte",
    "compose",
    "export",
    "qa",
)

_SAFE_SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
_COUNTRY_TAG_RE = re.compile(r"^[A-Z0-9]{2,4}$")


def validate_safe_slug(value: str, label: str = "identifier") -> str:
    """Ensure an identifier or basename is a single safe path segment without spaces before extensions."""
    if not value or not _SAFE_SLUG_RE.match(value):
        raise ValueError(
            f"Unsafe {label}: {value!r} (allowed: [A-Za-z0-9._-], no spaces or slashes)"
        )
    if ".." in value or value.endswith(".") or " ." in value:
        raise ValueError(f"Invalid {label}: {value!r}")
    return value


def validate_country_tag(tag: str) -> str:
    """Validate optional HOI4 country tag (e.g., JPN, UTP, GBR)."""
    if not tag:
        return ""
    upper = tag.upper()
    if not _COUNTRY_TAG_RE.match(upper):
        raise ValueError(f"Invalid HOI4 country tag: {tag!r}")
    return upper


def validate_within_dir(path: Path, base_dir: Path, label: str = "path") -> Path:
    """Verify resolved path stays strictly inside base_dir."""
    resolved_base = base_dir.resolve()
    resolved_path = path.resolve()
    if not resolved_path.is_relative_to(resolved_base):
        raise ValueError(f"{label} escapes {resolved_base}: {resolved_path}")
    return resolved_path


@dataclass
class FramingSpec:
    """Studio framing and compositing parameters at 4x master resolution (624x840)."""

    headroom: float = 0.09
    zoom: float = 1.0
    offset_x: float = 0.0
    offset_y: float = 0.0
    anchor_bottom: bool = True
    light_wrap: float = 0.18
    drop_shadow: float = 0.22

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> FramingSpec:
        if not data:
            return cls()
        return cls(
            headroom=float(data.get("headroom", 0.09)),
            zoom=float(data.get("zoom", 1.0)),
            offset_x=float(data.get("offset_x", 0.0)),
            offset_y=float(data.get("offset_y", 0.0)),
            anchor_bottom=bool(data.get("anchor_bottom", True)),
            light_wrap=float(data.get("light_wrap", 0.18)),
            drop_shadow=float(data.get("drop_shadow", 0.22)),
        )


@dataclass
class GradingSpec:
    """Unified studio color grading applied after background compositing."""

    enabled: bool = True
    warmth: float = 0.06
    contrast: float = 1.04
    saturation: float = 0.94
    canvas_grain: float = 0.018

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> GradingSpec:
        if not data:
            return cls()
        return cls(
            enabled=bool(data.get("enabled", True)),
            warmth=float(data.get("warmth", 0.06)),
            contrast=float(data.get("contrast", 1.04)),
            saturation=float(data.get("saturation", 0.94)),
            canvas_grain=float(data.get("canvas_grain", 0.018)),
        )


@dataclass
class PortraitJob:
    """Declarative specification for a single HOI4 portrait creation run."""

    job_id: str
    input_path: str
    character_name: str = ""
    country_tag: str = ""
    output_basename: str = ""
    backend: str = "genspark"
    pipeline_order: str = "cutout_first"
    style_preset: str = "hoi4_vanilla"
    background_preset: str = "hoi4_classic"
    background_file: str | None = None
    style_ref_files: list[str] = field(default_factory=list)
    use_default_style_ref: bool = True
    crop_box: tuple[float, float, float, float] | None = None
    bbox_prompt: str | None = None
    upscale: str = "auto"
    rematte_mode: str = "auto"
    cutout_override: str | None = None
    stylized_override: str | None = None
    from_stage: str | None = None
    force_stages: list[str] = field(default_factory=list)
    genspark_model: str = "gpt-image-2.5"
    genspark_tier: str | None = "sunburst"
    genspark_thinking_level: str | None = None
    genspark_image_size: str = "1k"
    genspark_aspect_ratio: str = "3:4"
    custom_prompt: str = ""
    subject_notes: str = ""
    framing: FramingSpec = field(default_factory=FramingSpec)
    grading: GradingSpec = field(default_factory=GradingSpec)
    export_formats: list[str] = field(default_factory=lambda: ["png", "dds"])
    apply_bsm_retro: bool = True
    primary_variant: str = "bsm"
    generate_small_advisor: bool = True
    advisor_tilt_deg: float = -4.5
    vlm_qa: bool = False
    dry_run: bool = False

    def __post_init__(self) -> None:
        self.job_id = validate_safe_slug(self.job_id, "job_id")
        self.country_tag = validate_country_tag(self.country_tag)
        if not self.output_basename:
            base = self.character_name or self.job_id
            cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("_")
            if self.country_tag and not cleaned.upper().startswith(f"{self.country_tag}_"):
                cleaned = f"{self.country_tag}_{cleaned}"
            self.output_basename = cleaned or self.job_id
        self.output_basename = validate_safe_slug(self.output_basename, "output_basename")

        if self.backend not in VALID_BACKENDS:
            raise ValueError(f"Unsupported backend: {self.backend}")
        if self.pipeline_order not in VALID_ORDERS:
            raise ValueError(f"Unsupported pipeline_order: {self.pipeline_order}")
        if self.style_preset not in VALID_STYLE_PRESETS:
            raise ValueError(f"Unsupported style_preset: {self.style_preset}")
        if self.background_preset not in VALID_BG_PRESETS:
            raise ValueError(f"Unsupported background_preset: {self.background_preset}")
        if self.upscale not in VALID_UPSCALE_MODES:
            raise ValueError(f"Unsupported upscale mode: {self.upscale}")
        if self.rematte_mode not in VALID_REMATTE_MODES:
            raise ValueError(f"Unsupported rematte_mode: {self.rematte_mode}")
        if self.primary_variant not in VALID_PRIMARY_VARIANTS:
            raise ValueError(f"Unsupported primary_variant: {self.primary_variant}")
        if not self.export_formats:
            raise ValueError("export_formats must not be empty")
        for fmt in self.export_formats:
            if fmt.lower() not in VALID_EXPORT_FORMATS:
                raise ValueError(f"Unsupported export format: {fmt}")
        self.export_formats = [fmt.lower() for fmt in self.export_formats]
        if self.from_stage and self.from_stage not in VALID_STAGE_NAMES:
            raise ValueError(f"Unsupported from_stage: {self.from_stage}")
        for st in self.force_stages:
            if st not in VALID_STAGE_NAMES:
                raise ValueError(f"Unsupported force_stage: {st}")
        if self.crop_box is not None:
            if len(self.crop_box) != 4:
                raise ValueError("crop_box must have 4 floats (x0, y0, x1, y1)")
            x0, y0, x1, y1 = [float(v) for v in self.crop_box]
            if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
                raise ValueError(f"Invalid normalized crop_box: {self.crop_box}")
            self.crop_box = (x0, y0, x1, y1)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PortraitJob:
        crop = data.get("crop_box")
        crop_tuple = tuple(float(v) for v in crop) if crop is not None else None
        return cls(
            job_id=str(data["job_id"]),
            input_path=str(data["input_path"]),
            character_name=str(data.get("character_name", "")),
            country_tag=str(data.get("country_tag", "")),
            output_basename=str(data.get("output_basename", "")),
            backend=str(data.get("backend", "genspark")),
            pipeline_order=str(data.get("pipeline_order", "cutout_first")),
            style_preset=str(data.get("style_preset", "hoi4_vanilla")),
            background_preset=str(data.get("background_preset", "hoi4_classic")),
            background_file=data.get("background_file"),
            style_ref_files=list(data.get("style_ref_files", [])),
            use_default_style_ref=bool(data.get("use_default_style_ref", True)),
            crop_box=crop_tuple,  # type: ignore[arg-type]
            bbox_prompt=data.get("bbox_prompt"),
            upscale=str(data.get("upscale", "auto")),
            rematte_mode=str(data.get("rematte_mode", "auto")),
            cutout_override=data.get("cutout_override"),
            stylized_override=data.get("stylized_override"),
            from_stage=data.get("from_stage"),
            force_stages=list(data.get("force_stages", [])),
            genspark_model=str(data.get("genspark_model", "gpt-image-2.5")),
            genspark_tier=data.get("genspark_tier", "sunburst"),
            genspark_thinking_level=data.get("genspark_thinking_level"),
            genspark_image_size=str(data.get("genspark_image_size", "1k")),
            genspark_aspect_ratio=str(data.get("genspark_aspect_ratio", "3:4")),
            custom_prompt=str(data.get("custom_prompt", "")),
            subject_notes=str(data.get("subject_notes", "")),
            framing=FramingSpec.from_dict(data.get("framing")),
            grading=GradingSpec.from_dict(data.get("grading")),
            export_formats=list(data.get("export_formats", ["png", "dds"])),
            apply_bsm_retro=bool(data.get("apply_bsm_retro", True)),
            primary_variant=str(data.get("primary_variant", "bsm")),
            generate_small_advisor=bool(data.get("generate_small_advisor", True)),
            advisor_tilt_deg=float(data.get("advisor_tilt_deg", -4.5)),
            vlm_qa=bool(data.get("vlm_qa", False)),
            dry_run=bool(data.get("dry_run", False)),
        )


@dataclass
class StageResult:
    """Execution metadata for a single pipeline stage."""

    stage: str
    status: str  # ok | planned | cached | skipped | failed
    backend: str
    output_path: str | None = None
    cache_hit: bool = False
    cache_key: str | None = None
    command: list[str] | None = None
    task_id: str | None = None
    remote_url: str | None = None
    notes: str = ""
    elapsed_ms: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QACheck:
    """Single deterministic or VLM quality check result."""

    name: str
    status: str  # PASS | WARN | FAIL
    value: Any
    expected: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QAReport:
    """Aggregated quality report for a portrait run."""

    overall_status: str  # PASS | WARN | FAIL
    checks: list[QACheck] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    vlm_review: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall_status": self.overall_status,
            "checks": [c.to_dict() for c in self.checks],
            "metrics": self.metrics,
            "vlm_review": self.vlm_review,
        }


@dataclass
class RunManifest:
    """Complete provenance and artifact manifest for a single harness run."""

    schema_version: int
    job: dict[str, Any]
    run_dir: str
    created_at_utc: str
    source_inspection: dict[str, Any]
    stages: list[StageResult]
    exports: dict[str, str]
    snippets: dict[str, str]
    qa: QAReport | None = None
    paid_calls_planned_or_executed: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "job": self.job,
            "run_dir": self.run_dir,
            "created_at_utc": self.created_at_utc,
            "source_inspection": self.source_inspection,
            "stages": [s.to_dict() for s in self.stages],
            "exports": self.exports,
            "snippets": self.snippets,
            "qa": self.qa.to_dict() if self.qa else None,
            "paid_calls_planned_or_executed": self.paid_calls_planned_or_executed,
        }
