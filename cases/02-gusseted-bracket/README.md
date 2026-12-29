# Case Study 02: Parametric Gusseted Industrial Bracket (AISI A36)

**Design Objective:** Heavy-duty welded structural steel wall bracket engineered to carry a vertical downward load of **8,000 N** distributed over the outer shelf bearing zone ($x \in [195, 254]\text{ mm}$), preventing plate yielding ($\text{FoS} \ge 2.0$, field P99 $\text{FoS} \ge 3.0$) and minimizing cantilever tip deflection.

![Case Study 02 Structural Schematic](./outputs/gusseted_bracket_schematic.svg)

---

## Parametric Specifications & Material

| Parameter | Value | Standard / Notes |
| :--- | :--- | :--- |
| **Material** | AISI A36 Structural Steel | $E = 200\text{ GPa}$, $\nu = 0.26$, $S_y = 250\text{ MPa}$, $\rho = 7,850\text{ kg/m}^3$ |
| **Vertical Mounting Backplate** | $260\text{ mm (Z)} \times 160\text{ mm (Y)} \times 14\text{ mm (X)}$ | $4 \times \varnothing 14\text{ mm}$ M12 clearance holes ($96 \times 216\text{ mm}$ bolt pattern) |
| **Horizontal Load Shelf** | $240\text{ mm (X)} \times 160\text{ mm (Y)} \times 14\text{ mm (Z)}$ | $2 \times \varnothing 14\text{ mm}$ fixture holes at $x = 224\text{ mm}$, $y = \pm 45\text{ mm}$ |
| **Dual Structural Gussets** | $2 \times 10\text{ mm}$ plates at $y = \pm 50\text{ mm}$ | Span $180\text{ mm}$ along shelf, $160\text{ mm}$ along backplate; $12\text{ mm}$ squared weld toes + $4\text{ mm}$ top-seam chamfer |
| **Applied Load & Boundary Conditions** | $F_z = -8,000\text{ N}$ over $x \in [195, 254]\text{ mm}$ | Uniform `*DLOAD` pressure ($0.8762\text{ MPa}$); rear mounting face $x \le 1.0\text{ mm}$ fixed ($u_x = u_y = u_z = 0$) |
| **Total Assembly Mass** | **11.27 kg** ($1,435.71\text{ cm}^3$) | Single fused solid (`solid_count = 1`); bounding box $254.0 \times 160.0 \times 260.0\text{ mm}$ |

---

## Structural Verification: Analytical Baseline vs. CalculiX 3D FEA

The single-solid bracket was meshed in **Gmsh** using **9,891 quadratic tetrahedral elements (`C3D10`, 18,796 nodes)** with high-order Jacobian optimization (`Mesh.HighOrderOptimize = 2`) and solved in **CalculiX (`ccx`)** under uniform bearing pressure (`*DLOAD`) over the outer shelf zone ($A = 9,130.78\text{ mm}^2$). Static equilibrium was verified directly from the solver reaction force output ($R_{F,z} = 7,965.57\text{ N}$ vs. $8,000.0\text{ N}$, $99.6\%$) with **zero negative or nonpositive Jacobians** (`negative_jacobians = 0`).

| Configuration | Method | Stress Metric (MPa) | Tip Deflection (mm) | Factor of Safety ($S_y / \sigma$) |
| :--- | :--- | :--- | :--- | :--- |
| **Ungusseted Baseline ($160 \times 14\text{ mm}$ shelf)** | Euler-Bernoulli Analytical | **322.19** *(root bending)* | **4.1137** | **0.78** *(FAIL — Yields)* |
| **Gusseted Overhang ($a_{\text{ov}} = 30.5\text{ mm}$)** | Euler-Bernoulli Analytical | **46.68** *(nominal bending)* | — | **5.36** |
| **Gusseted Bracket — Field (P99)** | **CalculiX 3D FEA (`C3D10`)** | **43.11** *(P99 von Mises)* | **0.1534** | **5.80** |
| **Gusseted Bracket — Local Peak** | **CalculiX 3D FEA (`C3D10`)** | **95.29** *(max von Mises)* | **0.1534** | **2.62** |

