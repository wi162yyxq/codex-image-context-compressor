#!/usr/bin/env python3
"""Compress images before the Codex view_image tool puts them in context."""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageOps, features
except Exception as exc:  # Pillow is optional so the hook can fall back safely.
    sys.stderr.write(f"image-context-compressor: Pillow unavailable: {exc}\n")
    sys.stdout.write("{}\n")
    raise SystemExit(0)


SCRIPT_VERSION = "0.2.2"
CACHE_SCHEMA = "webp-q92-v1"
DEFAULT_MIN_BYTES = 64 * 1024
DEFAULT_MAX_SIDE = 4096
DEFAULT_QUALITY = 92
DEFAULT_FALLBACK_QUALITY = 88
DEFAULT_CACHE_LIMIT_BYTES = 512 * 1024 * 1024
SOFT_TARGET_BYTES = 3 * 1024 * 1024
HARD_TARGET_BYTES = 6 * 1024 * 1024
PASSTHROUGH_SUFFIXES = {
    ".gif",
    ".ico",
    ".pdf",
    ".svg",
    ".tif",
    ".tiff",
}


def env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, value))


def plugin_data_dir() -> Path:
    configured = os.environ.get("PLUGIN_DATA")
    if configured:
        return Path(configured)
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "Codex" / "image-context-compressor"
    return Path.home() / ".codex" / "image-context-compressor-data"


def append_log(message: str) -> None:
    try:
        log_dir = plugin_data_dir() / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        with (log_dir / "compressor.log").open("a", encoding="utf-8") as handle:
            handle.write(f"{stamp} {message}\n")
    except Exception:
        pass


def write_json(payload: dict[str, Any]) -> None:
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.write(b"\n")
    sys.stdout.buffer.flush()


def no_op() -> None:
    write_json({})


def read_event() -> dict[str, Any]:
    event_path = os.environ.get("CODEX_IMAGE_COMPRESSOR_EVENT_PATH")
    if event_path:
        raw = Path(event_path).read_bytes()
    else:
        raw = sys.stdin.buffer.read()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    if not raw:
        return {}
    return json.loads(raw.decode("utf-8"))


def find_path_input(tool_input: dict[str, Any]) -> tuple[str, str] | None:
    for key in ("path", "file_path", "image_path"):
        value = tool_input.get(key)
        if isinstance(value, str) and value.strip():
            return key, value
    return None


def resolve_image_path(raw_path: str, cwd: str) -> Path | None:
    try:
        expanded = os.path.expandvars(os.path.expanduser(raw_path))
        candidate = Path(expanded)
        if not candidate.is_absolute():
            candidate = Path(cwd) / candidate
        candidate = candidate.resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        return None
    return candidate if candidate.is_file() else None


def image_mode(image: Image.Image) -> str:
    if image.mode in ("RGBA", "LA"):
        return "RGBA"
    if image.mode == "P" and "transparency" in image.info:
        return "RGBA"
    return "RGB"


def resize_to_limit(image: Image.Image, max_side: int) -> Image.Image:
    if max(image.size) <= max_side:
        return image
    resized = image.copy()
    resized.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return resized


def encode_webp(
    source: Image.Image,
    max_side: int,
    quality: int,
    icc_profile: bytes | None,
) -> tuple[bytes, tuple[int, int]]:
    candidate = resize_to_limit(source, max_side)
    if candidate.mode not in ("RGB", "RGBA"):
        candidate = candidate.convert(image_mode(candidate))

    buffer = io.BytesIO()
    save_options: dict[str, Any] = {
        "format": "WEBP",
        "quality": quality,
        "method": 6,
    }
    if icc_profile and len(icc_profile) <= 512 * 1024:
        save_options["icc_profile"] = icc_profile
    candidate.save(buffer, **save_options)
    return buffer.getvalue(), candidate.size


def choose_encoding(
    image: Image.Image,
    max_side: int,
    quality: int,
    fallback_quality: int,
    icc_profile: bytes | None,
) -> tuple[bytes, tuple[int, int], int, int]:
    attempts: list[tuple[int, int]] = [
        (max_side, quality),
        (max_side, fallback_quality),
    ]
    if max_side > 3072:
        attempts.extend(
            [
                (3072, quality),
                (3072, fallback_quality),
            ]
        )

    encoded: list[tuple[bytes, tuple[int, int], int, int]] = []
    for attempt_side, attempt_quality in attempts:
        data, dimensions = encode_webp(image, attempt_side, attempt_quality, icc_profile)
        encoded.append((data, dimensions, attempt_side, attempt_quality))
        if len(data) <= SOFT_TARGET_BYTES:
            return encoded[-1]

    for item in encoded:
        if len(item[0]) <= HARD_TARGET_BYTES:
            return item
    return min(encoded, key=lambda item: len(item[0]))


