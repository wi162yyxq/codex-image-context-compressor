from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw


REPO_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = REPO_ROOT / "plugins" / "image-context-compressor"


class LauncherTests(unittest.TestCase):
    def test_launcher_handles_unicode_path_and_preserves_webp_output(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image_path = root / "测试 图片.bmp"
            image = Image.new("RGB", (2200, 1400), "white")
            draw = ImageDraw.Draw(image)
            for offset in range(0, 2200, 9):
                draw.line((offset, 0, 2199 - offset, 1399), fill=(offset % 255, 80, 130))
            image.save(image_path, format="BMP")

            event = {
                "tool_name": "view_image",
                "tool_input": {"path": str(image_path)},
                "cwd": str(root),
            }
            environment = os.environ.copy()
            environment["PLUGIN_DATA"] = str(root / "data")

            if os.name == "nt":
                command = [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(PLUGIN_ROOT / "hooks" / "run_hook.ps1"),
                ]
            else:
                command = ["sh", str(PLUGIN_ROOT / "hooks" / "run_hook.sh")]

            result = subprocess.run(
                command,
                input=json.dumps(event, ensure_ascii=False).encode("utf-8"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=environment,
                check=True,
            )
            output = json.loads(result.stdout.decode("utf-8"))
            output_path = Path(output["hookSpecificOutput"]["updatedInput"]["path"])
            self.assertTrue(output_path.is_file())
            self.assertEqual(output_path.suffix, ".webp")
            self.assertLess(output_path.stat().st_size, image_path.stat().st_size)


if __name__ == "__main__":
    unittest.main()
