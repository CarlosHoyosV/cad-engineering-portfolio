# CAD & Structural FEA Engineering Portfolio

**Author:** Carlos Hoyos (`@CarlosHoyosV`)  
**Primary CAD Stack:** AutoCAD (2D/3D), FreeCAD (Parametric 3D, FEM, Python API)  
**Deliverables:** Industry-standard neutral formats (`.STEP`, `.DXF`, `.STL`), FEA verification reports (CalculiX `ccx`, Gmsh), and interactive 3D web previews.

**Live Interactive 3D Portfolio:** [carloshoyosv.github.io/cad-engineering-portfolio](https://carloshoyosv.github.io/cad-engineering-portfolio/)

---

## Case Studies

| ID | Project | Material &amp; Load | Key Verification Metrics | Deliverables |
| :--- | :--- | :--- | :--- | :--- |
| **01** | [Parametric Cantilever Jib Crane](./cases/01-cantilever-jib-crane/README.md) | AISI A36 Steel, $2.5\text{ kN}$ tip load | Max von Mises: **25.82 MPa** · Tip Deflection: **1.042 mm** · **FoS: 9.68** | `.FCStd`, `.STEP`, `.DXF`, `.STL`, CalculiX FEA |

---

## Automated Zero-Token Pipeline

All CAD exports and physical telemetry in this repository are generated deterministically on local hardware using FreeCAD 1.1+ (`scripts/export_cad_showcase.py`):

```powershell
& "C:\Program Files\FreeCAD 1.1\bin\python.exe" cases/01-cantilever-jib-crane/build_jib_crane.py
```

The pipeline builds the parametric assembly, validates structural integrity via Gmsh (`C3D10`) + CalculiX (`ccx`), exports `.STEP`/`.DXF`/`.STL`, and publishes web-ready assets into `docs/assets/`.

---

<details>
<summary>Resumen en Español (Portafolio CAD y FEA)</summary>

<br>

Portafolio de ingeniería mecánica enfocado en diseño CAD paramétrico (**AutoCAD** y **FreeCAD**), validación estructural por elementos finitos (**CalculiX / Gmsh**) y entregables neutros estándar de la industria (`.STEP`, `.DXF`, `.STL`) listos para manufactura o importación en cualquier software comercial.

Incluye un visor 3D interactivo en navegador publicado con GitHub Pages para inspección directa sin necesidad de instalar software CAD.

</details>
