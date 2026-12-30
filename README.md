# CAD & Structural FEA Engineering Portfolio

**Author:** Carlos Hoyos (`@CarlosHoyosV`)  
**Primary CAD Stack:** AutoCAD (2D/3D), FreeCAD (Parametric 3D, FEM, Python API)  
**Deliverables:** Industry-standard CAD formats (`.STEP`, `.DXF`, `.STL`), FEA verification reports (CalculiX `ccx`, Gmsh), and interactive 3D web previews.

**Live Interactive 3D Portfolio:** [carloshoyosv.github.io/cad-engineering-portfolio](https://carloshoyosv.github.io/cad-engineering-portfolio/)

---

## Case Studies

| ID | Project | Material &amp; Load | Key Verification Metrics | Deliverables |
| :--- | :--- | :--- | :--- | :--- |
| **01** | [Parametric Cantilever Jib Crane](./cases/01-cantilever-jib-crane/README.md) | AISI A36 Steel, $2.5\text{ kN}$ tip load | Max von Mises: **25.82 MPa** · Tip Deflection: **1.042 mm** · **FoS: 9.68** · Mass: 160.76 kg | `.FCStd`, `.STEP`, `.DXF`, `.STL`, CalculiX FEA |
| **02** | [Parametric Gusseted Industrial Bracket](./cases/02-gusseted-bracket/README.md) | AISI A36 Steel, $8.0\text{ kN}$ vertical load | Max von Mises: **95.29 MPa** (p99: **43.11 MPa**) · Tip Deflection: **0.1534 mm** · **FoS: 2.62** (p99: 5.80) · Mass: 11.27 kg | `.FCStd`, `.STEP`, `.DXF`, `.STL`, CalculiX FEA |
| **03** | [Generic Industrial Machine Mount ($u_e$ CNC-Lightened)](./cases/03-ue-cnc-bracket/README.md) | Al 6061-T6, $4.0\text{ kN}$ bearing load | Mass: **−26.05%** (`0.9845` → `0.728 kg`) · Max von Mises: **74.02 MPa** (baseline: 63.96 MPa) · **FoS: 3.73** · $\lambda_1$: **62.608** | `.FCStd`, `.STEP`, `.DXF`, `.STL` (Baseline &amp; CNC-Lightened), CalculiX `*STATIC` + `*BUCKLE` |

---

## Deliverables & Compatibility Scope

* **Standard Deliverables:** Native parametric `.FCStd` files, industry-standard exchange formats (`.STEP`, `.IGES`, `.DXF`, `.STL`), and technical drawings in `.PDF`.
* **Interactive Web Viewer:** Zero-CDN vanilla WebGL2 3D CAD viewer in `docs/index.html` supporting binary/ASCII STL inspection, wireframe toggle, camera presets (`Iso`, `Front`, `Side`, `Top`, `Reset`), and direct downloads for all three case studies.
* **Compatibility Boundary:** Proprietary editable feature-tree files from other commercial CAD suites (`.SLDPRT`, `.IPT`) are not included by default.
* **AutoCAD `.DWG` Requests:** `.DWG` deliverables can be provided upon request via verified conversion from `.DXF`.

---

## Automated Zero-Token Pipeline

All CAD exports, FEA verification runs, and web assets in this repository are generated deterministically on local hardware using FreeCAD 26.3 (`scripts/export_cad_showcase.py`), Gmsh (`C3D10`), and CalculiX (`ccx`):

```powershell
# Case 01 — Parametric Cantilever Jib Crane
& "C:\Program Files\FreeCAD 26.3\bin\python.exe" cases/01-cantilever-jib-crane/build_jib_crane.py

# Case 02 — Parametric Gusseted Industrial Bracket
& "C:\Program Files\FreeCAD 26.3\bin\python.exe" cases/02-gusseted-bracket/build_gusseted_bracket.py

# Case 03 — Generic Industrial Machine Mount (Baseline vs. u_e CNC-Lightened)
& "C:\Program Files\FreeCAD 26.3\bin\python.exe" cases/03-ue-cnc-bracket/build_ue_cnc_bracket.py

# Verify all case studies, CAD assets, viewer integrity, and documentation
python -m unittest discover -s tests -v
```

The pipeline builds each parametric assembly, validates structural integrity via Gmsh (`C3D10`) + CalculiX (`ccx`), exports `.STEP`/`.DXF`/`.STL`, and publishes web-ready assets into `docs/assets/`.

---

## Engineering Scope & Liability Disclaimer

The models, analytical scripts, Finite Element Analysis (FEA) benchmarks, CAD deliverables (`.FCStd`, `.STEP`, `.DXF`, `.STL`), and interactive visualizations in this repository are provided **strictly for educational, methodological demonstration, and technical portfolio purposes**.

* **Idealized Assumptions:** All analytical calculations and numerical simulations rely on idealized boundary conditions, isotropic linear-elastic or simplified contact/fatigue models, and nominal textbook/standard properties (ISO, ASME, AISC, ASTM, NOM).
* **No Professional Certification:** Nothing in this repository constitutes a certified structural calculation, fabrication sign-off, or Professional Engineer (PE) approval.
* **Real-World Deployment:** Any physical fabrication, load-bearing installation, or safety-critical application requires independent experimental/physical testing, verification of actual material certificates, welding/manufacturing tolerances, local building or industrial code compliance, and formal review and sign-off by a licensed engineer.
* **License & Warranty:** Provided under the **MIT License** on an **"AS IS"** basis, without warranty of any kind, express or implied.

<details>
<summary>Aviso de Alcance y Responsabilidad Técnica (Español)</summary>

<br>

Los modelos, scripts de cálculo, benchmarks de Análisis por Elementos Finitos (FEA), entregables CAD (`.FCStd`, `.STEP`, `.DXF`, `.STL`) y visualizaciones interactivas de este repositorio se publican **estrictamente con fines educativos, de demostración metodológica y de portafolio técnico**.

* **Supuestos Idealizados:** Todos los cálculos analíticos y simulaciones numéricas parten de condiciones de frontera idealizadas, modelos constitutivos simplificados y propiedades nominales de normas o literatura técnica (ISO, ASME, AISC, ASTM, NOM).
* **Sin Certificación Profesional:** El contenido no constituye una memoria de cálculo certificada, dictamen estructural ni autorización de fabricación.
* **Uso en Producción o Campo:** Cualquier fabricación física, montaje bajo carga o aplicación crítica de seguridad requiere pruebas físicas independientes, verificación de certificados reales de material, tolerancias de manufactura/soldadura, cumplimiento normativo vigente y revisión/firma de un ingeniero responsable acreditado.
* **Licencia y Garantía:** Distribuido bajo **Licencia MIT** *"TAL CUAL"* (*AS IS*), sin garantías expresas ni implícitas.

</details>

---

<details>
<summary>Resumen en Español (Portafolio CAD y FEA)</summary>

<br>

Portafolio de ingeniería mecánica enfocado en diseño CAD paramétrico (**AutoCAD** y **FreeCAD**), validación estructural por elementos finitos (**CalculiX / Gmsh**) y entregables en formatos estándar de la industria (`.STEP`, `.DXF`, `.STL`) listos para manufactura o importación en cualquier software comercial.

Incluye tres casos de estudio verificados (**01:** Grúa pluma en voladizo; **02:** Ménsula industrial con cartabones; **03:** Soporte genérico de máquina aligerado por energía de deformación elástica $u_e$ con filtro CNC) y un visor 3D interactivo **zero-CDN en WebGL2** publicado con GitHub Pages para inspección directa sin necesidad de instalar software CAD ni depender de librerías externas.

Los entregables estándar incluyen `.FCStd`, `.STEP`, `.IGES`, `.DXF`, `.STL` y planos `.PDF`; formatos propietarios de otras suites (`.SLDPRT`, `.IPT`) no se incluyen por defecto y `.DWG` se entrega bajo solicitud previa vía conversión verificada desde `.DXF`.

</details>
