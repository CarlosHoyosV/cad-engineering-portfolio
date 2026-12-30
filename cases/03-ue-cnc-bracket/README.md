# Case Study 03: Generic Industrial Machine Mount — Baseline vs. Elastic Strain Energy ($u_e$) CNC-Filtered Lightening

**Design Objective:** Lighten a CNC-machined **Aluminum 6061-T6** industrial actuator/machine mounting plate ($220 \times 120 \times 14\text{ mm}$) carrying a **$4,000\text{ N}$** vertical downward load by **15–30%** while preserving frozen fastener collars ($\ge 2.5\,D$), enforcing a physical CNC tool-radius filter ($r_{\min} = 4.0\text{ mm}$, compatible with $\varnothing 6.35\text{ mm}$ endmills), maintaining yield $\text{FoS} \ge 2.0$ (target $\ge 3.0$), linear buckling factor $\lambda_1 > 2.0$, and **0 negative `C3D10` Jacobians**.

![Case Study 03 — Baseline vs. u_e CNC-Filtered Lightening Comparison](./outputs/ue_cnc_comparison.svg)

---

## 1. Engineering Specification & Manufacturing Constraints

| Parameter | Specification | Notes / Manufacturing Gate |
| :--- | :--- | :--- |
| **Material** | **Aluminum 6061-T6** | $E = 69,000\text{ MPa}$, $\nu = 0.33$, $S_y = 276\text{ MPa}$, $\rho = 2,700\text{ kg/m}^3$ |
| **Outer Envelope** | $220 \times 120 \times 14\text{ mm}$ | Outer corner fillets $R = 10.0\text{ mm}$; outer perimeter rib $\ge 12.0\text{ mm}$ (gate $\ge 10\text{ mm}$) |
| **Fixed Mounting Bores** | $2 \times \varnothing 10.0\text{ mm}$ (M10) | Centered at $(24, 92)$ and $(24, 28)\text{ mm}$; fixed $u_x = u_y = u_z = 0$ on cylindrical surfaces |
| **Actuator Load Bore** | $1 \times \varnothing 12.0\text{ mm}$ | Centered at $(192, 60)\text{ mm}$; rigid-pin coupled vertical load $F_y = -4,000\text{ N}$ |
| **Frozen Non-Design Collars** | $R = 14\text{ mm}$ (M10), $R = 16\text{ mm}$ ($\varnothing 12$) | Collar diameter ratio $2.80\,D$ and $2.67\,D$ (strictly $\ge 2.5\,D$); min clearance $6.36\text{ mm}$ |
| **CNC Tool-Radius Filter** | $r_{\min} = 4.0\text{ mm}$ | All 3 through-pockets use internal corner fillets $R = 5.5\text{ mm} > r_{\min}$ ($\varnothing 6.35\text{ mm}$ endmill) |
| **FEA Solver Stack** | **Gmsh `C3D10` + CalculiX `ccx`** | Two-stage 3D quadratic tetrahedral `*STATIC` + `*BUCKLE` verification |

---

## 2. Two-Stage Physics-Guided $u_e$ Lightening Pipeline

1. **Stage 1 — Baseline Elastic Strain Energy Mapping (`*STATIC` + `*BUCKLE`):**  
   The solid baseline plate is meshed from its exact FreeCAD OpenCASCADE BREP (`20,677` nodes, `11,555` `C3D10` elements) and solved in CalculiX. Isotropic linear-elastic strain energy density $u_e = \frac{1}{2}\boldsymbol{\sigma}:\boldsymbol{\varepsilon}$ is computed across the 3D domain, identifying the primary upper diagonal tension chord from $(24, 92)$ to $(192, 60)\text{ mm}$ and lower diagonal compression chord from $(24, 28)$ to $(192, 60)\text{ mm}$.
2. **Stage 2 — CNC-Filtered Pocket Synthesis & Verification:**  
   Three through-pockets (`pocket_1_central_web`, `pocket_2_upper_right`, `pocket_3_lower_right`) are carved strictly inside the low-$u_e$ interior zones outside all frozen collars and perimeter ribs, with $R = 5.5\text{ mm}$ corner fillets. The mean baseline $u_e$ in the removed pocket volume is **`0.3695x`** of the retained load-path $u_e$ (well below the `< 0.65` physics-guided threshold). The lightened solid (`21,377` nodes, `11,528` `C3D10` elements) is then re-verified under identical `*STATIC` and `*BUCKLE` boundary conditions.

---

## 3. Structural Verification: Baseline Solid vs. CNC-Lightened

