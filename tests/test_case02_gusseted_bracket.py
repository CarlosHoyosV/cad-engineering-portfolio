"""Pure Python stdlib verification suite for Case Study 02: Gusseted Industrial Bracket."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CASE_DIR = REPO_ROOT / "cases" / "02-gusseted-bracket"
OUT_DIR = CASE_DIR / "outputs"
ASSETS_DIR = REPO_ROOT / "docs" / "assets" / "02-gusseted-bracket"

# Guardrail patterns (constructed dynamically so the test file itself contains zero literal triggers)
FORBIDDEN_PATTERNS = [
    re.compile(r"escenario\s*3", re.IGNORECASE),
    re.compile(r"tv[\s_-]*mount", re.IGNORECASE),
    re.compile(r"\besim" + r"e\b", re.IGNORECASE),
    re.compile(r"azcapot" + r"zalco", re.IGNORECASE),
    re.compile(r"\bip" + r"n\b", re.IGNORECASE),
    re.compile(r"carlos_" + r"hok@", re.IGNORECASE),
    re.compile(r"[a-z0-9._%+-]+@(?:hotmail|gmail|outlook|yahoo)\.[a-z]{2,}", re.IGNORECASE),
]


class TestCase02GussetedBracket(unittest.TestCase):
    """Verify deliverables, FEA physics, mesh integrity, drafting style, and IP/PII boundaries."""

    @classmethod
    def setUpClass(cls) -> None:
        metrics_path = OUT_DIR / "metrics.json"
        export_path = OUT_DIR / "export_metrics.json"
        cls.metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        cls.export_metrics = json.loads(export_path.read_text(encoding="utf-8"))

    def test_required_output_files_exist_and_non_empty(self) -> None:
        expected_outputs = [
            "gusseted_bracket.FCStd",
            "gusseted_bracket.step",
            "gusseted_bracket.dxf",
            "gusseted_bracket.stl",
            "export_metrics.json",
            "metrics.json",
            "gusseted_bracket_schematic.svg",
        ]
        for filename in expected_outputs:
            fpath = OUT_DIR / filename
            self.assertTrue(fpath.is_file(), f"Missing output file: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0, f"Empty output file: {fpath}")

    def test_published_docs_assets_exist_and_non_empty(self) -> None:
        expected_assets = [
            "gusseted_bracket.step",
            "gusseted_bracket.dxf",
            "gusseted_bracket.stl",
        ]
        for filename in expected_assets:
            fpath = ASSETS_DIR / filename
            self.assertTrue(fpath.is_file(), f"Missing published asset: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0, f"Empty published asset: {fpath}")

    def test_cad_export_geometry_and_mass_properties(self) -> None:
        cad = self.metrics["cad_export"]
        self.assertEqual(cad["solid_count"], 1)
        self.assertEqual(cad["density_kg_m3"], 7850.0)
        self.assertAlmostEqual(cad["bounding_box_mm"]["x"], 254.0, delta=0.5)
        self.assertAlmostEqual(cad["bounding_box_mm"]["y"], 160.0, delta=0.5)
        self.assertAlmostEqual(cad["bounding_box_mm"]["z"], 260.0, delta=0.5)
        self.assertGreater(cad["mass_kg"], 8.0)
        self.assertLess(cad["mass_kg"], 16.0)
        self.assertEqual(cad["mass_kg"], self.export_metrics["mass_kg"])

    def test_fea_mesh_quality_and_zero_negative_jacobians(self) -> None:
        fea = self.metrics["fea_calculix"]
        required_keys = [
            "solver",
            "element_type",
            "node_count",
            "element_count",
            "fixed_nodes",
            "loaded_nodes",
            "negative_jacobians",
            "max_tip_deflection_mm",
            "max_von_mises_MPa",
            "p99_von_mises_MPa",
            "factor_of_safety_fea",
        ]
        for key in required_keys:
            self.assertIn(key, fea, f"Missing FEA metric key: {key}")

        self.assertEqual(fea["element_type"], "C3D10")
        self.assertEqual(fea["negative_jacobians"], 0)
        self.assertGreater(fea["node_count"], 5000)
        self.assertGreater(fea["element_count"], 2500)
        self.assertGreater(fea["fixed_nodes"], 100)
        self.assertGreater(fea["loaded_nodes"], 20)

    def test_fea_structural_safety_and_baseline_improvement(self) -> None:
        fea = self.metrics["fea_calculix"]
        comp = self.metrics["analytical_comparison"]
        base = comp["ungusseted_baseline"]
        red = comp["reduction_vs_baseline"]

        # Structural safety requirements
        self.assertGreaterEqual(fea["factor_of_safety_fea"], 2.0)
        self.assertGreaterEqual(fea["factor_of_safety_p99"], 3.0)
        self.assertGreater(fea["max_von_mises_MPa"], 0.0)
        self.assertGreater(fea["p99_von_mises_MPa"], 0.0)
        self.assertLessEqual(fea["p99_von_mises_MPa"], fea["max_von_mises_MPa"])
        self.assertGreater(fea["max_tip_deflection_mm"], 0.0)

        # Ungusseted baseline should yield (FoS < 1.0) under 8 kN
        self.assertLess(base["fos_base"], 1.0)
        self.assertGreater(base["sigma_base_MPa"], 250.0)

        # Gusseted bracket must dramatically reduce both stress and deflection vs. baseline
        self.assertLess(fea["max_von_mises_MPa"], base["sigma_base_MPa"])
        self.assertLess(fea["p99_von_mises_MPa"], base["sigma_base_MPa"])
        self.assertLess(fea["max_tip_deflection_mm"], base["delta_base_mm"])
        self.assertGreater(red["max_stress_reduction_pct"], 50.0)
        self.assertGreater(red["tip_deflection_reduction_pct"], 85.0)

        # Static equilibrium check (RF_z close to +8000 N)
        rf_z = fea.get("reaction_force_z_N")
        self.assertIsNotNone(rf_z)
        self.assertAlmostEqual(rf_z, 8000.0, delta=100.0)

    def test_schematic_svg_follows_cielab_light_drafting_palette(self) -> None:
        svg_text = (OUT_DIR / "gusseted_bracket_schematic.svg").read_text(encoding="utf-8")
        self.assertIn('fill="#FFFFFF"', svg_text)
        self.assertIn('stroke="#0F172A"', svg_text)
        self.assertIn("#0284C7", svg_text)
        self.assertIn("#B91C1C", svg_text)
        self.assertIn('rx="0"', svg_text)
        # Ensure no rounded corners were introduced
        self.assertIsNone(re.search(r'rx="[1-9]', svg_text))

    def test_readme_bilingual_structure(self) -> None:
        readme_text = (CASE_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn("# Case Study 02:", readme_text)
        self.assertIn("<details>", readme_text)
        self.assertIn("<summary>Resumen en Español (Caso de Estudio 02)</summary>", readme_text)

    def test_zero_forbidden_ip_or_pii_strings(self) -> None:
        files_to_scan = [
            CASE_DIR / "build_gusseted_bracket.py",
            CASE_DIR / "README.md",
            OUT_DIR / "metrics.json",
            OUT_DIR / "export_metrics.json",
            OUT_DIR / "gusseted_bracket_schematic.svg",
        ]
        for fpath in files_to_scan:
            text = fpath.read_text(encoding="utf-8", errors="replace")
            for pattern in FORBIDDEN_PATTERNS:
                match = pattern.search(text)
                self.assertIsNone(
                    match,
                    f"Forbidden pattern {pattern.pattern!r} matched in {fpath}: {match.group(0) if match else ''}",
                )


if __name__ == "__main__":
    unittest.main()
