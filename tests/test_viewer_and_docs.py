"""Pure Python stdlib verification suite for the multi-case WebGL2 viewer, LICENSE, and README."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
VIEWER_PATH = DOCS_DIR / "index.html"
README_PATH = REPO_ROOT / "README.md"
LICENSE_PATH = REPO_ROOT / "LICENSE"

# Guardrail patterns (constructed dynamically so the test file itself has zero literal triggers)
FORBIDDEN_IMPI_PII = [
    re.compile(r"escenario\s*3", re.IGNORECASE),
    re.compile(r"tv[\s_-]*mount", re.IGNORECASE),
    re.compile(r"\besim" + r"e\b", re.IGNORECASE),
    re.compile(r"azcapot" + r"zalco", re.IGNORECASE),
    re.compile(r"\bip" + r"n\b", re.IGNORECASE),
    re.compile(r"carlos_" + r"hok@", re.IGNORECASE),
    re.compile(r"[a-z0-9._%+-]+@(?:hotmail|gmail|outlook|yahoo)\.[a-z]{2,}", re.IGNORECASE),
]

FORBIDDEN_CDN_TOKENS = [
    "unpkg",
    "jsdelivr",
    "cdnjs",
    "fonts.googleapis",
    "three@",
]

EXPECTED_STL_ASSETS = [
    "./assets/01-cantilever-jib-crane/jib_crane.stl",
    "./assets/02-gusseted-bracket/gusseted_bracket.stl",
    "./assets/03-ue-cnc-bracket/machine_mount_baseline.stl",
    "./assets/03-ue-cnc-bracket/machine_mount_cnc_lightened.stl",
]

REQUIRED_PALETTE_TOKENS = [
    "#0F172A",
    "#0284C7",
    "#0F766E",
    "#F8FAFC",
]


class TestViewerAndDocs(unittest.TestCase):
    """Verify MIT LICENSE, README disclaimer & cases, zero-CDN WebGL2 viewer, and asset links."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.license_text = LICENSE_PATH.read_text(encoding="utf-8")
        cls.readme_text = README_PATH.read_text(encoding="utf-8")
        cls.viewer_html = VIEWER_PATH.read_text(encoding="utf-8")

    def test_license_exists_and_is_mit(self) -> None:
        self.assertTrue(LICENSE_PATH.is_file(), "LICENSE file missing")
        self.assertIn("MIT License", self.license_text)
        self.assertIn("Carlos Hoyos", self.license_text)

    def test_readme_lists_all_cases_and_disclaimer(self) -> None:
        self.assertIn("01-cantilever-jib-crane", self.readme_text)
        self.assertIn("02-gusseted-bracket", self.readme_text)
        self.assertIn("03-ue-cnc-bracket", self.readme_text)
        self.assertIn("Engineering Scope & Liability Disclaimer", self.readme_text)
        self.assertIn("Resumen en Español (Portafolio CAD y FEA)", self.readme_text)

    def test_zero_impi_or_pii_leakage(self) -> None:
        targets = {
            "README.md": self.readme_text,
            "LICENSE": self.license_text,
            "docs/index.html": self.viewer_html,
        }
        for name, content in targets.items():
            for pat in FORBIDDEN_IMPI_PII:
                self.assertIsNone(
                    pat.search(content),
                    f"Forbidden pattern {pat.pattern!r} found in {name}",
                )

    def test_viewer_uses_webgl2_and_zero_cdns(self) -> None:
        self.assertIn("webgl2", self.viewer_html.lower())
        self.assertIn('getContext("webgl2"', self.viewer_html)
        lower_html = self.viewer_html.lower()
        for token in FORBIDDEN_CDN_TOKENS:
            self.assertNotIn(token, lower_html, f"Forbidden CDN token found: {token}")

    def test_viewer_references_all_four_stl_and_all_assets_exist(self) -> None:
        for stl_rel in EXPECTED_STL_ASSETS:
            self.assertIn(stl_rel, self.viewer_html, f"Missing STL reference: {stl_rel}")

        referenced = sorted(set(re.findall(r"\./assets/[A-Za-z0-9._/-]+", self.viewer_html)))
        self.assertGreaterEqual(len(referenced), 12, "Expected .stl/.step/.dxf assets for all 4 models")
        for rel_path in referenced:
            disk_path = DOCS_DIR / rel_path.lstrip("./")
            self.assertTrue(disk_path.is_file(), f"Referenced asset missing on disk: {disk_path}")
            self.assertGreater(disk_path.stat().st_size, 0, f"Referenced asset is empty: {disk_path}")

    def test_viewer_uses_brand_palette_tokens(self) -> None:
        upper_html = self.viewer_html.upper()
        for token in REQUIRED_PALETTE_TOKENS:
            self.assertIn(token.upper(), upper_html, f"Missing palette token {token} in docs/index.html")


if __name__ == "__main__":
    unittest.main()
