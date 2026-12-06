from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "manage_hook.py"
SPEC = importlib.util.spec_from_file_location("manage_hook", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class ManageHookTests(unittest.TestCase):
    def test_install_preserves_existing_hooks_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            hooks_path = root / "hooks.json"
            hooks_path.write_text(
                json.dumps(
                    {
                        "hooks": {
                            "PreToolUse": [
                                {
                                    "matcher": "^Bash$",
                                    "hooks": [{"type": "command", "command": "echo preserved"}],
                                }
                            ]
                        }
                    }
                ),
                encoding="utf-8",
            )
            python = root / "python"
            compressor = root / "image-context-compressor" / "compress_image.py"
            python.write_text("", encoding="utf-8")
            compressor.parent.mkdir()
            compressor.write_text("", encoding="utf-8")

            MODULE.install_hook(hooks_path, python, compressor)
            MODULE.install_hook(hooks_path, python, compressor)
            data = json.loads(hooks_path.read_text(encoding="utf-8"))
            groups = data["hooks"]["PreToolUse"]
            self.assertEqual(len(groups), 2)
            self.assertTrue(any(group.get("matcher") == "^Bash$" for group in groups))
            ours = [group for group in groups if MODULE.group_is_ours(group)]
            self.assertEqual(len(ours), 1)
            self.assertEqual(ours[0]["hooks"][0]["statusMessage"], MODULE.STATUS_MESSAGE)

    def test_remove_only_removes_our_hook(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            hooks_path = root / "hooks.json"
            hooks_path.write_text(
                json.dumps(
                    {
                        "hooks": {
                            "PreToolUse": [
                                {
                                    "matcher": "^Bash$",
                                    "hooks": [{"type": "command", "command": "echo preserved"}],
                                },
                                {
                                    "matcher": "^view_image$",
                                    "hooks": [
                                        {
                                            "type": "command",
                                            "command": "python image-context-compressor/compress_image.py",
                                        }
                                    ],
                                },
                            ]
                        }
                    }
                ),
                encoding="utf-8",
            )
            MODULE.remove_hook(hooks_path)
            data = json.loads(hooks_path.read_text(encoding="utf-8"))
            groups = data["hooks"]["PreToolUse"]
            self.assertEqual(len(groups), 1)
            self.assertEqual(groups[0]["matcher"], "^Bash$")


if __name__ == "__main__":
    unittest.main()
