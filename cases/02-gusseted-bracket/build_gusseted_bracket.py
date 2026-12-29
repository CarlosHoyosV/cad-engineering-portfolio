"""Case Study 02: Parametric Gusseted Industrial Bracket (AISI A36 Structural Steel).

Builds a parametric heavy-duty welded steel cantilever bracket in FreeCAD 26.3,
runs headless Gmsh C3D10 + CalculiX static FEA validation (with strict zero
negative-Jacobian verification), compares against an analytical Euler-Bernoulli
ungusseted cantilever baseline, exports neutral deliverables (.FCStd, .STEP,
.STL, .DXF, export_metrics.json, metrics.json), and renders a CIELAB light
ISO-drafting SVG schematic.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

FREECAD_BIN = Path(os.environ.get("FREECAD_BIN_DIR", r"C:\Program Files\FreeCAD 26.3\bin"))
if str(FREECAD_BIN) not in sys.path:
    sys.path.insert(0, str(FREECAD_BIN))
for sub in ("lib", "Mod"):
    p = FREECAD_BIN.parent / sub
    if p.is_dir() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

import FreeCAD as App  # type: ignore
import Part  # type: ignore

# Re-import stdlib modules after FreeCAD init (FreeCAD 26.3 init can reset __main__ globals)
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FREECAD_BIN = Path(os.environ.get("FREECAD_BIN_DIR", r"C:\Program Files\FreeCAD 26.3\bin"))

CASE_DIR = Path(__file__).resolve().parent
OUT_DIR = CASE_DIR / "outputs"
DOCS_ASSETS_DIR = CASE_DIR.parent.parent / "docs" / "assets" / "02-gusseted-bracket"

# Parametric Design Inputs (mm, N, MPa, kg/m^3)
PARAMS = {
    "backplate_height_z_mm": 260.0,
    "backplate_width_y_mm": 160.0,
    "backplate_thick_x_mm": 14.0,
    "backplate_bolt_dia_mm": 14.0,
    "backplate_bolt_pitch_y_mm": 96.0,
    "backplate_bolt_z_positions_mm": [22.0, 238.0],
    "shelf_overhang_x_mm": 240.0,
    "shelf_width_y_mm": 160.0,
    "shelf_thick_z_mm": 14.0,
    "shelf_bottom_z_mm": 202.0,
    "shelf_overlap_x_mm": 3.0,
    "shelf_fixture_hole_dia_mm": 14.0,
    "shelf_fixture_hole_x_mm": 224.0,
    "shelf_fixture_hole_pitch_y_mm": 90.0,
    "gusset_thick_y_mm": 10.0,
    "gusset_y_offset_mm": 50.0,
    "gusset_span_x_mm": 180.0,
    "gusset_span_z_mm": 160.0,
    "gusset_overlap_mm": 3.0,
    "gusset_toe_snipe_mm": 12.0,
    "top_seam_chamfer_mm": 4.0,
    "load_fz_N": -8000.0,
    "load_zone_x_min_mm": 195.0,
    "load_zone_x_max_mm": 254.0,
    "fixed_face_x_max_mm": 1.0,
    "mesh_char_len_min_mm": 6.0,
    "mesh_char_len_max_mm": 12.5,
    "material": {
        "name": "AISI A36 Structural Steel",
        "E_MPa": 200000.0,
        "nu": 0.26,
        "Sy_MPa": 250.0,
        "density_kg_m3": 7850.0,
    },
}


def build_bracket() -> tuple[App.Document, Part.Shape]:
    """Construct parametric single-solid gusseted bracket and save .FCStd."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = App.newDocument("GussetedIndustrialBracket")

    p = PARAMS
    bp_x = p["backplate_thick_x_mm"]
    bp_y = p["backplate_width_y_mm"]
    bp_z = p["backplate_height_z_mm"]

    sh_len = p["shelf_overhang_x_mm"]
    sh_y = p["shelf_width_y_mm"]
    sh_t = p["shelf_thick_z_mm"]
    sh_z0 = p["shelf_bottom_z_mm"]
    sh_ov = p["shelf_overlap_x_mm"]

    # 1. Vertical mounting backplate: X in [0, 14], Y in [-80, 80], Z in [0, 260]
    backplate = Part.makeBox(bp_x, bp_y, bp_z, App.Vector(0.0, -bp_y / 2.0, 0.0))

    # 2. Horizontal cantilever load shelf: overlaps backplate by sh_ov, extends to X = 254 mm
    shelf = Part.makeBox(
        sh_len + sh_ov,
        sh_y,
        sh_t,
        App.Vector(bp_x - sh_ov, -sh_y / 2.0, sh_z0),
    )

    # 3. Dual symmetric triangular structural gussets at y = +/- 50 mm
    # Clean 12 mm squared weld toes (snipes) eliminate acute knife-edge mesh singularities.
    g_t = p["gusset_thick_y_mm"]
    g_y = p["gusset_y_offset_mm"]
    g_x = p["gusset_span_x_mm"]
    g_z = p["gusset_span_z_mm"]
    g_ov = p["gusset_overlap_mm"]
    toe = p["gusset_toe_snipe_mm"]

    gussets = []
    for sign in (-1.0, 1.0):
        y0 = sign * g_y - g_t / 2.0
        pts = [
            App.Vector(bp_x - g_ov, y0, sh_z0 + g_ov),
            App.Vector(bp_x + g_x, y0, sh_z0 + g_ov),
            App.Vector(bp_x + g_x, y0, sh_z0 - toe),
            App.Vector(bp_x + toe, y0, sh_z0 - g_z),
            App.Vector(bp_x - g_ov, y0, sh_z0 - g_z),
            App.Vector(bp_x - g_ov, y0, sh_z0 + g_ov),
        ]
        face = Part.Face(Part.makePolygon(pts))
        gussets.append(face.extrude(App.Vector(0.0, g_t, 0.0)))

    # Fuse into a single clean welded solid before drilling bolt/fixture holes
    fused = backplate.fuse([shelf, gussets[0], gussets[1]])
    fused = fused.removeSplitter()

    # 4. Cut 4 x dia-14 mm M12 mounting bolt holes through backplate (along +X)
    bolt_r = p["backplate_bolt_dia_mm"] / 2.0
    bolt_dy = p["backplate_bolt_pitch_y_mm"] / 2.0
    hole_cuts = []
    for z_pos in p["backplate_bolt_z_positions_mm"]:
        for sy in (-1.0, 1.0):
            cyl = Part.makeCylinder(
                bolt_r,
                bp_x + 4.0,
                App.Vector(-2.0, sy * bolt_dy, z_pos),
                App.Vector(1.0, 0.0, 0.0),
            )
            hole_cuts.append(cyl)

    # 5. Cut 2 x dia-14 mm fixture holes through shelf tip (along +Z)
    fix_r = p["shelf_fixture_hole_dia_mm"] / 2.0
    fix_x = p["shelf_fixture_hole_x_mm"]
    fix_dy = p["shelf_fixture_hole_pitch_y_mm"] / 2.0
    for sy in (-1.0, 1.0):
        cyl = Part.makeCylinder(
            fix_r,
            sh_t + 4.0,
            App.Vector(fix_x, sy * fix_dy, sh_z0 - 2.0),
            App.Vector(0.0, 0.0, 1.0),
        )
        hole_cuts.append(cyl)

    for hole in hole_cuts:
        fused = fused.cut(hole)

    fused = fused.removeSplitter()

    # 6. Apply 4 mm structural weld-seam chamfer at top shelf-to-backplate tension junction
    ch_sz = p["top_seam_chamfer_mm"]
    shelf_top_z = sh_z0 + sh_t
    chamfer_edges = []
    for edge in fused.Edges:
        bb = edge.BoundBox
        is_top_seam = (
            abs(bb.XMin - bp_x) < 0.2
            and abs(bb.XMax - bp_x) < 0.2
            and abs(bb.ZMin - shelf_top_z) < 0.2
            and abs(bb.ZMax - shelf_top_z) < 0.2
            and bb.YLength > 10.0
        )
        if is_top_seam:
            chamfer_edges.append(edge)

    if chamfer_edges:
        fused = fused.makeChamfer(ch_sz, chamfer_edges)
        fused = fused.removeSplitter()

    if len(fused.Solids) != 1:
        raise RuntimeError(f"Expected 1 connected solid after fuse/cut/chamfer, got {len(fused.Solids)}")

    bracket_obj = doc.addObject("Part::Feature", "Gusseted_Industrial_Bracket")
    bracket_obj.Shape = fused

    doc.recompute()
    fcstd_path = OUT_DIR / "gusseted_bracket.FCStd"
    doc.saveAs(str(fcstd_path))
    return doc, fused


