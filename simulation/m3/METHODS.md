# M3 model and verification notes

The design calculations use the [active requirements](../../REQUIREMENTS.md), the [frozen numerical criteria](M3_CRITERIA.md) and the [specialist sources](../../reviews/m3_research.md). All dimensional calculations use SI. The CAD and drawing layer uses millimeters. Design-point properties are constant dry air at 303.15 K and 101325 Pa, with density from the ideal-gas law, viscosity 1.85e−5 Pa s, air conductivity 0.0263 W/(m K) and specific heat 1006 J/(kg K). Source power is delivered heat under an omitted-parasitic-path assumption. Numerical source temperature denotes the area-mean footprint boundary with added case and joint rises, mapped to a future case-flank probe by an assumed case term.

## Installed airflow

For a rectangular branch $s$ is the square root of passage area, $D_h$ the hydraulic diameter, $U=Q/A$ the branch bulk speed and $L$ the wetted length. Derive the pressure drop from the perimeter mean shear:

$$
D_h=4A/P,\qquad f_F=\overline\tau_w/(\rho U^2/2),\qquad
\Delta p=4f_F (L/D_h)(\rho U^2/2).
$$

The developed term is $Po_D\mu L U/(2D_h^2)$, with $Po_D$ the Darcy rectangular Poiseuille polynomial. Combining the entry and developed apparent Fanning terms in quadrature gives:

$$
\Delta p_{\rm branch}=\sqrt{(\Delta p_{\rm fd})^2 +
   [6.88\sqrt{\mu\rho L U^3}/D_h]^2} + K_{\rm branch}\rho U^2/2 .
$$

The apparent entry term comes from the square-root-area Reynolds scaling. The pressure conversion uses $D_h$ due to the wall-shear definition. The [independent reference](../../reviews/m3_verification.md) checks this against the exact rectangular velocity series. M3 preserves the historical M1 numerical results under their original formula.

Core, tip and two equivalent perimeter-clearance paths intersect at a common branch drop $p_b$. The sum equals total fan flow. Using the typical digitized static pressure curve, solve

$$
p_{\rm fan,s}(Q,\rho)-p_b-K_{\rm face}\rho U_{\rm face}^2/2
-(K_{\rm jet}-1)\rho U_{\rm outlet}^2/2=0 .
$$

The minus one on the jet coefficient converts fan static to the same total-pressure basis. The bracket stays inside the marked fan curve. The CAD rear grille has 768 mm² nominal opening and a 2.5 mm pre-grille clearance in the selected design. The flow-face ideal area is 1062.2 mm², giving an open fraction of 0.723. The opening proxy $1.5(1-\phi)/\phi^2$ gives 0.795 on the design face velocity. The common coefficient adds 1.7 for other entrance and exit effects. This is scenario evidence. The inlet grille, leakage path roughness, switchbacks and wake interaction need installation evidence. The adverse total coefficient is 5.0, and short plenum effects enter through geometry-specific local allowances plus future measured head losses.

## Heat transfer

For the dense stock skived channel, Teertstra's $Nu_b^*$ is inlet referenced at the fin sides. Evaluate using $Re^*=\rho U b^2/(\mu L)$, $Pr=\mu c_p/k_a$, and local gap $b$. Criteria use $0.1 \le Re^*\le100$, $b/H\le0.15$ and $Re_{D_h}\le2000$ as in M1. For the wide rectangular passage, $b/H\approx0.44$ and typical $Re^*\gt100$. Use Muzychka–Yovanovich mean uniform-wall rectangular heat transfer and apply its bulk coefficient to the actual dominant side area. This thermal condition has mixed heated sides and nearly insulated top, so model-form error remains. Evaluate a deliberately favorable scenario with 30% higher coefficient, floor area and zero solid spreading. The wide baseline still misses. [Muzychka and Yovanovich 2004](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl04-22.pdf) · [Teertstra et al.](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl02-1.pdf).

The analytical model uses $R_\theta=R_{\rm case}+R_{\rm joint}+R_{\rm base}+R_{\rm spread}+1/G_{\rm core}$ with source rise $P_h R_\theta$. $R_{\rm joint}=(t/k+R''_{\rm dry})/A_{\rm footprint}$; an 0.10 mm film at 2 W/(m K), additional 0.00012 m² K/W and 800 mm² patch give 0.2125 K/W. Nominal case rise uses 0.22 K/W separately. Base uses the uniform slab mode and spreading uses the nonuniform centered Robin Fourier series. Fin efficiency reuses the M1 adiabatic-tip formula. The analytical model treats the air as uniform over the bank.

For explicit channels, preserve the dense correlation’s isothermal effectiveness $\epsilon=G_{\rm isothermal}/C$ with $C=\dot m c_p$. Calculate the bulk film $h=-C\ln(1-\epsilon)/A_{\rm side}$. Integrate heating once in the channel balance. The wide model directly supplies bulk $h$. Mesh spacing and the advective channel model determine temperature smoothing. As a consequence, at fixed fluid loading this model is linear in heater power. Nominal 10 and 22 W values are the fine-grid 20 W solution scaled by power. The combined stress is solved at its own flow, film, conductivity and interface.

## Discretization and use limits

Solid cells are Cartesian and aligned with rectangular fins. Across each internal face $G=kA/d_c$, where $d_c$ is adjacent-center separation. Fin surface contribution uses $G=A/(d_{1/2}/k+1/h)$. Prescribed patch flux enters the lower face by overlapping its specified area with each column. At external solid surfaces use zero heat flux apart from the heater patch and inner fin sides. Each air control-volume uses a mixed bulk temperature and $C(T_i-T_{i-1})$ with inlet rise zero. Cell pairs exchange equal and opposite internal heat. Compare source face temperature with half-cell reconstruction and add $P(R_{\rm joint}+R_{\rm case})$. Store the fine field on the same nominal pitch and base thickness as the CAD proxy. Supplier mounting holes and tapered tips are abstracted. No main M2 solver routine is imported into M3 analysis.

The refinement ratio is 2 for each partition. The reported observed temperature order and fine grid index use successive grid differences with a 1.25 safety factor. First-order air advection and source patch sampling limit the attainable order. The combined adverse bank distribution multiplies linear cross-bank skew and quadratic center depletion, then renormalizes the mass flow. This is a prescribed thermal stress rather than a predicted velocity field. Installed airflow uncertainty, hotspot offsets within the heater case and real guard drag dominate mesh error. Finer flow modeling would leave the largest unknowns in the fan installation, as-built sealing and case-to-joint path. Obtain these bounds independently in the [M4 test handoff](../../hardware/M3_design_notes.md).
