"""Deterministic local CAD showcase exporter (0 tokens).

Run with FreeCAD 26.3 Python:
    "C:\\Program Files\\FreeCAD 26.3\\bin\\python.exe" export_cad_showcase.py --fcstd path/to/model.FCStd --out-dir path/to/outputs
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
import Mesh  # type: ignore
import MeshPart  # type: ignore
import Part  # type: ignore

import argparse
import json
import os
import shutil
import sys
from pathlib import Path


def export_model(
    fcstd_path: Path,
    out_dir: Path,
    density_kg_m3: float = 7850.0,
    linear_deflection: float = 0.25,
    angular_deflection: float = 0.35,
    publish_assets_dir: Path | None = None,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = App.openDocument(str(fcstd_path))
    doc.recompute()

    solids = []
    export_objs = []
    for obj in doc.Objects:
        shape = getattr(obj, "Shape", None)
        if shape is None or shape.isNull():
            continue
        if len(shape.Solids) > 0:
            solids.extend(shape.Solids)
            export_objs.append(obj)

    if not solids:
        raise RuntimeError(f"No solid geometry found in {fcstd_path}")

    compound = Part.makeCompound(solids)
    stem = fcstd_path.stem

    step_path = out_dir / f"{stem}.step"
    stl_path = out_dir / f"{stem}.stl"
    dxf_path = out_dir / f"{stem}.dxf"

    Part.export(export_objs, str(step_path))

    mesh = MeshPart.meshFromShape(
        Shape=compound,
        LinearDeflection=linear_deflection,
        AngularDeflection=angular_deflection,
        Relative=False,
    )
    mesh.write(str(stl_path))

    dxf_exported = False
    try:
        import importDXF  # type: ignore

        importDXF.export(export_objs, str(dxf_path))
        dxf_exported = dxf_path.is_file() and dxf_path.stat().st_size > 0
    except Exception:
        dxf_exported = False

    vol_mm3 = float(compound.Volume)
    vol_cm3 = vol_mm3 / 1000.0
    mass_kg = (vol_mm3 * 1e-9) * density_kg_m3
    bb = compound.BoundBox

    metrics = {
        "source_fcstd": fcstd_path.name,
        "density_kg_m3": density_kg_m3,
        "volume_cm3": round(vol_cm3, 2),
        "mass_kg": round(mass_kg, 2),
        "bounding_box_mm": {
            "x": round(bb.XLength, 1),
            "y": round(bb.YLength, 1),
            "z": round(bb.ZLength, 1),
        },
        "solid_count": len(solids),
        "stl_facets": int(mesh.CountFacets),
        "artifacts": {
            "step": step_path.name,
            "stl": stl_path.name,
            "dxf": dxf_path.name if dxf_exported else None,
        },
    }

    metrics_path = out_dir / "export_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    if publish_assets_dir is not None:
        publish_assets_dir.mkdir(parents=True, exist_ok=True)
        for p in (step_path, stl_path):
            if p.is_file():
                shutil.copy2(p, publish_assets_dir / p.name)
        if dxf_exported:
            shutil.copy2(dxf_path, publish_assets_dir / dxf_path.name)

    App.closeDocument(doc.Name)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Export FreeCAD showcase deliverables.")
    parser.add_argument("--fcstd", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--density", type=float, default=7850.0)
    parser.add_argument("--publish-assets", type=Path, default=None)
    args = parser.parse_args()

    result = export_model(
        fcstd_path=args.fcstd.resolve(),
        out_dir=args.out_dir.resolve(),
        density_kg_m3=args.density,
        publish_assets_dir=args.publish_assets.resolve() if args.publish_assets else None,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
