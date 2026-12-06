from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = PLUGIN_ROOT / "hooks" / "compress_image.py"


class CompressorTests(unittest.TestCase):
    def run_hook(self, image_path: Path, data_dir: Path) -> dict:
        event = {
            "tool_name": "view_image",
            "tool_input": {"path": str(image_path)},
            "cwd": str(image_path.parent),
        }
        environment = os.environ.copy()
        environment["PLUGIN_DATA"] = str(data_dir)
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps(event).encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment,
            check=True,
        )
        return json.loads(result.stdout.decode("utf-8"))

    def test_large_image_is_compressed_without_downscaling(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image_path = root / "screenshot with spaces.bmp"
            image = Image.new("RGB", (2200, 1400), "white")
            draw = ImageDraw.Draw(image)
            for offset in range(0, 2200, 7):
                draw.line((offset, 0, 2199 - offset, 1399), fill=(offset % 255, 80, 130))
            draw.text((80, 80), "Small UI text 12px Sample", fill="black")
            image.save(image_path, format="BMP")

            output = self.run_hook(image_path, root / "data")
            output_path = Path(
                output["hookSpecificOutput"]["updatedInput"]["path"]
            )
            self.assertTrue(output_path.is_file())
            self.assertEqual(output_path.suffix, ".webp")
            self.assertLess(output_path.stat().st_size, image_path.stat().st_size)
            with Image.open(output_path) as compressed:
                self.assertEqual(compressed.size, image.size)

    def test_small_image_is_left_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image_path = root / "small.png"
            Image.new("RGB", (32, 32), "red").save(image_path)
            output = self.run_hook(image_path, root / "data")
            self.assertEqual(output, {})

    def test_non_view_image_tool_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image_path = root / "sample.png"
            Image.new("RGB", (800, 800), "blue").save(image_path)
            event = {
                "tool_name": "exec_command",
                "tool_input": {"path": str(image_path)},
                "cwd": str(root),
            }
            environment = os.environ.copy()
            environment["PLUGIN_DATA"] = str(root / "data")
            result = subprocess.run(
                [sys.executable, str(SCRIPT)],
                input=json.dumps(event).encode("utf-8"),
                stdout=subprocess.PIPE,
                env=environment,
                check=True,
            )
            self.assertEqual(json.loads(result.stdout.decode("utf-8")), {})


if __name__ == "__main__":
    unittest.main()
