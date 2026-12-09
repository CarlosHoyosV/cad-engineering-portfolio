# Case Study 01: Parametric Cantilever Jib Crane (AISI A36)

**Design Objective:** Wall/column-mounted cantilever jib crane engineered to support a vertical tip load of **2,500 N** at a **1,800 mm** boom span with a target structural Factor of Safety $\text{FoS} \ge 2.0$ and minimal tip deflection.

![Case Study 01 Structural Schematic](./outputs/jib_crane_schematic.svg)

---

## Parametric Specifications & Material

| Parameter | Value | Standard / Notes |
| :--- | :--- | :--- |
| **Material** | AISI A36 Structural Steel | $E = 200\text{ GPa}$, $\nu = 0.26$, $S_y = 250\text{ MPa}$, $\rho = 7,850\text{ kg/m}^3$ |
| **Vertical Column** | HSS $150 \times 150 \times 8\text{ mm}$ ($H = 2,400\text{ mm}$) | Top & bottom $320 \times 320 \times 16\text{ mm}$ baseplates ($4 \times \varnothing 18\text{ mm}$ bolts) |
| **Cantilever Boom** | RHS $120 \times 80 \times 6\text{ mm}$ ($L = 1,800\text{ mm}$) | Strong-axis vertical orientation ($I_{xx} = 4.38 \times 10^6\text{ mm}^4$) |
| **Diagonal Brace** | RHS $80 \times 60 \times 5\text{ mm}$ | Anchored at $x = 1,050\text{ mm}$ on boom, $z = 1,050\text{ mm}$ on column |
| **Corner Gusset & Lug** | $10\text{ mm}$ gusset + $16\text{ mm}$ tip lug ($\varnothing 28\text{ mm}$ bore) | Reduces local bending stress concentration |
| **Total Assembly Mass** | **160.76 kg** ($20,478.74\text{ cm}^3$) | Bounding box: $2,035 \times 320 \times 2,400\text{ mm}$ |

---

## Structural Verification: Analytical vs. CalculiX FEA

The assembly was meshed with **19,712 nodes** using quadratic tetrahedral elements (`C3D10`) in **Gmsh** and solved in **CalculiX (`ccx`)** with fixed displacement constraints on the top/bottom baseplates and a distributed $-2,500\text{ N}$ vertical load at the tip lifting lug.

| Configuration | Method | Max Stress (MPa) | Max Tip Deflection (mm) | Factor of Safety ($S_y / \sigma_{\max}$) |
| :--- | :--- | :--- | :--- | :--- |
| **Baseline (Unbraced Boom)** | Euler-Bernoulli Analytical | 61.62 | 5.55 | 4.06 |
| **Braced Overhang ($L_{\text{ov}} = 750\text{ mm}$)** | Euler-Bernoulli Analytical | 25.68 | 0.40 *(overhang)* | 9.74 |
| **Full Assembly (Braced + Gusset)** | **CalculiX 3D FEA (`C3D10`)** | **25.82** *(von Mises)* | **1.042** *(global tip)* | **9.68** |

**Key Engineering Takeaways:**
* Adding the diagonal RHS brace and corner gusset reduced peak stress by **58.1%** (61.62 MPa to 25.82 MPa) and tip deflection by **81.2%** (5.55 mm to 1.042 mm).
* CalculiX 3D FEA stress (**25.82 MPa**) agrees within **0.5%** of the analytical overhang bending prediction (**25.68 MPa**), validating boundary conditions and mesh convergence.

---

## Industry-Standard Deliverables

All files are generated deterministically via [`build_jib_crane.py`](./build_jib_crane.py) in FreeCAD 1.1+:

* [`jib_crane.step`](./outputs/jib_crane.step) — Neutral ISO 10303-21 STEP solid assembly (importable in AutoCAD, SolidWorks, Inventor, Fusion, ANSYS)
* [`jib_crane.dxf`](./outputs/jib_crane.dxf) — 2D CAD exchange drawing
* [`jib_crane.stl`](./outputs/jib_crane.stl) — Tessellated 3D mesh (1,472 facets) for web visualization
* [`jib_crane.FCStd`](./outputs/jib_crane.FCStd) — Native parametric FreeCAD source assembly
* [`metrics.json`](./outputs/metrics.json) — Complete mass, bounding box, and FEA verification telemetry

---

<details>
<summary>Resumen en Español (Caso de Estudio 01)</summary>

<br>

Grúa estructural tipo bandera en voladizo reconstruida paramétricamente desde cero en **FreeCAD 1.1+** bajo acero estructural **AISI A36** ($S_y = 250\text{ MPa}$) para una carga nominal de **2,500 N** a **1,800 mm** de alcance.

La incorporación del tirante diagonal (RHS $80 \times 60 \times 5\text{ mm}$) y cartela de refuerzo redujo el esfuerzo máximo en un **58.1%** (de 61.62 MPa a **25.82 MPa** von Mises en CalculiX `C3D10`) y la deflexión en punta en un **81.2%** (de 5.55 mm a **1.042 mm**), alcanzando un **Factor de Seguridad de 9.68**. Todos los entregables están disponibles en formatos neutros estándar de la industria (`.STEP`, `.DXF`, `.STL`).

</details>
