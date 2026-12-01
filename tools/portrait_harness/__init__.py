"""HOI4 portrait creation harness with Genspark CLI and local deterministic pipelines."""

from __future__ import annotations

__version__ = "0.1.0"

from .models import (
    FramingSpec,
    GradingSpec,
    PortraitJob,
    QACheck,
    QAReport,
    RunManifest,
    StageResult,
)

__all__ = [
    "__version__",
    "FramingSpec",
    "GradingSpec",
    "PortraitJob",
    "QACheck",
    "QAReport",
    "RunManifest",
    "StageResult",
]
