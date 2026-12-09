"""Case Study 01: Parametric Cantilever Jib Crane (Original Engineering Reconstruction).

Builds a parametric wall/column-mounted Cantilever Jib Crane in FreeCAD 26.3
(AISI A36 Structural Steel), runs headless Gmsh + CalculiX FEA validation,
computes analytical baseline vs. braced optimization metrics, and writes
clean neutral deliverables (.FCStd, .STEP, .STL, .DXF, .SVG, metrics.json).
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
import subprocess
import sys
import tempfile
from pathlib import Path

FREECAD_BIN = Path(os.environ.get("FREECAD_BIN_DIR", r"C:\Program Files\FreeCAD 26.3\bin"))

CASE_DIR = Path(__file__).resolve().parent
OUT_DIR = CASE_DIR / "outputs"
DOCS_ASSETS_DIR = CASE_DIR.parent.parent / "docs" / "assets" / "01-cantilever-jib-crane"

# Parametric Design Inputs (mm, N, MPa, kg/m^3)
PARAMS = {
    "column_height_mm": 2400.0,
    "column_outer_mm": 150.0,
    "column_wall_mm": 8.0,
    "boom_length_mm": 1800.0,
    "boom_height_mm": 120.0,
    "boom_width_mm": 80.0,
    "boom_wall_mm": 6.0,
    "boom_mount_z_mm": 2100.0,
    "brace_attach_x_mm": 1050.0,
    "brace_attach_z_mm": 1050.0,
    "brace_height_mm": 80.0,
    "brace_width_mm": 60.0,
    "brace_wall_mm": 5.0,
    "baseplate_size_mm": 320.0,
    "baseplate_thick_mm": 16.0,
    "bolt_hole_dia_mm": 18.0,
    "gusset_thick_mm": 10.0,
    "tip_load_N": 2500.0,
    "material": {
        "name": "AISI A36 Structural Steel",
        "E_MPa": 200000.0,
        "nu": 0.26,
        "Sy_MPa": 250.0,
        "density_kg_m3": 7850.0,
    },
}


def make_hollow_rect_prism(outer_w: float, outer_h: float, wall: float, length: float) -> Part.Shape:
    """Create a hollow rectangular tube extruded along +Z from Z=0..length, centered in X/Y."""
    outer = Part.makeBox(outer_w, outer_h, length, App.Vector(-outer_w / 2.0, -outer_h / 2.0, 0.0))
    iw = outer_w - 2.0 * wall
    ih = outer_h - 2.0 * wall
    inner = Part.makeBox(iw, ih, length + 2.0, App.Vector(-iw / 2.0, -ih / 2.0, -1.0))
    return outer.cut(inner)


def make_baseplate(size: float, thick: float, hole_dia: float) -> Part.Shape:
    plate = Part.makeBox(size, size, thick, App.Vector(-size / 2.0, -size / 2.0, 0.0))
    offset = size * 0.35
    r = hole_dia / 2.0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cyl = Part.makeCylinder(r, thick + 2.0, App.Vector(sx * offset, sy * offset, -1.0))
            plate = plate.cut(cyl)
    return plate


def build_assembly() -> tuple[App.Document, Part.Shape]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = App.newDocument("CantileverJibCrane")

    p = PARAMS
    col_h = p["column_height_mm"]
    col_w = p["column_outer_mm"]
    col_t = p["column_wall_mm"]
    bp_s = p["baseplate_size_mm"]
    bp_t = p["baseplate_thick_mm"]

    # 1. Main vertical HSS column (inset 10 mm into top/bottom baseplates to avoid coplanar fuse faces)
    col_shape = make_hollow_rect_prism(col_w, col_w, col_t, col_h - 20.0)
    col_shape.translate(App.Vector(0.0, 0.0, 10.0))
    col_obj = doc.addObject("Part::Feature", "HSS_Column")
    col_obj.Shape = col_shape

    # 2. Bottom and top mounting baseplates
    bot_plate = make_baseplate(bp_s, bp_t, p["bolt_hole_dia_mm"])
    bot_obj = doc.addObject("Part::Feature", "Bottom_Baseplate")
    bot_obj.Shape = bot_plate

    top_plate = make_baseplate(bp_s, bp_t, p["bolt_hole_dia_mm"])
    top_plate.translate(App.Vector(0.0, 0.0, col_h - bp_t))
    top_obj = doc.addObject("Part::Feature", "Top_Baseplate")
    top_obj.Shape = top_plate

    # 3. Horizontal cantilevered boom along +X
    boom_len = p["boom_length_mm"]
    boom_h = p["boom_height_mm"]
    boom_w = p["boom_width_mm"]
    boom_t = p["boom_wall_mm"]
    boom_z = p["boom_mount_z_mm"]

    # Build along Z (swap width/height so after +90 deg Y-rotation, boom_h is vertical Z and boom_w is Y)
    boom_raw = make_hollow_rect_prism(boom_h, boom_w, boom_t, boom_len)
    # Rotate +Z -> +X (rotate around Y by +90 deg)
    boom_raw.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
    # Center Y, overlap 5 mm into column face for clean boolean fuse
    boom_raw.translate(App.Vector(col_w / 2.0 - 5.0, 0.0, boom_z))
    boom_obj = doc.addObject("Part::Feature", "Cantilever_Boom")
    boom_obj.Shape = boom_raw

    # 4. Diagonal structural brace connecting column to boom (with 30 mm volumetric overlap for clean fuse)
    p1 = App.Vector(col_w / 2.0 - 30.0, 0.0, p["brace_attach_z_mm"] - 30.0)
    p2 = App.Vector(col_w / 2.0 + p["brace_attach_x_mm"] + 30.0, 0.0, boom_z)
    vec = p2.sub(p1)
    brace_len = vec.Length
    brace_raw = make_hollow_rect_prism(p["brace_width_mm"], p["brace_height_mm"], p["brace_wall_mm"], brace_len)
    rot = App.Rotation(App.Vector(0, 0, 1), vec)
    brace_raw.Placement = App.Placement(p1, rot)
    # Trim any protrusion past column centerline or boom top if needed, or keep internal overlap
    brace_obj = doc.addObject("Part::Feature", "Diagonal_Brace")
    brace_obj.Shape = brace_raw

    # 5. Gusset plate at column-boom junction (5 mm overlap into column and boom)
    g_t = p["gusset_thick_mm"]
    gusset_pts = [
        App.Vector(col_w / 2.0 - 5.0, -g_t / 2.0, boom_z - boom_h / 2.0 + 5.0),
        App.Vector(col_w / 2.0 + 220.0, -g_t / 2.0, boom_z - boom_h / 2.0 + 5.0),
        App.Vector(col_w / 2.0 - 5.0, -g_t / 2.0, boom_z - boom_h / 2.0 - 220.0),
        App.Vector(col_w / 2.0 - 5.0, -g_t / 2.0, boom_z - boom_h / 2.0 + 5.0),
    ]
    gusset_face = Part.Face(Part.makePolygon(gusset_pts))
    gusset_shape = gusset_face.extrude(App.Vector(0.0, g_t, 0.0))
    gusset_obj = doc.addObject("Part::Feature", "Corner_Gusset")
    gusset_obj.Shape = gusset_shape

    # 6. Tip lifting lug (5 mm overlap into boom bottom)
    lug_x = col_w / 2.0 + boom_len - 80.0
    lug_z = boom_z - boom_h / 2.0
    lug_plate = Part.makeBox(80.0, 16.0, 80.0, App.Vector(lug_x, -8.0, lug_z - 75.0))
    lug_bore = Part.makeCylinder(14.0, 20.0, App.Vector(lug_x + 40.0, -10.0, lug_z - 42.0), App.Vector(0, 1, 0))
    lug_shape = lug_plate.cut(lug_bore)
    lug_obj = doc.addObject("Part::Feature", "Tip_Lifting_Lug")
    lug_obj.Shape = lug_shape

    doc.recompute()
    fcstd_path = OUT_DIR / "jib_crane.FCStd"
    doc.saveAs(str(fcstd_path))

    fused = col_shape.fuse([bot_plate, top_plate, boom_raw, brace_raw, gusset_shape, lug_shape])
    fused = fused.removeSplitter()
    if len(fused.Solids) != 1:
        raise RuntimeError(f"Expected 1 connected solid after multiFuse, got {len(fused.Solids)}")
    return doc, fused


def run_calculix_fea(fused_shape: Part.Shape) -> dict:
    """Run Gmsh C3D10 + CalculiX static FEA on the fused crane structure."""
    gmsh_exe = FREECAD_BIN / "gmsh.exe"
    ccx_exe = FREECAD_BIN / "ccx.exe"
    p = PARAMS
    mat = p["material"]

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        brep_path = tmp_dir / "crane.brep"
        geo_path = tmp_dir / "mesh.geo"
        inp_mesh_path = tmp_dir / "mesh.inp"
        job_inp_path = tmp_dir / "job.inp"

        fused_shape.exportBrep(str(brep_path))

        geo_content = f"""SetFactory("OpenCASCADE");
