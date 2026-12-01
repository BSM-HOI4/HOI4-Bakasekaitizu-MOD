"""Content-addressed disk cache for expensive portrait pipeline stages."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Atomically write bytes via sibling temp file + fsync + replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".tmp-", dir=path.parent, delete=False) as handle:
            temp_path = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        temp_path.chmod(0o644)
        os.replace(temp_path, path)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def atomic_copy_file(src: Path, dst: Path) -> None:
    atomic_write_bytes(dst, src.read_bytes())


def compute_stage_key(
    stage: str,
    input_files: list[Path | str],
    params: dict[str, Any],
) -> str:
    """Build deterministic SHA-256 key from stage name, input file contents, and canonical params."""
    file_hashes = []
    for item in input_files:
        path = Path(item)
        file_hashes.append({"name": path.name, "sha256": sha256_file(path)})
    payload = {
        "schema": 1,
        "stage": stage,
        "inputs": file_hashes,
        "params": params,
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(encoded)


@dataclass
class CachedArtifact:
    key: str
    output_path: Path
    receipt: dict[str, Any]


class StageCache:
    """Stores stage PNG artifacts and receipts under `<cache_root>/<stage>/<digest>/`."""

    def __init__(self, cache_root: Path) -> None:
        self.root = cache_root

    def entry_dir(self, stage: str, key: str) -> Path:
        return self.root / stage / key

    def lookup(self, stage: str, key: str) -> CachedArtifact | None:
        entry = self.entry_dir(stage, key)
        output_file = entry / "output.png"
        receipt_file = entry / "receipt.json"
        if not (output_file.is_file() and receipt_file.is_file()):
            return None
        try:
            receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if output_file.stat().st_size == 0:
            return None
        return CachedArtifact(key=key, output_path=output_file, receipt=receipt)

    def store(
        self,
        stage: str,
        key: str,
        output_src: Path,
        *,
        backend: str,
        params: dict[str, Any],
        model: str | None = None,
        task_id: str | None = None,
        remote_url: str | None = None,
        elapsed_ms: int = 0,
    ) -> CachedArtifact:
        entry = self.entry_dir(stage, key)
        entry.mkdir(parents=True, exist_ok=True)
        cached_png = entry / "output.png"
        if output_src.resolve() != cached_png.resolve():
            atomic_copy_file(output_src, cached_png)
        receipt = {
            "stage": stage,
            "key": key,
            "backend": backend,
            "model": model,
            "task_id": task_id,
            "remote_url": remote_url,
            "params": params,
            "elapsed_ms": elapsed_ms,
            "output_sha256": sha256_file(cached_png),
            "cached_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        receipt_path = entry / "receipt.json"
        atomic_write_bytes(
            receipt_path,
            (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )
        return CachedArtifact(key=key, output_path=cached_png, receipt=receipt)


class StageTimer:
    """Simple monotonic timer context helper."""

    def __init__(self) -> None:
        self._start = time.monotonic()

    def elapsed_ms(self) -> int:
        return int(round((time.monotonic() - self._start) * 1000))
