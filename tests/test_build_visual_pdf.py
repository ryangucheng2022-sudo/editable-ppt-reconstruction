"""Offline unit tests for editable-ppt-reconstruction."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = ROOT / "scripts" / "build_visual_pdf.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("build_visual_pdf", SCRIPT_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestEditablePptReconstruction(unittest.TestCase):
    def test_required_skill_files_exist_and_frontmatter(self) -> None:
        for rel in (
            "SKILL.md",
            "VERSION",
            "LICENSE",
            "README.md",
            "README.zh-CN.md",
            "agents/openai.yaml",
            "references/reconstruction-playbook.md",
            "scripts/build_visual_pdf.py",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"Missing {rel}")

        skill_md = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: editable-ppt-reconstruction", skill_md)
        self.assertIn("ppt-skill-forge", skill_md)

    def test_page_number_and_sha256(self) -> None:
        mod = _load_module()
        self.assertEqual(mod.page_number(Path("slide-01.png")), 1)
        self.assertEqual(mod.page_number(Path("page_12.png")), 12)
        with self.assertRaises(SystemExit):
            mod.page_number(Path("cover.png"))

        with tempfile.TemporaryDirectory() as td:
            fp = Path(td) / "sample.bin"
            fp.write_bytes(b"hello-slide")
            digest = mod.sha256(fp)
            self.assertEqual(len(digest), 64)

    def test_cli_help(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--expected-count", proc.stdout)

    def test_build_visual_pdf_end_to_end_when_reportlab_installed(self) -> None:
        try:
            from PIL import Image  # type: ignore
            import reportlab  # type: ignore # noqa: F401
        except ImportError:
            self.skipTest("Pillow/reportlab not installed in current test environment")

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            img_dir = tmp / "pages"
            img_dir.mkdir()
            for idx, color in enumerate(((20, 40, 80), (60, 100, 140)), start=1):
                Image.new("RGB", (960, 540), color=color).save(img_dir / f"slide-{idx:02d}.png")

            out_pdf = tmp / "deck.pdf"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    str(img_dir),
                    str(out_pdf),
                    "--expected-count",
                    "2",
                    "--title",
                    "Unit Test Deck",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(out_pdf.is_file())
            manifest = json.loads((tmp / "deck.pdf.manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["page_count"], 2)
            self.assertEqual(manifest["duplicate_content_pages"], [])


if __name__ == "__main__":
    unittest.main()