Merge "{brep_path.as_posix()}";
Mesh.CharacteristicLengthMin = 20.0;
Mesh.CharacteristicLengthMax = 55.0;
Mesh.ElementOrder = 2;
Mesh.SecondOrderIncomplete = 1;
Mesh 3;
Save "{inp_mesh_path.as_posix()}";
"""
        geo_path.write_text(geo_content, encoding="utf-8")
        gmsh_proc = subprocess.run(
            [str(gmsh_exe), str(geo_path), "-"],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        if gmsh_proc.returncode != 0 or not inp_mesh_path.is_file():
            raise RuntimeError(f"Gmsh failed: {gmsh_proc.stderr[-1000:]}")

        # Parse only *NODE and C3D10 *ELEMENT blocks from mesh.inp (avoid 1D/2D elements causing gen3delem error)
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

        # Fixed boundary nodes: bottom & top baseplate mounting faces
        col_h = p["column_height_mm"]
        bp_t = p["baseplate_thick_mm"]
        fix_nodes = [
            nid for nid, (x, y, z) in nodes.items()
            if z <= bp_t + 1.0 or z >= (col_h - bp_t - 1.0)
        ]

        # Tip load nodes: lifting lug bottom bore / tip region
        lug_x_min = p["column_outer_mm"] / 2.0 + p["boom_length_mm"] - 85.0
        boom_bottom_z = p["boom_mount_z_mm"] - p["boom_height_mm"] / 2.0
        load_nodes = [
            nid for nid, (x, y, z) in nodes.items()
            if x >= lug_x_min and z <= boom_bottom_z - 25.0
        ]
        if not load_nodes:
            load_nodes = [
                nid for nid, (x, y, z) in nodes.items()
                if x >= lug_x_min
            ]

        fz_per_node = -p["tip_load_N"] / max(len(load_nodes), 1)
        node_block = "\n".join(f"{nid}, {x}, {y}, {z}" for nid, (x, y, z) in nodes.items())
        elem_block = "\n".join(c3d10_lines)
        nset_fix = "\n".join(str(n) for n in fix_nodes)
        cload_lines = "\n".join(f"{n}, 3, {fz_per_node:.6f}" for n in load_nodes)

        job_text = f"""*NODE
{node_block}
*ELEMENT, TYPE=C3D10, ELSET=EALL
{elem_block}
*NSET, NSET=FIX_BASE
{nset_fix}
*MATERIAL, NAME=A36_STEEL
*ELASTIC
{mat['E_MPa']}, {mat['nu']}
*SOLID SECTION, ELSET=EALL, MATERIAL=A36_STEEL
*STEP
*STATIC
*BOUNDARY
FIX_BASE, 1, 3, 0.0
*CLOAD
{cload_lines}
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
            timeout=180,
            check=False,
        )
        frd_path = tmp_dir / "job.frd"
        if ccx_proc.returncode != 0 or not frd_path.is_file():
            raise RuntimeError(f"CalculiX failed: {ccx_proc.stdout[-800:]} {ccx_proc.stderr[-800:]}")

        # Parse max displacement magnitude and max von Mises stress from .frd
        max_disp_mm = 0.0
        max_vm_mpa = 0.0
        section = None
        for raw in frd_path.open("r", encoding="utf-8", errors="replace"):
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
                # Fixed-width FRD format: values start at col 13, 12 chars each
                vals = []
                for idx in range(13, len(raw.rstrip("\r\n")), 12):
                    chunk = raw[idx : idx + 12].strip()
                    if chunk:
                        try:
                            vals.append(float(chunk))
                        except ValueError:
                            pass
                if section == "DISP" and len(vals) >= 3:
                    d = math.sqrt(vals[0] ** 2 + vals[1] ** 2 + vals[2] ** 2)
                    if d > max_disp_mm:
                        max_disp_mm = d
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
                    if vm > max_vm_mpa:
                        max_vm_mpa = vm

        return {
            "solver": "CalculiX 2.x + Gmsh C3D10",
            "node_count": len(nodes),
            "fixed_nodes": len(fix_nodes),
            "loaded_nodes": len(load_nodes),
            "max_tip_deflection_mm": round(max_disp_mm, 3),
            "max_von_mises_MPa": round(max_vm_mpa, 2),
            "factor_of_safety_fea": round(mat["Sy_MPa"] / max_vm_mpa, 2) if max_vm_mpa > 0 else None,
        }