def prune_cache(cache_dir: Path, cache_limit_bytes: int) -> None:
    try:
        files = sorted(
            (entry for entry in cache_dir.glob("*.webp") if entry.is_file()),
            key=lambda entry: entry.stat().st_mtime_ns,
        )
        total = sum(entry.stat().st_size for entry in files)
        while files and total > cache_limit_bytes:
            entry = files.pop(0)
            size = entry.stat().st_size
            entry.unlink(missing_ok=True)
            total -= size
    except OSError:
        pass


def atomic_write(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=".image-context-",
        suffix=".webp",
        dir=target.parent,
    )
    os.close(file_descriptor)
    temporary = Path(temporary_name)
    try:
        temporary.write_bytes(data)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def compress(image_path: Path, min_bytes: int, max_side: int, quality: int) -> dict[str, Any]:
    if not features.check("webp"):
        return {}
    if image_path.suffix.lower() in PASSTHROUGH_SUFFIXES:
        return {}

    stat = image_path.stat()
    if stat.st_size < min_bytes:
        return {}

    cache_dir = plugin_data_dir() / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(
        (
            f"{CACHE_SCHEMA}|{SCRIPT_VERSION}|{image_path}|{stat.st_size}|"
            f"{stat.st_mtime_ns}|{max_side}|{quality}"
        ).encode("utf-8", errors="surrogatepass")
    ).hexdigest()[:32]
    cache_path = cache_dir / f"{key}.webp"

    if cache_path.is_file() and cache_path.stat().st_size > 0:
        return {
            "path": str(cache_path),
            "original_bytes": stat.st_size,
            "compressed_bytes": cache_path.stat().st_size,
        }

    with Image.open(image_path) as opened:
        if getattr(opened, "is_animated", False):
            return {}
        opened.load()
        oriented = ImageOps.exif_transpose(opened)
        normalized = oriented.convert(image_mode(oriented))
        icc_profile = opened.info.get("icc_profile")

    fallback_quality = env_int(
        "CODEX_IMAGE_COMPRESSOR_FALLBACK_QUALITY",
        DEFAULT_FALLBACK_QUALITY,
        60,
        98,
    )
    encoded, dimensions, used_side, used_quality = choose_encoding(
        normalized,
        max_side,
        quality,
        fallback_quality,
        icc_profile,
    )

    if len(encoded) >= int(stat.st_size * 0.95):
        return {}

    atomic_write(cache_path, encoded)
    prune_cache(
        cache_dir,
        env_int(
            "CODEX_IMAGE_COMPRESSOR_CACHE_LIMIT_BYTES",
            DEFAULT_CACHE_LIMIT_BYTES,
            64 * 1024 * 1024,
            4 * 1024 * 1024 * 1024,
        ),
    )
    append_log(
        f"{image_path.name}: {stat.st_size} -> {len(encoded)} bytes, "
        f"{dimensions[0]}x{dimensions[1]}, q={used_quality}, max_side={used_side}"
    )
    return {
        "path": str(cache_path),
        "original_bytes": stat.st_size,
        "compressed_bytes": len(encoded),
        "width": dimensions[0],
        "height": dimensions[1],
        "quality": used_quality,
    }


def main() -> int:
    try:
        event = read_event()
        if event.get("tool_name") != "view_image":
            no_op()
            return 0

        tool_input = event.get("tool_input")
        if not isinstance(tool_input, dict):
            no_op()
            return 0

        path_input = find_path_input(tool_input)
        if not path_input:
            no_op()
            return 0

        input_key, raw_path = path_input
        cwd = event.get("cwd") if isinstance(event.get("cwd"), str) else os.getcwd()
        image_path = resolve_image_path(raw_path, cwd)
        if image_path is None:
            no_op()
            return 0

        cache_dir = (plugin_data_dir() / "cache").resolve(strict=False)
        try:
            image_path.relative_to(cache_dir)
            no_op()
            return 0
        except ValueError:
            pass

        result = compress(
            image_path,
            env_int(
                "CODEX_IMAGE_COMPRESSOR_MIN_BYTES",
                DEFAULT_MIN_BYTES,
                0,
                100 * 1024 * 1024,
            ),
            env_int(
                "CODEX_IMAGE_COMPRESSOR_MAX_SIDE",
                DEFAULT_MAX_SIDE,
                512,
                16384,
            ),
            env_int(
                "CODEX_IMAGE_COMPRESSOR_QUALITY",
                DEFAULT_QUALITY,
                60,
                100,
            ),
        )
        if not result:
            no_op()
            return 0

        updated_input = dict(tool_input)
        updated_input[input_key] = result["path"]
        before_mib = result["original_bytes"] / (1024 * 1024)
        after_mib = result["compressed_bytes"] / (1024 * 1024)
        write_json(
            {
                "systemMessage": (
                    f"Image context compressed: {image_path.name} "
                    f"{before_mib:.2f} MiB -> {after_mib:.2f} MiB"
                ),
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "allow",
                    "updatedInput": updated_input,
                },
            }
        )
        return 0
    except Exception:
        append_log(traceback.format_exc())
        no_op()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