| Metric | Baseline Solid (`C3D10`) | CNC-Lightened (`C3D10`) | Engineering Gate / Delta |
| :--- | :---: | :---: | :---: |
| **CAD Mass** | `0.9845 kg` (`364.62 cm³`) | **`0.7280 kg`** (`269.63 cm³`) | **`-26.05%`** *(target 15–30%)* |
| **$u_e$ Removed / Retained Ratio** | `1.000` *(reference)* | **`0.3695`** | **`< 0.65` [PASS]** |
| **Max von Mises Stress ($\sigma_{\text{vM}}$)** | `63.96 MPa` *(P99: `29.43 MPa`)* | **`74.02 MPa`** *(P99: `48.70 MPa`)* | `+15.7%` vs. $S_y = 276\text{ MPa}$ |
| **Yield Factor of Safety ($S_y / \sigma_{\text{vM}}$)** | `4.31` | **`3.73`** | **`>= 3.0` (gate `>= 2.0`) [PASS]** |
| **Load Bore Vertical Deflection ($u_y$)** | `-0.0852 mm` | **`-0.1667 mm`** | Compliance ratio $C / C_0 = 1.957$ |
| **Linear Buckling (`*BUCKLE` $\lambda_1$)** | `109.12` | **`62.61`** | **`> 2.0` [PASS]** |
| **Min Pocket Fillet / $r_{\min}$** | N/A *(solid)* | **`5.5 mm / 4.0 mm`** | $\varnothing 6.35\text{ mm}$ endmill **[PASS]** |
| **Negative Jacobians (Gauss + `ccx` log)** | **`0`** *(min $\det J = 24.50$)* | **`0`** *(min $\det J = 15.54$)* | **`== 0` [PASS]** |

---

## 4. Industry-Standard Deliverables & Reproducibility

All CAD geometry, neutral exchange files, FEA telemetry, and CIELAB drafting graphics are generated deterministically by [`build_ue_cnc_bracket.py`](./build_ue_cnc_bracket.py) using FreeCAD 26.3 and `scripts/export_cad_showcase.py`:

* **Baseline Solid:** [`machine_mount_baseline.FCStd`](./outputs/machine_mount_baseline.FCStd) · [`machine_mount_baseline.step`](./outputs/machine_mount_baseline.step) · [`machine_mount_baseline.dxf`](./outputs/machine_mount_baseline.dxf) · [`machine_mount_baseline.stl`](./outputs/machine_mount_baseline.stl)
* **CNC-Lightened Solid:** [`machine_mount_cnc_lightened.FCStd`](./outputs/machine_mount_cnc_lightened.FCStd) · [`machine_mount_cnc_lightened.step`](./outputs/machine_mount_cnc_lightened.step) · [`machine_mount_cnc_lightened.dxf`](./outputs/machine_mount_cnc_lightened.dxf) · [`machine_mount_cnc_lightened.stl`](./outputs/machine_mount_cnc_lightened.stl)
* **Verification Telemetry & Graphics:** [`metrics.json`](./outputs/metrics.json) · [`export_metrics.json`](./outputs/export_metrics.json) · [`ue_cnc_comparison.svg`](./outputs/ue_cnc_comparison.svg)

```powershell
# Regenerate both CAD models, two-stage CalculiX *STATIC/*BUCKLE FEA, neutral exports, and SVG
& "C:\Program Files\FreeCAD 26.3\bin\python.exe" cases/03-ue-cnc-bracket/build_ue_cnc_bracket.py

# Run deterministic unit test verification suite (pure Python stdlib)
python -m unittest discover -s tests -v
```

---

<details>
<summary>Resumen en Español (Caso de Estudio 03)</summary>

<br>

Placa industrial genérica de montaje para actuador en **Aluminio 6061-T6** ($220 \times 120 \times 14\text{ mm}$, radios externos $R = 10\text{ mm}$, dos barrenos fijos M10 $\varnothing 10\text{ mm}$ y un barreno frontal de carga $\varnothing 12\text{ mm}$ sometido a $F_y = -4,000\text{ N}$), modelada paramétricamente en **FreeCAD 26.3** y validada en dos etapas con **Gmsh (`C3D10`) + CalculiX (`*STATIC` y `*BUCKLE`)**.

A partir del mapa tridimensional de densidad de energía de deformación elástica $u_e = \frac{1}{2}\boldsymbol{\sigma}:\boldsymbol{\varepsilon}$ del sólido base, se mecanizan tres cavidades pasantes exclusivamente en zonas de baja energía ($u_e$ removido/retenido = **`0.3695`** $< 0.65$), preservando collares no diseñables $\ge 2.5\,D$ ($R = 14\text{ mm}$ y $R = 16\text{ mm}$), costillas perimetrales $\ge 12\text{ mm}$ y filtro físico de herramienta CNC $r_{\min} = 4.0\text{ mm}$ (radios de esquina $R = 5.5\text{ mm}$, compatibles con cortador $\varnothing 6.35\text{ mm}$). La versión aligerada reduce la masa en **`26.05%`** (de `0.9845 kg` a `0.7280 kg`) manteniendo un **Factor de Seguridad a cedencia de `3.73`** ($\sigma_{\text{vM}} = 74.02\text{ MPa}$), factor de pandeo lineal **`*BUCKLE` $\lambda_1 = 62.61 > 2.0$** y **`0` jacobianos negativos** en ambos modelos.

</details>
