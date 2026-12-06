#!/usr/bin/env python3
"""Install or remove the image-context-compressor user hook safely."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any


STATUS_MESSAGE = "Compressing image for context"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--install", action="store_true")
    action.add_argument("--remove", action="store_true")
    parser.add_argument("--python", type=Path)
    parser.add_argument("--compressor", type=Path)
    parser.add_argument("--hooks-path", type=Path)
    return parser.parse_args()


def default_hooks_path() -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    root = Path(codex_home) if codex_home else Path.home() / ".codex"
    return root / "hooks.json"


def load_hooks(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"hooks": {}}
    with path.open("r", encoding="utf-8-sig") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError(f"{path}: hooks must be a JSON object")
    pre_tool = hooks.setdefault("PreToolUse", [])
    if not isinstance(pre_tool, list):
        raise ValueError(f"{path}: hooks.PreToolUse must be a JSON array")
    return data


def handler_is_ours(handler: Any) -> bool:
    if not isinstance(handler, dict):
        return False
    command = handler.get("command")
    return (
        isinstance(command, str)
        and "image-context-compressor" in command
        and any(
            marker in command
            for marker in ("compress_image.py", "run_hook.ps1", "run_hook.sh")
        )
    )


def group_is_ours(group: Any) -> bool:
    if not isinstance(group, dict):
        return False
    handlers = group.get("hooks")
    return isinstance(handlers, list) and any(handler_is_ours(item) for item in handlers)


def powershell_quote(value: Path) -> str:
    return str(value).replace("'", "''")


def build_command(compressor: Path) -> str:
    runner = compressor.with_name("run_hook.ps1" if os.name == "nt" else "run_hook.sh")
    if os.name == "nt":
        return (
            'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File '
            f'"{powershell_quote(runner)}"'
        )
    return shlex.join(["sh", str(runner)])


def build_group(python: Path, compressor: Path) -> dict[str, Any]:
    return {
        "matcher": "^view_image$",
        "hooks": [
            {
                "type": "command",
                "command": build_command(compressor),
                "timeout": 60,
                "statusMessage": STATUS_MESSAGE,
            }
        ],
    }


def backup_existing(path: Path) -> None:
    if not path.exists():
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(f"{path.name}.bak-{stamp}")
    shutil.copy2(path, backup)


def atomic_write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    backup_existing(path)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
        text=True,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def install_hook(path: Path, python: Path, compressor: Path) -> None:
    if not python.is_file():
        raise FileNotFoundError(f"Python executable not found: {python}")
    if not compressor.is_file():
        raise FileNotFoundError(f"Compressor script not found: {compressor}")

    data = load_hooks(path)
    pre_tool = data["hooks"]["PreToolUse"]
    data["hooks"]["PreToolUse"] = [group for group in pre_tool if not group_is_ours(group)]
    data["hooks"]["PreToolUse"].append(build_group(python.resolve(), compressor.resolve()))
    atomic_write(path, data)


def remove_hook(path: Path) -> None:
    if not path.exists():
        print(f"No hook file found at {path}")
        return

    data = load_hooks(path)
    pre_tool = data["hooks"]["PreToolUse"]
    kept = [group for group in pre_tool if not group_is_ours(group)]
    removed = len(pre_tool) - len(kept)
    data["hooks"]["PreToolUse"] = kept
    atomic_write(path, data)
    print(f"Removed {removed} image-context-compressor hook(s) from {path}")


def main() -> int:
    args = parse_args()
    hooks_path = (args.hooks_path or default_hooks_path()).expanduser().resolve()

    if args.remove:
        remove_hook(hooks_path)
        return 0

    if args.python is None or args.compressor is None:
        raise SystemExit("--python and --compressor are required with --install")
    install_hook(hooks_path, args.python, args.compressor)
    print(f"Installed image-context-compressor hook in {hooks_path}")
    print("Restart Codex, then review and trust the hook in Settings > Hooks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