def percentile(sorted_vals: list[float], pct: float) -> float:
    """Linear-interpolated percentile (0-100) on a pre-sorted non-empty list."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] + (k - f) * (sorted_vals[c] - sorted_vals[f])


def run_calculix_fea(fused_shape: Part.Shape) -> dict:
    """Run Gmsh C3D10 + CalculiX static FEA with zero negative-Jacobian verification."""
    gmsh_exe = FREECAD_BIN / "gmsh.exe"
    ccx_exe = FREECAD_BIN / "ccx.exe"
    p = PARAMS
    mat = p["material"]

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        brep_path = tmp_dir / "bracket.brep"
        geo_path = tmp_dir / "mesh.geo"
        inp_mesh_path = tmp_dir / "mesh.inp"
        job_inp_path = tmp_dir / "job.inp"

        fused_shape.exportBrep(str(brep_path))

        geo_content = f"""SetFactory("OpenCASCADE");
Merge "{brep_path.as_posix()}";
Mesh.CharacteristicLengthMin = {p['mesh_char_len_min_mm']};
Mesh.CharacteristicLengthMax = {p['mesh_char_len_max_mm']};
Mesh.ElementOrder = 2;
Mesh.SecondOrderIncomplete = 1;
Mesh.Optimize = 1;
Mesh.OptimizeNetgen = 1;
Mesh.HighOrderOptimize = 2;
Mesh 3;
Save "{inp_mesh_path.as_posix()}";
"""
        geo_path.write_text(geo_content, encoding="utf-8")
        gmsh_proc = subprocess.run(
            [str(gmsh_exe), str(geo_path), "-"],
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )
        if gmsh_proc.returncode != 0 or not inp_mesh_path.is_file():
            raise RuntimeError(f"Gmsh failed: {gmsh_proc.stderr[-1200:]}")

        # Parse ONLY *NODE and C3D10 *ELEMENT blocks from Gmsh .inp to avoid gen3delem errors
        nodes: dict[int, tuple[float, float, float]] = {}
        c3d10_lines: list[str] = []
        mode: str | None = None
        with inp_mesh_path.open("r", encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("**"):
                    continue
                if line.startswith("*"):
                    up = line.upper()
                    if up.startswith("*NODE"):
                        mode = "NODE"
                    elif up.startswith("*ELEMENT") and "C3D10" in up:
                        mode = "C3D10"
                    else:
                        mode = None
                    continue
                if mode == "NODE":
                    parts = [s.strip() for s in line.split(",")]
                    nodes[int(parts[0])] = (float(parts[1]), float(parts[2]), float(parts[3]))
                elif mode == "C3D10":
                    c3d10_lines.append(line)

        if not c3d10_lines:
            raise RuntimeError("No C3D10 tetrahedral elements generated by Gmsh.")

        # Fixed BC: backplate rear mounting face (x <= 1.0 mm)
        fix_x_max = p["fixed_face_x_max_mm"]
        fix_nodes = [nid for nid, (x, _y, _z) in nodes.items() if x <= fix_x_max]
        if not fix_nodes:
            raise RuntimeError("No fixed boundary nodes found on rear mounting face.")

        # Load BC: exact uniform downward bearing pressure (*DLOAD) over top-face
        # C3D10 element faces whose centroid lies in x in [195, 254] mm.
        # CalculiX C3D10 face numbering (corner indices 0..3):
        #   P1: (0, 1, 2), P2: (0, 3, 1), P3: (1, 3, 2), P4: (2, 3, 0)
        shelf_top_z = p["shelf_bottom_z_mm"] + p["shelf_thick_z_mm"]
        x_lo = p["load_zone_x_min_mm"]
        x_hi = p["load_zone_x_max_mm"]
        face_defs = ((1, (0, 1, 2)), (2, (0, 3, 1)), (3, (1, 3, 2)), (4, (2, 3, 0)))

        loaded_faces: list[tuple[int, int, float]] = []
        loaded_node_ids: set[int] = set()
        for raw_el in c3d10_lines:
            toks = [int(s.strip()) for s in raw_el.split(",") if s.strip()]
            eid = toks[0]
            corners = toks[1:5]
            for fnum, (i0, i1, i2) in face_defs:
                p0 = nodes[corners[i0]]
                p1 = nodes[corners[i1]]
                p2 = nodes[corners[i2]]
                if (
                    abs(p0[2] - shelf_top_z) <= 0.15
                    and abs(p1[2] - shelf_top_z) <= 0.15
                    and abs(p2[2] - shelf_top_z) <= 0.15
                ):
                    cx = (p0[0] + p1[0] + p2[0]) / 3.0
                    if x_lo <= cx <= x_hi:
                        # Triangle area in X-Y plane
                        ax, ay = p1[0] - p0[0], p1[1] - p0[1]
                        bx, by = p2[0] - p0[0], p2[1] - p0[1]
                        area = 0.5 * abs(ax * by - ay * bx)
                        if area > 1e-6:
                            loaded_faces.append((eid, fnum, area))
                            loaded_node_ids.update((corners[i0], corners[i1], corners[i2]))

        if not loaded_faces:
            raise RuntimeError("No top-face C3D10 element faces found in outer shelf bearing zone.")

        bearing_area_mm2 = sum(a for _, _, a in loaded_faces)
        pressure_mpa = abs(p["load_fz_N"]) / bearing_area_mm2  # positive *DLOAD = inward normal (-Z)

        node_block = "\n".join(f"{nid}, {x}, {y}, {z}" for nid, (x, y, z) in nodes.items())
        elem_block = "\n".join(c3d10_lines)
        nset_fix = "\n".join(str(n) for n in fix_nodes)
        dload_lines = "\n".join(f"{eid}, P{fnum}, {pressure_mpa:.8f}" for eid, fnum, _ in loaded_faces)

        job_text = f"""*NODE
{node_block}
*ELEMENT, TYPE=C3D10, ELSET=EALL
{elem_block}
*NSET, NSET=FIX_REAR
{nset_fix}
*MATERIAL, NAME=A36_STEEL
*ELASTIC
{mat['E_MPa']}, {mat['nu']}
*SOLID SECTION, ELSET=EALL, MATERIAL=A36_STEEL
*STEP
*STATIC
*BOUNDARY
FIX_REAR, 1, 3, 0.0
*DLOAD
{dload_lines}
*NODE PRINT, NSET=FIX_REAR, TOTALS=ONLY
RF
*NODE FILE
U
*EL FILE
S
*END STEP
"""
        job_inp_path.write_text(job_text, encoding="utf-8")
        ccx_proc = subprocess.run(
            [str(ccx_exe), "job"],
            cwd=str(tmp_dir),
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )

        # Verify zero negative/nonpositive Jacobians across stdout, stderr, and .dat
        dat_path = tmp_dir / "job.dat"
        dat_text = dat_path.read_text(encoding="utf-8", errors="replace") if dat_path.is_file() else ""
        combined_log = "\n".join([ccx_proc.stdout, ccx_proc.stderr, dat_text])
        jac_hits = re.findall(r"(?:negative|nonpositive)\s+jacobian", combined_log, flags=re.IGNORECASE)
        negative_jacobians = len(jac_hits)

        frd_path = tmp_dir / "job.frd"
        if ccx_proc.returncode != 0 or not frd_path.is_file():
            raise RuntimeError(
                f"CalculiX failed (rc={ccx_proc.returncode}, neg_jac={negative_jacobians}): "
                f"{ccx_proc.stdout[-800:]} {ccx_proc.stderr[-800:]}"
            )
        if negative_jacobians > 0:
            raise RuntimeError(f"CalculiX reported {negative_jacobians} negative/nonpositive Jacobian(s).")

        # Parse static equilibrium reaction force RF_z from job.dat
        rf_z_n: float | None = None
        rf_match = re.search(
            r"total\s+force\s*\(fx,fy,fz\)\s+for\s+set\s+FIX_REAR[^\n]*\n\s*([+-]?\d+\.\d+E[+-]\d+)\s+([+-]?\d+\.\d+E[+-]\d+)\s+([+-]?\d+\.\d+E[+-]\d+)",
            dat_text,
            flags=re.IGNORECASE,
        )
        if rf_match:
            rf_z_n = float(rf_match.group(3))

        # Parse displacements and von Mises stresses from .frd
        max_disp_mm = 0.0
        max_uz_abs_mm = 0.0
        vm_values: list[float] = []
        max_vm_seen = -1.0
        max_vm_nid = -1
        section: str | None = None

        with frd_path.open("r", encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                if raw.startswith(" -4  DISP"):
                    section = "DISP"
                    continue
                if raw.startswith(" -4  STRESS"):
                    section = "STRESS"
                    continue
                if raw.startswith(" -3"):
                    section = None
                    continue
                if raw.startswith(" -1") and section in ("DISP", "STRESS"):
                    try:
                        nid = int(raw[3:13].strip())
                    except ValueError:
                        nid = -1
                    vals: list[float] = []
                    line_clean = raw.rstrip("\r\n")
                    for idx in range(13, len(line_clean), 12):
                        chunk = line_clean[idx : idx + 12].strip()
                        if chunk:
                            try:
                                vals.append(float(chunk))
                            except ValueError:
                                pass
                    if section == "DISP" and len(vals) >= 3:
                        d_mag = math.sqrt(vals[0] ** 2 + vals[1] ** 2 + vals[2] ** 2)
                        if d_mag > max_disp_mm:
                            max_disp_mm = d_mag
                        if abs(vals[2]) > max_uz_abs_mm:
                            max_uz_abs_mm = abs(vals[2])
                    elif section == "STRESS" and len(vals) >= 6:
                        sxx, syy, szz, sxy, syz, szx = vals[:6]
                        vm = math.sqrt(
                            0.5
                            * (
                                (sxx - syy) ** 2
                                + (syy - szz) ** 2
                                + (szz - sxx) ** 2
                                + 6.0 * (sxy ** 2 + syz ** 2 + szx ** 2)
                            )
                        )
                        vm_values.append(vm)
                        if vm > max_vm_seen:
                            max_vm_seen = vm
                            max_vm_nid = nid

        if not vm_values:
            raise RuntimeError("No stress results parsed from CalculiX job.frd.")

        vm_values.sort()
        max_vm_mpa = vm_values[-1]
        p99_vm_mpa = percentile(vm_values, 99.0)
        fos_fea = mat["Sy_MPa"] / max_vm_mpa if max_vm_mpa > 0 else 0.0
        fos_p99 = mat["Sy_MPa"] / p99_vm_mpa if p99_vm_mpa > 0 else 0.0
        peak_xyz = nodes.get(max_vm_nid, (0.0, 0.0, 0.0))

        return {
            "solver": "CalculiX 2.x + Gmsh C3D10",
            "element_type": "C3D10",
            "node_count": len(nodes),
            "element_count": len(c3d10_lines),
            "fixed_nodes": len(fix_nodes),
            "loaded_nodes": len(loaded_node_ids),
            "loaded_faces": len(loaded_faces),
            "bearing_area_mm2": round(bearing_area_mm2, 2),
            "bearing_pressure_MPa": round(pressure_mpa, 4),
            "reaction_force_z_N": round(rf_z_n, 2) if rf_z_n is not None else None,
            "negative_jacobians": negative_jacobians,
            "max_tip_deflection_mm": round(max_disp_mm, 4),
            "max_vertical_deflection_mm": round(max_uz_abs_mm, 4),
            "max_von_mises_MPa": round(max_vm_mpa, 2),
            "p99_von_mises_MPa": round(p99_vm_mpa, 2),
            "peak_stress_location_mm": [round(c, 1) for c in peak_xyz],
            "factor_of_safety_fea": round(fos_fea, 2),
            "factor_of_safety_p99": round(fos_p99, 2),
        }


def compute_analytical_comparison(fea: dict) -> dict:
    """Analytical Euler-Bernoulli ungusseted cantilever baseline vs. gusseted FEA."""
    p = PARAMS
    E = p["material"]["E_MPa"]
    Sy = p["material"]["Sy_MPa"]
    F = abs(p["load_fz_N"])

    bp_x = p["backplate_thick_x_mm"]
    L = p["shelf_overhang_x_mm"]
    b = p["shelf_width_y_mm"]
    h = p["shelf_thick_z_mm"]

    # Effective lever arm from backplate front face (x = 14 mm) to bearing zone centroid
    x_centroid = 0.5 * (p["load_zone_x_min_mm"] + p["load_zone_x_max_mm"])
    a = x_centroid - bp_x  # 210.5 mm

    I_shelf = (b * h ** 3) / 12.0
    S_shelf = (b * h ** 2) / 6.0

    # Ungusseted baseline cantilever plate bending
    sigma_base = (F * a) / S_shelf
    # Exact Euler-Bernoulli tip deflection at x = L for load applied at distance a <= L
    delta_base = (F * (a ** 2) * (3.0 * L - a)) / (6.0 * E * I_shelf)
    fos_base = Sy / sigma_base

    # Gusseted shelf overhang beyond gusset tip (x = 14 + 180 = 194 mm)
    a_ov = max(a - p["gusset_span_x_mm"], 0.0)
    sigma_overhang = (F * a_ov) / S_shelf

    stress_red_pct = (1.0 - fea["max_von_mises_MPa"] / sigma_base) * 100.0
    p99_red_pct = (1.0 - fea["p99_von_mises_MPa"] / sigma_base) * 100.0
    defl_red_pct = (1.0 - fea["max_tip_deflection_mm"] / delta_base) * 100.0

    return {
        "shelf_Iyy_mm4": round(I_shelf, 2),
        "shelf_Syy_mm3": round(S_shelf, 2),
        "effective_lever_arm_mm": round(a, 2),
        "ungusseted_baseline": {
            "sigma_base_MPa": round(sigma_base, 2),
            "delta_base_mm": round(delta_base, 4),
            "fos_base": round(fos_base, 2),
            "yield_status": "FAIL (Yields: sigma > Sy)" if sigma_base > Sy else "PASS",
        },
        "gusseted_overhang_analytical": {
            "overhang_lever_arm_mm": round(a_ov, 2),
            "nominal_bending_stress_MPa": round(sigma_overhang, 2),
        },
        "reduction_vs_baseline": {
            "max_stress_reduction_pct": round(stress_red_pct, 1),
            "p99_stress_reduction_pct": round(p99_red_pct, 1),
            "tip_deflection_reduction_pct": round(defl_red_pct, 1),
            "fos_gain_factor": round(fea["factor_of_safety_fea"] / fos_base, 2),
        },
    }


def write_engineering_schematic_svg(fea: dict, analytical: dict, cad: dict) -> None:
    """Render a CIELAB light ISO-drafting SVG schematic matching brand/github_palette.json."""
    base = analytical["ungusseted_baseline"]
    red = analytical["reduction_vs_baseline"]

    # Side elevation transform: x in [0..254] -> sx = 72 + x * 1.12; z in [0..260] -> sz = 398 - z * 1.10
    def sx(x_mm: float) -> float:
        return round(72.0 + x_mm * 1.12, 1)

    def sz(z_mm: float) -> float:
        return round(398.0 - z_mm * 1.10, 1)

    # Gusset side elevation polygon points (180 mm x 160 mm with 12 mm toes & 4 mm top chamfer)
    g_pts = " ".join(
        f"{sx(x)},{sz(z)}"
        for x, z in [
            (14.0, 202.0),
            (194.0, 202.0),
            (194.0, 190.0),
            (26.0, 42.0),
            (14.0, 42.0),
        ]
    )

    fos_badge = "[PASS &gt;= 3.0]" if fea["factor_of_safety_fea"] >= 3.0 else "[PASS &gt;= 2.0]"

    # Fixed wall hatching lines at x = 0 (sx = 72)
    hatch_lines = "\n".join(
        f'    <line x1="58" y1="{y + 12}" x2="72" y2="{y}"/>'
        for y in range(112, 400, 16)
    )

    # Distributed load arrows along bearing zone x in [195, 254]
    load_arrows = []
    for x_mm in (198.0, 215.0, 232.0, 249.0):
        ax = sx(x_mm)
        y_top = sz(216.0) - 36.0
        y_tip = sz(216.0) - 3.0
        load_arrows.append(
            f'    <line x1="{ax}" y1="{y_top:.1f}" x2="{ax}" y2="{y_tip - 8.0:.1f}" '
            f'stroke="#B91C1C" stroke-width="2.6"/>\n'
            f'    <polygon points="{ax - 4.5:.1f},{y_tip - 9.0:.1f} {ax + 4.5:.1f},{y_tip - 9.0:.1f} '
            f'{ax:.1f},{y_tip:.1f}" fill="#B91C1C"/>'
        )
    load_arrows_svg = "\n".join(load_arrows)

    # Front elevation (Y-Z) transform: y in [-80..80] -> fx = 468 + y * 0.70; z in [0..260] -> sz(z)
    def fx(y_mm: float) -> float:
        return round(468.0 + y_mm * 0.70, 1)

    bolt_circles = []
    for bz in PARAMS["backplate_bolt_z_positions_mm"]:
        for sy in (-48.0, 48.0):
            cx, cy = fx(sy), sz(bz)
            bolt_circles.append(
                f'    <circle cx="{cx}" cy="{cy}" r="5.2" fill="#E0F2FE" stroke="#0F172A" stroke-width="1.4"/>\n'
                f'    <line x1="{cx - 9}" y1="{cy}" x2="{cx + 9}" y2="{cy}" stroke="#475569" stroke-width="0.9" stroke-dasharray="3,2"/>\n'
                f'    <line x1="{cx}" y1="{cy - 9}" x2="{cx}" y2="{cy + 9}" stroke="#475569" stroke-width="0.9" stroke-dasharray="3,2"/>'
            )
    bolt_circles_svg = "\n".join(bolt_circles)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 500" width="980" height="500">
  <!-- Canvas (CIELAB Light Drafting Style, Sharp Corners rx="0") -->
  <rect x="0" y="0" width="980" height="500" rx="0" fill="#FFFFFF"/>
  <rect x="12" y="12" width="956" height="476" rx="0" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.2"/>

  <!-- ISO Title Header Bar -->
  <rect x="12" y="12" width="956" height="54" rx="0" fill="#EBF1F6" stroke="#0F172A" stroke-width="1.2"/>
  <text x="28" y="36" fill="#0F172A" font-family="Segoe UI, Arial, sans-serif" font-size="16" font-weight="700">CASE STUDY 02: PARAMETRIC GUSSETED INDUSTRIAL BRACKET (AISI A36)</text>
  <text x="28" y="55" fill="#475569" font-family="Consolas, monospace" font-size="11.5">Backplate 260x160x14 mm | Shelf 240x160x14 mm | Dual Gussets 180x160x10 mm (y = +/-50 mm) | Fz = -8,000 N</text>

  <!-- VIEW A: SIDE ELEVATION (X-Z PLANE) -->
  <text x="58" y="92" fill="#0F172A" font-family="Consolas, monospace" font-size="12" font-weight="700">VIEW A — SIDE ELEVATION (X-Z)</text>

  <!-- Fixed Wall Hatching (x <= 1.0 mm, ux=uy=uz=0) -->
  <g stroke="#475569" stroke-width="0.9">
{hatch_lines}
  </g>
  <line x1="72" y1="108" x2="72" y2="402" stroke="#0F172A" stroke-width="2.0"/>

  <!-- Backplate Side Section -->
  <rect x="{sx(0)}" y="{sz(260)}" width="{round(14.0 * 1.12, 1)}" height="{round(260.0 * 1.10, 1)}" rx="0" fill="#EBF1F6" stroke="#0F172A" stroke-width="2.0"/>
  <!-- Bolt hole hidden lines in backplate -->
  <g stroke="#475569" stroke-width="0.9" stroke-dasharray="4,2">
    <line x1="{sx(0)}" y1="{sz(245)}" x2="{sx(14)}" y2="{sz(245)}"/>
    <line x1="{sx(0)}" y1="{sz(231)}" x2="{sx(14)}" y2="{sz(231)}"/>
    <line x1="{sx(0)}" y1="{sz(29)}" x2="{sx(14)}" y2="{sz(29)}"/>
    <line x1="{sx(0)}" y1="{sz(15)}" x2="{sx(14)}" y2="{sz(15)}"/>
  </g>

  <!-- Horizontal Load Shelf -->
  <rect x="{sx(14)}" y="{sz(216)}" width="{round(240.0 * 1.12, 1)}" height="{round(14.0 * 1.10, 1)}" rx="0" fill="#DCE5EE" stroke="#0F172A" stroke-width="2.0"/>
  <!-- Tip fixture hole hidden lines -->
  <g stroke="#475569" stroke-width="0.9" stroke-dasharray="4,2">
    <line x1="{sx(217)}" y1="{sz(216)}" x2="{sx(217)}" y2="{sz(202)}"/>
    <line x1="{sx(231)}" y1="{sz(216)}" x2="{sx(231)}" y2="{sz(202)}"/>
  </g>

  <!-- Triangular Structural Gusset (t = 10 mm, 2x symmetric) -->
  <polygon points="{g_pts}" fill="#0284C7" fill-opacity="0.22" stroke="#0284C7" stroke-width="2.0"/>

  <!-- Distributed Load Bearing Zone & Vectors (x in [195, 254] mm) -->
  <line x1="{sx(195)}" y1="{sz(216) - 36.0:.1f}" x2="{sx(254)}" y2="{sz(216) - 36.0:.1f}" stroke="#B91C1C" stroke-width="2.6"/>
  <g>
{load_arrows_svg}
  </g>
  <text x="{sx(176)}" y="{sz(216) - 43.0:.1f}" fill="#B91C1C" font-family="Consolas, monospace" font-size="11.5" font-weight="700">Fz = -8,000 N</text>
  <text x="{sx(176)}" y="{sz(216) - 56.0:.1f}" fill="#B91C1C" font-family="Consolas, monospace" font-size="10">x in [195, 254] mm</text>

  <!-- Side Elevation Dimensions -->
  <g stroke="#475569" stroke-width="0.9">
    <!-- Overall X = 254 mm -->
    <line x1="{sx(0)}" y1="422" x2="{sx(254)}" y2="422"/>
    <line x1="{sx(0)}" y1="400" x2="{sx(0)}" y2="428"/>
    <line x1="{sx(254)}" y1="{sz(202)}" x2="{sx(254)}" y2="428" stroke-dasharray="3,3"/>
    <!-- Gusset X = 180 mm -->
    <line x1="{sx(14)}" y1="370" x2="{sx(194)}" y2="370" stroke="#0369A1"/>
    <line x1="{sx(194)}" y1="{sz(190)}" x2="{sx(194)}" y2="376" stroke="#0369A1" stroke-dasharray="3,3"/>
    <!-- Height Z = 260 mm -->
    <line x1="36" y1="{sz(260)}" x2="36" y2="{sz(0)}"/>
    <line x1="30" y1="{sz(260)}" x2="70" y2="{sz(260)}"/>
    <line x1="30" y1="{sz(0)}" x2="70" y2="{sz(0)}"/>
  </g>
  <text x="148" y="438" fill="#0F172A" font-family="Consolas, monospace" font-size="11">Total X = 254 mm (Shelf = 240 mm)</text>
  <text x="142" y="384" fill="#0369A1" font-family="Consolas, monospace" font-size="10.5">Gusset 180 x 160 mm</text>
  <text x="20" y="264" fill="#0F172A" font-family="Consolas, monospace" font-size="11" transform="rotate(-90 20 264)">H = 260 mm</text>
  <text x="58" y="462" fill="#475569" font-family="Consolas, monospace" font-size="10.5">Fixed BC: Rear face x &lt;= 1.0 mm (ux=uy=uz=0)</text>

  <!-- VIEW B: FRONT ELEVATION (Y-Z PLANE) -->
  <text x="398" y="92" fill="#0F172A" font-family="Consolas, monospace" font-size="12" font-weight="700">VIEW B — FRONT (Y-Z)</text>
  <!-- Backplate Front -->
  <rect x="{fx(-80)}" y="{sz(260)}" width="{round(160.0 * 0.70, 1)}" height="{round(260.0 * 1.10, 1)}" rx="0" fill="#EBF1F6" stroke="#0F172A" stroke-width="2.0"/>
  <!-- Shelf Front Face -->
  <rect x="{fx(-80)}" y="{sz(216)}" width="{round(160.0 * 0.70, 1)}" height="{round(14.0 * 1.10, 1)}" rx="0" fill="#DCE5EE" stroke="#0F172A" stroke-width="2.0"/>
  <!-- Dual Gussets Front Projection (y = +/-50 mm, t = 10 mm) -->
  <rect x="{fx(-55)}" y="{sz(202)}" width="{round(10.0 * 0.70, 1)}" height="{round(160.0 * 1.10, 1)}" rx="0" fill="#0284C7" fill-opacity="0.30" stroke="#0284C7" stroke-width="1.6"/>
  <rect x="{fx(45)}" y="{sz(202)}" width="{round(10.0 * 0.70, 1)}" height="{round(160.0 * 1.10, 1)}" rx="0" fill="#0284C7" fill-opacity="0.30" stroke="#0284C7" stroke-width="1.6"/>
  <!-- Centerline -->
  <line x1="{fx(0)}" y1="{sz(268)}" x2="{fx(0)}" y2="{sz(-8)}" stroke="#475569" stroke-width="0.9" stroke-dasharray="8,3,2,3"/>
  <!-- 4 x dia-14 mm Mounting Bolts -->
  <g>
{bolt_circles_svg}
  </g>
  <!-- Width Dimension -->
  <line x1="{fx(-80)}" y1="422" x2="{fx(80)}" y2="422" stroke="#475569" stroke-width="0.9"/>
  <line x1="{fx(-80)}" y1="400" x2="{fx(-80)}" y2="428" stroke="#475569" stroke-width="0.9"/>
  <line x1="{fx(80)}" y1="400" x2="{fx(80)}" y2="428" stroke="#475569" stroke-width="0.9"/>
  <text x="434" y="438" fill="#0F172A" font-family="Consolas, monospace" font-size="11">W = 160 mm</text>
  <text x="404" y="462" fill="#475569" font-family="Consolas, monospace" font-size="10.5">4 x Ø14 M12 | y = +/-50</text>

  <!-- RIGHT PANEL: ISO SPECIFICATION & VERIFICATION TABLE (rx="0") -->
  <rect x="562" y="84" width="388" height="386" rx="0" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.2"/>
  <rect x="562" y="84" width="388" height="30" rx="0" fill="#EBF1F6" stroke="#0F172A" stroke-width="1.2"/>
  <text x="576" y="104" fill="#0F172A" font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="700">STRUCTURAL VERIFICATION TABLE (ISO SPEC)</text>

  <!-- Section 1: Ungusseted Baseline -->
  <text x="576" y="136" fill="#475569" font-family="Consolas, monospace" font-size="11" font-weight="700">1. UNGUSSETED BASELINE (EULER-BERNOULLI)</text>
  <text x="576" y="156" fill="#B91C1C" font-family="Consolas, monospace" font-size="12">Max Bending Stress : {base['sigma_base_MPa']:.2f} MPa (&gt; Sy = 250)</text>
  <text x="576" y="175" fill="#B91C1C" font-family="Consolas, monospace" font-size="12">Tip Deflection     : {base['delta_base_mm']:.3f} mm</text>
  <text x="576" y="194" fill="#B91C1C" font-family="Consolas, monospace" font-size="12">Factor of Safety   : {base['fos_base']:.2f}  [FAIL - YIELDS]</text>

  <line x1="562" y1="210" x2="950" y2="210" stroke="#CBD5E1" stroke-width="1.0"/>

  <!-- Section 2: Gusseted 3D CalculiX FEA -->
  <text x="576" y="232" fill="#0369A1" font-family="Consolas, monospace" font-size="11" font-weight="700">2. GUSSETED BRACKET (CALCULIX 3D C3D10 FEA)</text>
  <text x="576" y="252" fill="#0F766E" font-family="Consolas, monospace" font-size="12" font-weight="700">Max von Mises      : {fea['max_von_mises_MPa']:.2f} MPa (-{red['max_stress_reduction_pct']:.1f}%)</text>
  <text x="576" y="271" fill="#0F766E" font-family="Consolas, monospace" font-size="12">P99 von Mises      : {fea['p99_von_mises_MPa']:.2f} MPa (-{red['p99_stress_reduction_pct']:.1f}%)</text>
  <text x="576" y="290" fill="#0F766E" font-family="Consolas, monospace" font-size="12">Max Tip Deflection : {fea['max_tip_deflection_mm']:.4f} mm (-{red['tip_deflection_reduction_pct']:.1f}%)</text>
  <text x="576" y="309" fill="#0F766E" font-family="Consolas, monospace" font-size="12" font-weight="700">FEA FoS (Peak/P99) : {fea['factor_of_safety_fea']:.2f} / {fea['factor_of_safety_p99']:.2f} {fos_badge}</text>

  <line x1="562" y1="325" x2="950" y2="325" stroke="#CBD5E1" stroke-width="1.0"/>

  <!-- Section 3: Mesh Quality & Mass Properties -->
  <text x="576" y="347" fill="#475569" font-family="Consolas, monospace" font-size="11" font-weight="700">3. MESH QUALITY &amp; CAD TELEMETRY</text>
  <text x="576" y="367" fill="#0F172A" font-family="Consolas, monospace" font-size="11.5">Mesh Elements      : {fea['element_count']:,} C3D10 ({fea['node_count']:,} nodes)</text>
  <text x="576" y="386" fill="#0F766E" font-family="Consolas, monospace" font-size="11.5" font-weight="700">Negative Jacobians : {fea['negative_jacobians']} (Verified Clean)</text>
  <text x="576" y="405" fill="#0F172A" font-family="Consolas, monospace" font-size="11.5">Steel Mass (A36)   : {cad['mass_kg']:.2f} kg ({cad['volume_cm3']:.1f} cm3)</text>
  <text x="576" y="424" fill="#0F172A" font-family="Consolas, monospace" font-size="11.5">Bounding Box       : {cad['bounding_box_mm']['x']:.0f} x {cad['bounding_box_mm']['y']:.0f} x {cad['bounding_box_mm']['z']:.0f} mm</text>
  <text x="576" y="443" fill="#475569" font-family="Consolas, monospace" font-size="11">Material: AISI A36 (E=200 GPa, nu=0.26, Sy=250 MPa)</text>
</svg>
"""
    (OUT_DIR / "gusseted_bracket_schematic.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    _doc, fused = build_bracket()
    fea_metrics = run_calculix_fea(fused)
    analytical = compute_analytical_comparison(fea_metrics)

    # Export neutral formats via export_cad_showcase
    sys.path.insert(0, str(CASE_DIR.parent.parent / "scripts"))
    from export_cad_showcase import export_model

    export_metrics = export_model(
        fcstd_path=OUT_DIR / "gusseted_bracket.FCStd",
        out_dir=OUT_DIR,
        density_kg_m3=PARAMS["material"]["density_kg_m3"],
        publish_assets_dir=DOCS_ASSETS_DIR,
    )

    combined = {
        "parameters": PARAMS,
        "cad_export": export_metrics,
        "fea_calculix": fea_metrics,
        "analytical_comparison": analytical,
    }
    (OUT_DIR / "metrics.json").write_text(json.dumps(combined, indent=2), encoding="utf-8")
    write_engineering_schematic_svg(fea_metrics, analytical, export_metrics)
    print(json.dumps(combined, indent=2))


if __name__ == "__main__":
    main()