**Key Engineering Takeaways:**
* Without gussets, the $14\text{ mm}$ A36 cantilever shelf exceeds material yield ($322.19\text{ MPa} > 250\text{ MPa}$, $\text{FoS} = 0.78$) and deflects **$4.114\text{ mm}$** at the tip under an $8\text{ kN}$ load.
* Adding dual symmetric $10\text{ mm}$ triangular gussets reduces peak von Mises stress by **70.4%** ($322.19 \to 95.29\text{ MPa}$, $\text{FoS} = 2.62$), P99 field stress by **86.6%** ($322.19 \to 43.11\text{ MPa}$, $\text{FoS}_{\text{P99}} = 5.80$), and cantilever tip deflection by **96.3%** ($4.1137 \to 0.1534\text{ mm}$).
* The P99 field stress (**43.11 MPa**) agrees within **7.6%** of the analytical overhang bending prediction (**46.68 MPa**), while the local peak (**95.29 MPa**) occurs directly at the gusset-to-shelf toe ($x = 194.0\text{ mm}$) with a well-behaved geometric stress concentration factor ($K_t \approx 2.04$) and **0 negative Jacobians**.

---

## Industry-Standard Deliverables

All artifacts are generated deterministically via [`build_gusseted_bracket.py`](./build_gusseted_bracket.py) in FreeCAD 26.3:

* [`gusseted_bracket.step`](./outputs/gusseted_bracket.step) — Neutral ISO 10303-21 STEP solid model (importable in AutoCAD, SolidWorks, Inventor, Fusion, ANSYS)
* [`gusseted_bracket.dxf`](./outputs/gusseted_bracket.dxf) — 2D CAD exchange drawing
* [`gusseted_bracket.stl`](./outputs/gusseted_bracket.stl) — Watertight tessellated 3D mesh (960 facets) for web visualization
* [`gusseted_bracket.FCStd`](./outputs/gusseted_bracket.FCStd) — Native parametric FreeCAD source document
* [`export_metrics.json`](./outputs/export_metrics.json) & [`metrics.json`](./outputs/metrics.json) — Complete mass, bounding box, mesh quality, and FEA verification telemetry

---

<details>
<summary>Resumen en Español (Caso de Estudio 02)</summary>

<br>

Ménsula industrial pesada con cartelas triangulares simétricas modelada paramétricamente desde cero en **FreeCAD 26.3** en acero estructural **AISI A36** ($S_y = 250\text{ MPa}$) para soportar una carga vertical descendente de **8,000 N** distribuida en la zona exterior de apoyo ($x \in [195, 254]\text{ mm}$).

Mientras que la placa en voladizo sin refuerzo falla por fluencia según Euler-Bernoulli ($\sigma_{\text{base}} = 322.19\text{ MPa} > 250\text{ MPa}$, $\text{FoS} = 0.78$, deflexión $= 4.114\text{ mm}$), la incorporación de dos cartelas simétricas de $10\text{ mm}$ ($180 \times 160\text{ mm}$ en $y = \pm 50\text{ mm}$) validada mediante **CalculiX 3D (`C3D10`, 9,891 elementos, 18,796 nodos, 0 jacobianos negativos)** reduce el esfuerzo pico von Mises en un **70.4%** (**95.29 MPa**, $\text{FoS} = 2.62$), el esfuerzo de campo P99 en un **86.6%** (**43.11 MPa**, $\text{FoS}_{\text{P99}} = 5.80$) y la deflexión en punta en un **96.3%** (**0.1534 mm**), con una masa total de **11.27 kg**. Todos los archivos están disponibles en formatos neutros estándar de la industria (`.STEP`, `.DXF`, `.STL`).

</details>
