# Baseline material screening — Task 4

Representative commercial materials, not universal polymer properties. The
static analysis is an academic exercise and is not an assessment of actual
flightworthiness, impact or fatigue performance.

| Input | PA66: Ensinger TECAMID 66 natural | ABS: Ensinger TECARAN ABS grey |
|---|---:|---:|
| Density (kg/m³) | 1150 | 1040 |
| Tensile elastic modulus (MPa) | 3500 | 1700 |
| Tensile yield strength (MPa) | 84 | 32 |
| Poisson ratio (assumed, not supplier values) | 0.39 | 0.35 |
| Baseline CAD mass (g) | 15.8701 | 14.3521 |

Source datasheets (both use DIN EN ISO 527-2 for tensile properties):
- PA66: https://www.ensinger-online.com/modules/public/sheet/createsheet.php?FILENAME=HZ_TECAMID_66_natural_IN_DE_202602.pdf&FL=0&SID=792&ZOOM=1.2
- ABS: https://www.ensinger-online.com/modules/public/sheet/createsheet.php?FILENAME=HZ_TECARAN_ABS_grey_SP_DE_202611.pdf&FL=13&SID=653&ZOOM=1.2

First-order screening using the supplied academic load and the assumed
straight-length interpretation. CAD volume 13,800.071164 mm³; nominal
load-line offset 75 mm from the support axis, resultant 100 N.

- Area A = π·10²/4 = 78.5398 mm².
- Second moment of area I = π·10⁴/64 = 490.8739 mm⁴.
- Nominal bending moment magnitude = 7,500 N·mm.
- Extreme nominal bending stress plus direct axial stress magnitude =
  7,500·5/490.8739 + 100/78.5398 = approximately 77.67 MPa.
- Nominal yield factors: PA66 84/77.67 ≈ 1.08; ABS 32/77.67 ≈ 0.41.

PA66 is selected for the comparison because of its higher nominal stiffness
and tensile yield strength. The simple beam screening neglects curved-beam
effects, large deformation, support/loading stress concentrations, material
nonlinearity and PA66 moisture conditioning. It is not a finite-element
result or a pass/fail certification. The modulus and yield strength vary with
grade, environment, manufacturing process and conditioning. All subsequent
comparative analyses use the same stated material assumptions.
