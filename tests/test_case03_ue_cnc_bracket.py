"""Deterministic unit tests for Case Study 03 (Generic Industrial Machine Mount u_e CNC Lightening).

Pure Python stdlib unittest suite verifying CAD deliverables, published web assets,
CalculiX *STATIC + *BUCKLE verification gates, CNC manufacturability constraints,
SVG XML/CIELAB integrity, bilingual README structure, and zero IMPI/PII leakage.
"""

from __future__ import annotations

import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CASE_DIR = REPO_ROOT / "cases" / "03-ue-cnc-bracket"
OUT_DIR = CASE_DIR / "outputs"
DOCS_ASSETS_DIR = REPO_ROOT / "docs" / "assets" / "03-ue-cnc-bracket"


class TestCase03UeCncBracket(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.export_metrics = json.loads(
            (OUT_DIR / "export_metrics.json").read_text(encoding="utf-8")
        )
        cls.readme_text = (CASE_DIR / "README.md").read_text(encoding="utf-8")
        cls.svg_text = (OUT_DIR / "ue_cnc_comparison.svg").read_text(encoding="utf-8")

    def test_required_outputs_exist_and_non_empty(self) -> None:
        expected_outputs = [
            "machine_mount_baseline.FCStd",
            "machine_mount_baseline.step",
            "machine_mount_baseline.dxf",
            "machine_mount_baseline.stl",
            "machine_mount_cnc_lightened.FCStd",
            "machine_mount_cnc_lightened.step",
            "machine_mount_cnc_lightened.dxf",
            "machine_mount_cnc_lightened.stl",
            "export_metrics.json",
            "metrics.json",
            "ue_cnc_comparison.svg",
        ]
        for fname in expected_outputs:
            fpath = OUT_DIR / fname
            self.assertTrue(fpath.is_file(), f"Missing output file: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0, f"Empty output file: {fpath}")

    def test_published_docs_assets_exist_and_non_empty(self) -> None:
        expected_assets = [
            "machine_mount_baseline.step",
            "machine_mount_baseline.dxf",
            "machine_mount_baseline.stl",
            "machine_mount_cnc_lightened.step",
            "machine_mount_cnc_lightened.dxf",
            "machine_mount_cnc_lightened.stl",
        ]
        for fname in expected_assets:
            fpath = DOCS_ASSETS_DIR / fname
            self.assertTrue(fpath.is_file(), f"Missing published asset: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0, f"Empty published asset: {fpath}")

    def test_export_metrics_both_models_valid(self) -> None:
        for key in ("baseline", "cnc_lightened"):
            self.assertIn(key, self.export_metrics)
            entry = self.export_metrics[key]
            self.assertEqual(entry["solid_count"], 1)
            self.assertEqual(entry["density_kg_m3"], 2700.0)
            self.assertEqual(entry["bounding_box_mm"], {"x": 220.0, "y": 120.0, "z": 14.0})
            for ext in ("step", "stl", "dxf"):
                self.assertIsNotNone(entry["artifacts"][ext], f"{key} missing {ext} artifact")

    def test_mass_reduction_and_ue_physics_gates(self) -> None:
        comp = self.metrics["comparison"]
        mass_red = float(comp["mass_reduction_pct"])
        self.assertGreaterEqual(mass_red, 15.0)
        self.assertLessEqual(mass_red, 30.0)

        ue_ratio = float(comp["removed_to_retained_ue_ratio"])
        self.assertGreater(ue_ratio, 0.0)
        self.assertLess(ue_ratio, 0.65)

    def test_cnc_manufacturability_constraints(self) -> None:
        cnc = self.metrics["cnc_audit"]
        self.assertEqual(float(cnc["r_min_mm"]), 4.0)
        self.assertGreaterEqual(float(cnc["min_pocket_fillet_mm"]), 4.0)
        self.assertGreaterEqual(float(cnc["min_pocket_fillet_mm"]), 5.0)
        self.assertTrue(cnc["fillet_filter_ok"])
        self.assertTrue(cnc["collar_clearance_ok"])
        self.assertGreaterEqual(float(cnc["min_collar_ratio_D"]), 2.5)
        self.assertTrue(cnc["outer_rib_ok"])
        self.assertGreaterEqual(float(cnc["min_outer_rib_mm"]), 10.0)

    def test_fea_stress_buckling_and_zero_negative_jacobians(self) -> None:
        for stage_key in ("baseline_fea", "lightened_fea"):
            fea = self.metrics[stage_key]
            self.assertGreaterEqual(
                float(fea["factor_of_safety_yield"]),
                2.0,
                f"{stage_key} yield FoS below 2.0",
            )
            self.assertGreater(
                float(fea["buckle_lambda_1"]),
                2.0,
                f"{stage_key} *BUCKLE lambda_1 must be > 2.0",
            )
            self.assertEqual(
                int(fea["negative_jacobians"]),
                0,
                f"{stage_key} must have 0 negative Jacobians",
            )
            jac = fea["jacobian_audit"]
            self.assertEqual(int(jac["gauss_negative_jacobians"]), 0)
            self.assertEqual(int(jac["ccx_log_negative_jacobians"]), 0)
            self.assertEqual(int(jac["negative_jacobians"]), 0)
            self.assertGreater(float(jac["min_det_j"]), 0.0)

    def test_svg_well_formed_and_cielab_inferno(self) -> None:
        root = ET.fromstring(self.svg_text)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("#FFFFFF", self.svg_text)
        self.assertIn("infernoBar", self.svg_text)
        self.assertIn("#140B34", self.svg_text)
        self.assertIn("#FCFFA4", self.svg_text)
        self.assertIn('rx="0"', self.svg_text)

    def test_readme_bilingual_structure(self) -> None:
        self.assertIn("# Case Study 03:", self.readme_text)
        self.assertIn(
            "<details>\n<summary>Resumen en Español (Caso de Estudio 03)</summary>",
            self.readme_text,
        )
        self.assertIn("./outputs/ue_cnc_comparison.svg", self.readme_text)

    def test_zero_forbidden_impi_or_pii_strings(self) -> None:
        # Assemble audit patterns programmatically so this test file contains zero literal PII/IP strings
        forbidden_patterns = [
            r"\b" + "esime" + r"\b",
            r"\b" + "azcapo" + "tzalco" + r"\b",
            r"\b" + "escenario" + r"\s*3\b",
            r"\b" + "tv" + r"[\s_-]*mount\b",
            r"\b" + "soporte" + r"\s+tv\b",
            r"\b" + "ipn" + r"\b",
            r"\b" + "tesis" + r"\b",
            r"\b" + "thesis" + r"\b",
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        ]
        compiled = [re.compile(pat, re.IGNORECASE) for pat in forbidden_patterns]

        files_to_scan = [
            CASE_DIR / "build_ue_cnc_bracket.py",
            CASE_DIR / "README.md",
            OUT_DIR / "metrics.json",
            OUT_DIR / "export_metrics.json",
            OUT_DIR / "ue_cnc_comparison.svg",
        ]
        for fpath in files_to_scan:
            text = fpath.read_text(encoding="utf-8", errors="replace")
            for pat in compiled:
                match = pat.search(text)
                self.assertIsNone(
                    match,
                    f"Forbidden IMPI/PII pattern {pat.pattern!r} matched in {fpath.name}: {match.group(0) if match else ''}",
                )


if __name__ == "__main__":
    unittest.main()