def compute_analytical_comparison() -> dict:
    """Analytical Euler-Bernoulli baseline (unbraced boom) vs. braced configuration."""
    p = PARAMS
    E = p["material"]["E_MPa"]
    Sy = p["material"]["Sy_MPa"]
    F = p["tip_load_N"]
    L = p["boom_length_mm"]
    b = p["boom_width_mm"]
    h = p["boom_height_mm"]
    t = p["boom_wall_mm"]

    # Moment of inertia of RHS boom about Y
    I_boom = (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12.0
    c = h / 2.0

    # Unbraced cantilever boom (same RHS section, no diagonal brace)
    sigma_unbraced = (F * L * c) / I_boom
    delta_unbraced = (F * L ** 3) / (3.0 * E * I_boom)
    fos_unbraced = Sy / sigma_unbraced

    # Braced cantilever boom: overhang beyond brace attachment L_ov = L - brace_attach_x
    L_ov = L - p["brace_attach_x_mm"]
    sigma_braced_ov = (F * L_ov * c) / I_boom
    delta_braced_ov = (F * L_ov ** 3) / (3.0 * E * I_boom)

    return {
        "boom_Ixx_mm4": round(I_boom, 1),
        "unbraced_baseline": {
            "max_bending_stress_MPa": round(sigma_unbraced, 2),
            "tip_deflection_mm": round(delta_unbraced, 2),
            "factor_of_safety": round(fos_unbraced, 2),
        },
        "braced_overhang_analytical": {
            "overhang_mm": L_ov,
            "max_bending_stress_MPa": round(sigma_braced_ov, 2),
            "overhang_deflection_mm": round(delta_braced_ov, 2),
            "factor_of_safety": round(Sy / sigma_braced_ov, 2),
        },
    }


def write_engineering_schematic_svg(fea: dict, analytical: dict) -> None:
    """Generate a crisp technical SVG elevation + comparison schematic."""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 460" width="920" height="460">
  <rect width="920" height="460" fill="#0f172a"/>
  <text x="32" y="38" fill="#f8fafc" font-family="Segoe UI, Arial, sans-serif" font-size="18" font-weight="600">Case Study 01: Parametric Cantilever Jib Crane (AISI A36)</text>
  <text x="32" y="60" fill="#94a3b8" font-family="Consolas, monospace" font-size="12">Column HSS 150x150x8 | Boom RHS 120x80x6 | Brace RHS 80x60x5 | Tip Load F = 2.5 kN</text>

  <!-- Elevation Drawing -->
  <g stroke="#38bdf8" stroke-width="2" fill="none">
    <!-- Baseplates -->
    <rect x="70" y="395" width="76" height="10" fill="#1e293b"/>
    <rect x="70" y="95" width="76" height="10" fill="#1e293b"/>
    <!-- Column -->
    <rect x="92" y="105" width="32" height="290" fill="#1e293b"/>
    <!-- Boom -->
    <rect x="124" y="128" width="340" height="24" fill="#1e293b"/>
    <!-- Gusset -->
    <polygon points="124,152 168,152 124,196" fill="#0284c7" fill-opacity="0.35"/>
    <!-- Diagonal Brace -->
    <line x1="124" y1="265" x2="320" y2="152" stroke="#38bdf8" stroke-width="10"/>
    <!-- Tip Lug & Load Arrow -->
    <rect x="444" y="152" width="16" height="16" fill="#38bdf8"/>
  </g>

  <!-- Load Vector -->
  <line x1="452" y1="175" x2="452" y2="235" stroke="#f97316" stroke-width="3"/>
  <polygon points="445,230 459,230 452,244" fill="#f97316"/>
  <text x="466" y="212" fill="#f97316" font-family="Consolas, monospace" font-size="13">F = 2,500 N</text>

  <!-- Dimensions -->
  <g stroke="#64748b" stroke-width="1" stroke-dasharray="4,4">
    <line x1="124" y1="78" x2="464" y2="78"/>
    <line x1="50" y1="100" x2="50" y2="405"/>
  </g>
  <text x="260" y="72" fill="#cbd5e1" font-family="Consolas, monospace" font-size="12">L = 1,800 mm</text>
  <text x="12" y="255" fill="#cbd5e1" font-family="Consolas, monospace" font-size="12">H=2.4m</text>

  <!-- Right Panel: FEA & Optimization Summary -->
  <rect x="530" y="90" width="358" height="315" rx="6" fill="#1e293b" stroke="#334155"/>
  <text x="550" y="120" fill="#f8fafc" font-family="Segoe UI, Arial, sans-serif" font-size="15" font-weight="600">Structural Verification Summary</text>

  <text x="550" y="155" fill="#94a3b8" font-family="Consolas, monospace" font-size="12">Baseline (Unbraced Boom, Analytical)</text>
  <text x="550" y="176" fill="#f87171" font-family="Consolas, monospace" font-size="13">Max Stress: {analytical['unbraced_baseline']['max_bending_stress_MPa']} MPa | Tip Defl: {analytical['unbraced_baseline']['tip_deflection_mm']} mm</text>
  <text x="550" y="196" fill="#f87171" font-family="Consolas, monospace" font-size="13">Factor of Safety: {analytical['unbraced_baseline']['factor_of_safety']}</text>

  <line x1="550" y1="215" x2="868" y2="215" stroke="#334155"/>

  <text x="550" y="242" fill="#94a3b8" font-family="Consolas, monospace" font-size="12">Optimized (Braced + Gusset, CalculiX FEA)</text>
  <text x="550" y="264" fill="#4ade80" font-family="Consolas, monospace" font-size="13">Max Von Mises: {fea['max_von_mises_MPa']} MPa</text>
  <text x="550" y="286" fill="#4ade80" font-family="Consolas, monospace" font-size="13">Max Tip Defl : {fea['max_tip_deflection_mm']} mm</text>
  <text x="550" y="308" fill="#4ade80" font-family="Consolas, monospace" font-size="13">FEA FoS      : {fea['factor_of_safety_fea']} (Target &gt;= 2.0)</text>

  <line x1="550" y1="330" x2="868" y2="330" stroke="#334155"/>
  <text x="550" y="356" fill="#cbd5e1" font-family="Consolas, monospace" font-size="12">Mesh: {fea['node_count']} nodes (C3D10)</text>
  <text x="550" y="378" fill="#cbd5e1" font-family="Consolas, monospace" font-size="12">Material: AISI A36 (Sy = 250 MPa)</text>
</svg>
"""
    (OUT_DIR / "jib_crane_schematic.svg").write_text(svg, encoding="utf-8")


def main() -> None:
    doc, fused = build_assembly()
    fea_metrics = run_calculix_fea(fused)
    analytical = compute_analytical_comparison()

    # Export neutral formats via export_cad_showcase
    sys.path.insert(0, str(CASE_DIR.parent.parent / "scripts"))
    from export_cad_showcase import export_model

    export_metrics = export_model(
        fcstd_path=OUT_DIR / "jib_crane.FCStd",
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
    write_engineering_schematic_svg(fea_metrics, analytical)
    print(json.dumps(combined, indent=2))


if __name__ == "__main__":
    main()
