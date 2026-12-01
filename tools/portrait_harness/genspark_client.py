"""Adapter for @genspark/cli (`gsk`) with dry-run planning, exit-4 recovery, and safe auth checks."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .presets import GENSPARK_GENERATION_MODELS, GENSPARK_UTILITY_MODELS

LOCAL_SAVE_FAILED_EXIT_CODE = 4

_SUBMITTED_TASK_RE = re.compile(r"submitted\s+task_id=([^\s]+)")
_SUMMARY_TASK_RE = re.compile(r"\btask_id=([^\s]+)")
_SUMMARY_URL_RE = re.compile(r"\burl=(\S+)")


class GensparkError(RuntimeError):
    """Raised when a Genspark CLI invocation fails."""

    def __init__(
        self,
        message: str,
        *,
        task_id: str | None = None,
        remote_url: str | None = None,
        exit_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.task_id = task_id
        self.remote_url = remote_url
        self.exit_code = exit_code


@dataclass
class GensparkCallResult:
    """Structured result from a Genspark `img` or `analyze` call."""

    argv: list[str]
    dry_run: bool = False
    task_id: str | None = None
    remote_url: str | None = None
    output_path: str | None = None
    recovered_download: bool = False
    payload: dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""


def _mask_email(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    if "@" not in value:
        return value[:2] + "***"
    local, domain = value.split("@", 1)
    shown = local[:2] if len(local) > 2 else local[:1]
    return f"{shown}***@{domain}"


def _extract_json_envelope(stdout: str) -> dict[str, Any]:
    text = stdout.strip()
    if not text:
        return {}
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except json.JSONDecodeError:
        for line in reversed(text.splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    parsed = json.loads(line)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    continue
    return {}


class GensparkClient:
    """Thin subprocess wrapper around `@genspark/cli` (`gsk`)."""

    def __init__(self, binary: str | None = None, timeout_s: int = 300) -> None:
        self._explicit_binary = binary
        self.timeout_s = timeout_s

    def resolve_binary(self) -> str | None:
        """Locate `gsk` via explicit override, GSK_BIN env var, or PATH."""
        if self._explicit_binary:
            candidate = Path(self._explicit_binary)
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
            return shutil.which(self._explicit_binary)
        env_bin = os.environ.get("GSK_BIN")
        if env_bin:
            candidate = Path(env_bin)
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
            found = shutil.which(env_bin)
            if found:
                return found
        return shutil.which("gsk")

    def config_path(self) -> Path:
        override = os.environ.get("GSK_CONFIG")
        if override:
            return Path(override).expanduser()
        return Path.home() / ".genspark-tool-cli" / "config.json"

    def doctor(self) -> dict[str, Any]:
        """Inspect local gsk installation and authentication without exposing secrets."""
        binary = self.resolve_binary()
        api_key_env_set = bool(os.environ.get("GSK_API_KEY"))
        cfg_file = self.config_path()
        cfg_exists = cfg_file.is_file()

        gsk_version: str | None = None
        if binary:
            try:
                ver_proc = subprocess.run(
                    [binary, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if ver_proc.returncode == 0:
                    gsk_version = (ver_proc.stdout or ver_proc.stderr).strip() or None
            except OSError:
                gsk_version = None

        auth_status = "unconfigured"
        account_summary: dict[str, Any] = {}
        if not binary:
            auth_status = "missing_binary"
        elif api_key_env_set or cfg_exists:
            try:
                proc = subprocess.run(
                    [binary, "me", "--output", "json", "--no-input"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                envelope = _extract_json_envelope(proc.stdout)
                if proc.returncode == 0 and envelope.get("status") == "ok":
                    auth_status = "authenticated"
                    data = envelope.get("data")
                    if isinstance(data, dict):
                        account_summary = {
                            "email": _mask_email(data.get("email")),
                            "plan": data.get("plan_display") or data.get("plan"),
                            "credits": data.get("credits", data.get("credit_balance")),
                        }
                else:
                    auth_status = "auth_error"
                    account_summary = {
                        "message": envelope.get("message")
                        or (proc.stderr.strip() or f"exit {proc.returncode}")
                    }
            except (OSError, subprocess.TimeoutExpired) as exc:
                auth_status = "check_failed"
                account_summary = {"message": str(exc)}

        setup_hints = []
        if not binary:
            setup_hints.append("npm install -g @genspark/cli")
        if auth_status != "authenticated":
            setup_hints.append("gsk login  # または export GSK_API_KEY='gsk_...'")

        return {
            "gsk_binary": binary,
            "gsk_version": gsk_version,
            "api_key_env_set": api_key_env_set,
            "config_file_path": str(cfg_file),
            "config_file_exists": cfg_exists,
            "auth_status": auth_status,
            "account": account_summary,
            "setup_hints": setup_hints,
        }

    def build_img_argv(
        self,
        *,
        prompt: str,
        model: str,
        output_path: Path | str,
        image_urls: list[str] | tuple[str, ...] = (),
        aspect_ratio: str | None = None,
        image_size: str | None = None,
        tier: str | None = None,
        thinking_level: str | None = None,
    ) -> list[str]:
        """Build a shell-free `gsk img` argv compatible with @genspark/cli@1.16.2."""
        exe = self.resolve_binary() or "gsk"
        argv: list[str] = [exe, "img", prompt, "-m", model]
        if aspect_ratio:
            argv.extend(["-r", aspect_ratio])
        if image_size:
            argv.extend(["-s", image_size])

        # Model-gated flags per @genspark/cli@1.16.2 documentation.
        gen_spec = GENSPARK_GENERATION_MODELS.get(model)
        if tier and (gen_spec.tier_supported if gen_spec else model == "gpt-image-2.5"):
            argv.extend(["--tier", tier])
        if thinking_level and (
            gen_spec.thinking_level_supported if gen_spec else model == "nano-banana-2.1"
        ):
            argv.extend(["--thinking_level", thinking_level])

        argv.extend(["-o", str(output_path), "--output", "json", "--no-input"])
        if image_urls:
            argv.append("-i")
            argv.extend([str(item) for item in image_urls])
        return argv

    def build_analyze_argv(
        self,
        *,
        prompt: str,
        image_urls: list[str] | tuple[str, ...],
    ) -> list[str]:
        """Build a shell-free `gsk analyze` argv."""
        exe = self.resolve_binary() or "gsk"
        argv: list[str] = [exe, "analyze", "-r", prompt, "--output", "json", "--no-input"]
        if image_urls:
            argv.append("-i")
            argv.extend([str(item) for item in image_urls])
        return argv

    @staticmethod
    def parse_img_response(stdout: str, stderr: str) -> dict[str, Any]:
        """Extract JSON envelope plus stderr task_id and remote URL fallbacks."""
        envelope = _extract_json_envelope(stdout)
        task_id: str | None = None
        remote_url: str | None = None
        image_urls: list[str] = []

        data = envelope.get("data") if isinstance(envelope.get("data"), dict) else {}
        items = data.get("generated_images")
        if isinstance(items, list):
            for entry in items:
                if not isinstance(entry, dict):
                    continue
                if not task_id and entry.get("task_id"):
                    task_id = str(entry["task_id"])
                urls = entry.get("image_urls")
                if isinstance(urls, list):
                    image_urls.extend(str(u) for u in urls if u)

        if not image_urls and isinstance(data.get("url"), str):
            image_urls.append(data["url"])

        if image_urls:
            remote_url = image_urls[0]

        if not task_id:
            match = _SUMMARY_TASK_RE.search(stderr) or _SUBMITTED_TASK_RE.search(stderr)
            if match:
                task_id = match.group(1).rstrip(",")
        if not remote_url:
            url_match = _SUMMARY_URL_RE.search(stderr)
            if url_match and url_match.group(1) != "-":
                remote_url = url_match.group(1)

        return {
            "envelope": envelope,
            "status": envelope.get("status"),
            "message": envelope.get("message"),
            "task_id": task_id,
            "remote_url": remote_url,
            "image_urls": image_urls,
        }

    def _recover_download(self, remote_url: str, output_path: Path) -> None:
        """Recover an already-generated remote image without re-submitting a paid call."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        binary = self.resolve_binary()
        if binary:
            proc = subprocess.run(
                [binary, "download", remote_url, "--save", str(output_path), "--no-input"],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode == 0 and output_path.is_file() and output_path.stat().st_size > 0:
                return

        if remote_url.startswith(("https://", "http://")):
            req = urllib.request.Request(remote_url, headers={"User-Agent": "hoi4-portrait-harness/0.1"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
            if data:
                output_path.write_bytes(data)
                return

        raise GensparkError(
            f"Download-only recovery failed for already-generated URL {remote_url}",
            remote_url=remote_url,
            exit_code=LOCAL_SAVE_FAILED_EXIT_CODE,
        )

    def run_img(
        self,
        *,
        prompt: str,
        model: str,
        output_path: Path,
        image_urls: list[str] | tuple[str, ...] = (),
        aspect_ratio: str | None = None,
        image_size: str | None = None,
        tier: str | None = None,
        thinking_level: str | None = None,
        dry_run: bool = False,
    ) -> GensparkCallResult:
        """Run `gsk img` (or plan it in dry-run) with exit-code-4 download recovery."""
        argv = self.build_img_argv(
            prompt=prompt,
            model=model,
            output_path=output_path,
            image_urls=image_urls,
            aspect_ratio=aspect_ratio,
            image_size=image_size,
            tier=tier,
            thinking_level=thinking_level,
        )
        if dry_run:
            return GensparkCallResult(argv=argv, dry_run=True, output_path=str(output_path))

        binary = self.resolve_binary()
        if not binary:
            raise GensparkError(
                "Genspark CLI (`gsk`) is not installed. Run: npm install -g @genspark/cli && gsk login"
            )
        argv[0] = binary
        output_path.parent.mkdir(parents=True, exist_ok=True)

        proc = subprocess.run(argv, capture_output=True, text=True, timeout=self.timeout_s)
        parsed = self.parse_img_response(proc.stdout, proc.stderr)
        task_id = parsed["task_id"]
        remote_url = parsed["remote_url"]

        if proc.returncode == LOCAL_SAVE_FAILED_EXIT_CODE and remote_url:
            self._recover_download(remote_url, output_path)
            return GensparkCallResult(
                argv=argv,
                dry_run=False,
                task_id=task_id,
                remote_url=remote_url,
                output_path=str(output_path),
                recovered_download=True,
                payload=parsed["envelope"],
            )

        if proc.returncode != 0:
            err_detail = parsed.get("message") or proc.stderr.strip() or proc.stdout.strip()
            raise GensparkError(
                f"gsk img ({model}) failed with exit code {proc.returncode}: {err_detail}",
                task_id=task_id,
                remote_url=remote_url,
                exit_code=proc.returncode,
            )

        if parsed.get("status") not in (None, "ok"):
            raise GensparkError(
                f"gsk img ({model}) returned status={parsed.get('status')}: {parsed.get('message')}",
                task_id=task_id,
                remote_url=remote_url,
            )

        if not output_path.is_file() or output_path.stat().st_size == 0:
            if remote_url:
                self._recover_download(remote_url, output_path)
                return GensparkCallResult(
                    argv=argv,
                    dry_run=False,
                    task_id=task_id,
                    remote_url=remote_url,
                    output_path=str(output_path),
                    recovered_download=True,
                    payload=parsed["envelope"],
                )
            raise GensparkError(
                f"gsk img ({model}) succeeded without producing output file: {output_path}",
                task_id=task_id,
                remote_url=remote_url,
            )

        return GensparkCallResult(
            argv=argv,
            dry_run=False,
            task_id=task_id,
            remote_url=remote_url,
            output_path=str(output_path),
            recovered_download=False,
            payload=parsed["envelope"],
        )

    def remove_background(
        self, input_path: Path, output_path: Path, *, dry_run: bool = False
    ) -> GensparkCallResult:
        """Cut out portrait subject using `fal-bria-rmbg`."""
        return self.run_img(
            prompt="Remove background cleanly while preserving hair, glasses, and collar edges",
            model="fal-bria-rmbg",
            output_path=output_path,
            image_urls=[str(input_path)],
            dry_run=dry_run,
        )

    def segment_bbox(
        self, input_path: Path, target_prompt: str, output_path: Path, *, dry_run: bool = False
    ) -> GensparkCallResult:
        """Extract a specific person from a scene/group photo using `bbox-segment`."""
        return self.run_img(
            prompt=target_prompt,
            model="bbox-segment",
            output_path=output_path,
            image_urls=[str(input_path)],
            dry_run=dry_run,
        )

    def upscale(
        self, input_path: Path, output_path: Path, *, dry_run: bool = False
    ) -> GensparkCallResult:
        """Upscale tiny archival source scans using `fal-ai/recraft-clarity-upscale`."""
        return self.run_img(
            prompt="Upscale portrait photograph preserving natural facial features and grain",
            model="fal-ai/recraft-clarity-upscale",
            output_path=output_path,
            image_urls=[str(input_path)],
            dry_run=dry_run,
        )

    def stylize(
        self,
        input_path: Path,
        prompt: str,
        output_path: Path,
        *,
        model: str = "gpt-image-2.5",
        style_refs: list[str] | tuple[str, ...] = (),
        aspect_ratio: str = "3:4",
        image_size: str = "1k",
        tier: str | None = "sunburst",
        thinking_level: str | None = None,
        dry_run: bool = False,
    ) -> GensparkCallResult:
        """Colorize/stylize portrait via image-to-image generation."""
        spec = GENSPARK_GENERATION_MODELS.get(model) or GENSPARK_UTILITY_MODELS.get(model)
        refs = [str(input_path), *[str(ref) for ref in style_refs]]
        if spec and len(refs) > spec.max_refs:
            refs = refs[: spec.max_refs]
        return self.run_img(
            prompt=prompt,
            model=model,
            output_path=output_path,
            image_urls=refs,
            aspect_ratio=aspect_ratio,
            image_size=image_size,
            tier=tier,
            thinking_level=thinking_level,
            dry_run=dry_run,
        )

    def analyze_qa(
        self,
        source_path: Path,
        final_path: Path,
        prompt: str,
        *,
        dry_run: bool = False,
    ) -> GensparkCallResult:
        """Run optional VLM visual QA via `gsk analyze`."""
        argv = self.build_analyze_argv(
            prompt=prompt,
            image_urls=[str(source_path), str(final_path)],
        )
        if dry_run:
            return GensparkCallResult(argv=argv, dry_run=True)

        binary = self.resolve_binary()
        if not binary:
            raise GensparkError("Genspark CLI (`gsk`) is not installed.")
        argv[0] = binary
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=120)
        envelope = _extract_json_envelope(proc.stdout)
        if proc.returncode != 0:
            raise GensparkError(
                f"gsk analyze failed with exit code {proc.returncode}: {proc.stderr.strip() or proc.stdout.strip()}",
                exit_code=proc.returncode,
            )
        return GensparkCallResult(
            argv=argv,
            dry_run=False,
            payload=envelope,
            raw_text=proc.stdout,
        )
