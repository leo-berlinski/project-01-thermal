# M1 literature and feasibility review

**2026-11-26 · Requirements 0.2 · Research specialist evidence.** Manufacturer ratings and published experiments refer to the products and rigs cited below. The curve coordinates are inferred from plots. The literature measurements and model checks provide inputs for screening and future validation of Project 01.

## Thermal model

For a shrouded channel with gap $b$, height $H$, length $L$, and bulk velocity $U$, the hydraulic diameter is $D_h=2bH/(b+H)$. Teertstra et al. use the gap and modified Reynolds number $X=Ub^2/(\nu L)$.

$$
Nu_{\rm cap}=X Pr/2,\qquad
Nu_{\rm entry}=0.664\sqrt X Pr^{1/3}\sqrt{1+3.65/\sqrt X},\qquad
Nu_{\rm in}=(Nu_{\rm cap}^{-3}+Nu_{\rm entry}^{-3})^{-1/3}.
$$

Heat rate for two ideal isothermal fin sides is $(k_{\rm air}Nu_{\rm in}/b)(2LH)(T_{\rm base}-T_{\rm in})$. Substitution of $Nu_{\rm cap}$ and $Pr=\mu c_p/k_{\rm air}$ gives $\rho U bH c_p(T_{\rm base}-T_{\rm in})$ as $X$ approaches zero. This includes sensible air heating. An additional effectiveness exponential applied to this conductance would count air warming twice. A separate bulk-referenced model can use $Q=\dot m c_p(T_b-T_{\rm in})[1-\exp(-UA/(\dot m c_p))]$ when its coefficient uses wall-to-local-bulk or log-mean temperature difference. The original correlation applies for $0.1<X<100$, narrow gaps $b\ll H$, approximately uniform inlet velocity, and negligible base and shroud contributions. The project's $b/H\leq 0.15$ and $Re_{D_h}\leq2000$ limits are screening choices. Finite aspect, blower jet maldistribution, and variable wall temperatures remain model-form uncertainties. $X$ combines flow and geometry and does not determine hydrodynamic transition. [Teertstra, Yovanovich and Culham, *Journal of Electronics Manufacturing* 10(4), Eqs. 1–2, 12, 18–19](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl02-1.pdf)

A constant-property fin with uniform $h$, material conductivity $k_s$, wetted transverse perimeter $P$, section $A_c$, and adiabatic tip satisfies $k_sA_c\theta''-hP\theta=0$ with specified base excess $\theta_b$ and $\theta'(H)=0$. Its normalized excess temperature is $\cosh[m(H-z)]/\cosh(mH)$, with $m=\sqrt{hP/(k_sA_c)}$. The heat rate divided by its isothermal counterpart is $\eta_f=\tanh(mH)/(mH)$, approaching one for $mH\to0$. Isolated adiabatic-tip fin effectiveness relative to the displaced base area is $\eta_f PH/A_c$. Use $P=2L$ and $A_c=tL$ for thin side-only project fins. Reproduce the source paper with $P=2(L+t)$. The interior fins have two cooled wide faces and edge fins have one when the channel bank is sealed, for a total side area $2(N-1)LH$ with $N$ fins. The base-to-fin area ratio per passage is $b/(2H)$, though the respective convection coefficients can differ. Published fully developed conjugate solutions find local heat transfer varies with height and tip-gap flow interacts with interfin flow. Separate rectangular bypass and uniform fin coefficients are screening approximations. [Teertstra et al., §§2.3–2.4](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl02-1.pdf) · [Kirk and Hodes, *JFM*, 2025, §§1, 4–6](https://www.cambridge.org/core/journals/journal-of-fluid-mechanics/article/explicit-formulas-for-forced-convection-in-a-shrouded-longitudinalfin-heat-sink-with-clearance/CF414BF3837E38CEFAA6D7A827271DC6)

An effective thermal-interface resistance is $(t_{\rm TIM}/k_{\rm TIM}+R''_{c,1}+R''_{c,2})/A_s$, where $R''$ has units m² K/W and $A_s$ is the nominal contacted area. Use measured total impedance directly when it includes both contacts. Clamp load, roughness, flatness and bond-line thickness influence the result. For illustration, a 100 µm layer of 1 W/(m K) on a 25 mm square yields 0.16 K/W of bulk resistance and 3.2 K drop at 20 W. A centered, uniform-flux rectangle on a slab with adiabatic edges and a uniform effective Robin sink on the opposing face provides a tractable Fourier reference for spreading. Separate the source-area-dependent spreading term from the uniform full-base slab term $t_b/(k_s A_b)$. Define inlet temperature at the exchanger downstream of the blower and track the heater balance $P_h=Q_{\rm core}+Q_{\rm parasitic}$. A parallel heater-to-room leak can lower apparent thermal resistance at the case datum. Core-only screening removes that credit. [Yovanovich, contact and gap conductance review, 2005](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl05-11.pdf) · [Yovanovich, Muzychka and Culham, spreading resistance, 1999, Eqs. 1–4 and rectangular solutions](https://uwaterloo.ca/microelectronics-heat-transfer-laboratory/sites/default/files/uploads/documents/spreading_resistance_3-mhtl99-2.pdf) · [ASTM D5470-17(2024), public scope](https://store.astm.org/standards/d5470)

## Pressure and installed airflow

For a fully developed laminar rectangular duct with $b\leq H$, define aspect ratio $\beta=b/H$ and the exact shape correction

$$
B=1-\frac{192\beta}{\pi^5}\sum_{n=1,3,\ldots}\frac{\tanh(n\pi/(2\beta))}{n^5},\quad
\Delta p_{\rm fd}=\frac{12\mu L U}{b^2 B},\quad
(f_D Re_{D_h})_{\rm fd}=\frac{96}{(1+\beta)^2 B}.
$$

In the infinite-width limit $B\to1$, integrating the parabola $u(y)=(-dp/dx)y(b-y)/(2\mu)$ gives the same pressure drop. For a square, the Darcy product is about 56.91. The first-term approximation is within 0.7% in the authors' fully developed tabulation, with the greatest discrepancy for a square. The Fanning product is one quarter of the Darcy product. [Miyoshi et al., *JFM* 991 A2, Eq. 7.1](https://doi.org/10.1017/jfm.2024.505) · [Muzychka and Yovanovich, *Journal of Fluids Engineering* 131 (2009), §5.1 and Table 2](https://fluidi.mas.bg.ac.rs/mfPhD/jupyter/lesson-1/links/JFG111105.pdf)

For a short duct from a roughly uniform inlet, define $\ell=\sqrt{bH}$, $Re_\ell=\rho U\ell/\mu$, and $L^+=L/(\ell Re_\ell)$. In the Muzychka–Yovanovich $n=2$ correlation, the apparent Fanning product is $\operatorname{hypot}(3.44/\sqrt{L^+}, F_{\rm fd})$, where $F_{\rm fd}=(f_D Re_{D_h})_{\rm fd}\ell/(4D_h)$. Pressure drop follows from $4(L/\ell)(F_{\rm app}/Re_\ell)\rho U^2/2$. Equivalently, combine developed pressure and the short-duct term $6.88\sqrt{\mu\rho L U^3/\ell}$ in quadrature. Compared with published numerical development data, the source gives 1.16%, 2.04% and 3.33% RMS differences for rectangles of aspect ratio 0.5 and 0.2 and parallel plates, respectively. The apparent static pressure difference includes velocity-profile growth. Separate losses can be added for physical contractions, guards, plenums and discharge with distinct velocity bases. For a refined total-pressure balance, subtract $(\alpha_{E,\rm out}-\alpha_{E,\rm in})\rho U^2/2$ from the channel's apparent static drop, with $\alpha_E=\int u^3dA/(AU^3)$, and use a compatible exit mixing loss. Using bulk velocity throughout is a screening approximation. [Muzychka and Yovanovich, §§3, 6.1, 6.2, Eq. 69 and Table 5](https://fluidi.mas.bg.ac.rs/mfPhD/jupyter/lesson-1/links/JFG111105.pdf)

### Delta blower curves

Both 12 V centrifugal candidates have tachometers and a drawing envelope of 51.0 × 51.3 × 15.0 mm, with an approximately 12.2 × 17.6 mm internal outlet. The catalog electrical values enable an operational comparison before V-04 measures installed input. The chart uses 12 V, room temperature and 65% RH, and the high-power PDF's notes give 25 °C and 65% RH as standard test conditions. Treat plotted pressure as nominal static because the endpoint matches the zero-static flow rating. The detailed test-duct configuration is unspecified. [Delta BFB0512HH-F00, 2004-07-02 rev. 00, numbered pp. 1, 5, 6](https://www.delta-fan.com/Download/Spec/BFB0512HH-F00.pdf) · [Delta BFB0512M-F00, 2007-09-07 rev. 00, numbered pp. 1, 5, 6](https://www.delta-fan.com/Download/Spec/BFB0512M-F00.pdf)

| Candidate | Nominal/max power | Nominal speed | Nominal/max acoustic rating |
| --- | --- | --- | --- |
| BFB0512HH-F00 | 2.52 / 3.84 W | 6500 rpm | 45 / 48 dBA |
| BFB0512M-F00 | 1.20 / 1.80 W | 4500 rpm | 32.5 / 37.5 dBA |

Linear interpolation between the following graph-read metric points is sufficient for screening. Convert m³/min by dividing by 60 and mm H₂O by multiplying by 9.80665. The high-power chart at 90% zoom had horizontal 0–0.14 m³/min endpoints x = 610.5–956.5 px and vertical 0–24 mm H₂O endpoints y = 744.5–283.5 px. The low-power chart at 90% zoom had x = 589–948 px and y = 748.5–270.5 px for the same axis limits. Auxiliary imperial axes have separately positioned ticks consistent with the metric scales. Approximate reading allowance is ±0.002 m³/min and ±0.4 mm H₂O. Installed variation and manufacturer tolerance are separate.

| HH flow (m³/min) | HH pressure (mm H₂O) | M flow (m³/min) | M pressure (mm H₂O) |
| ---: | ---: | ---: | ---: |
| 0.000 | 22.0 | 0.000 | 11.0 |
| 0.020 | 21.0 | 0.020 | 9.7 |
| 0.040 | 20.1 | 0.040 | 8.2 |
| 0.060 | 18.1 | 0.050 | 7.1 |
| 0.073 | 16.9 | 0.060 | 5.6 |
| 0.080 | 15.0 | 0.070 | 4.0 |
| 0.095 | 11.5 | 0.080 | 2.0 |
| 0.100 | 10.0 | 0.090 | 0.0 |
| 0.120 | 3.3 | | |
| 0.130 | 0.0 | | |

The HH shutoff minimum is 15.72 mm H₂O. The sheet lists conflicting minimum free-air values of 0.095 m³/min and 3.99 CFM, which converts to 0.1130 m³/min. The M minimum free-air flow is 0.077 m³/min and the minimum shutoff is 6.32 mm H₂O. Point ratings provide no installed minimum curve, and assumed fan derating factors have scenario status. To match pressure bases under the AMCA convention, $P_{\rm fan,total}=P_{\rm chart,static}+\rho(Q/A_{\rm outlet})^2/2$. The drawn outlet gives about 51 Pa of velocity pressure at 0.002 m³/s and 1.17 kg/m³. Account for dissipation or recovery through the blower transition and guard. The small outlet motivates assessing face maldistribution. The tachometer can establish speed and command repeatability. Installed flow still needs independent evidence if its uncertainty controls V-14. [AMCA 201-23, §§4.2.7–4.2.9 and 8.12](https://www.amca.org/assets/resources/public/Standards%20for%20Member%20Download/amca-201-23.pdf)

## Experimental and numerical comparison targets

Teertstra et al. Fig. 7 presents wind-tunnel observations. The prototype documented in Fig. 6 uses $b=2.18$ mm, $t=1.25$ mm, $L=115$ mm, $H=49$ mm, $N=15$ and $k_s=200$ W/(m K). The back-to-back shrouded rig covers 2–8 m/s approach velocity and 100–500 W total electrical input. The authors report 2.1% RMS and 6% maximum model-data difference, with relative measured-variable uncertainties of ±2.5% for $X$ and ±2% for $Nu$. The air distribution, fin aspect and thermal conditions differ from Project 01. [Teertstra et al., Figs. 6–7 and §3](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl02-1.pdf)

Eight open-square centers were read manually from the log–log axes at 33% zoom. The horizontal calibration is x = 1049 and 1147 pixels for $X=10,20$, and vertical calibration y = 527 and 394 pixels for $Nu=1,2$. The read has roughly 1.5% resolution uncertainty per coordinate, depending on mark overlap. The calculated $Nu$ uses the paper's fin efficiency and constant reference properties $Pr=0.708$ and $k_{\rm air}=0.0262$ W/(m K) in place of the experiment's variable film-state properties.

| Center (x px, y px) | $X$ inferred | $Nu$, measured and graph read | $Nu$, calculated | Relative error |
| --- | ---: | ---: | ---: | ---: |
| 1021, 411 | 8.20 | 1.830 | 1.850 | +1.07% |
| 1039, 397 | 9.32 | 1.969 | 1.976 | +0.37% |
| 1095, 368 | 13.85 | 2.290 | 2.368 | +3.38% |
| 1129, 348 | 17.61 | 2.542 | 2.606 | +2.53% |
| 1160, 331 | 21.93 | 2.777 | 2.827 | +1.80% |
| 1194, 312 | 27.89 | 3.066 | 3.077 | +0.34% |
| 1218, 295 | 33.05 | 3.350 | 3.259 | −2.72% |
| 1239, 284 | 38.34 | 3.548 | 3.424 | −3.49% |

Reproduce with $X=10\,2^{(x-1049)/98}$ and $Nu_{\rm read}=2^{(527-y)/133}$. Calculate $Nu_{\rm calc}=Nu_{\rm in}\tanh(mH)/(mH)$ with $h=k_{\rm air}Nu_{\rm in}/b$, $P=2(L+t)$ and $A_c=tL$. The eight relative errors give approximately 2.3% RMS. This is a limited reproduction of the source correlation against the authors' observations.

For model verification beyond the slab and developed momentum cases, Sparrow's NACA TN 3331 Figs. 2–3 provide constant-property simultaneous entry solutions for a flat duct with uniform wall temperature and air-like $Pr=0.72$. The report uses bulk/log-mean temperature difference and connects short-duct analysis to a developed parabolic velocity solution by graphical fairing. For developed shrouded flow with tip clearance, Miyoshi et al. and Kirk and Hodes give geometry-specific periodic isothermal or conjugate solutions. An independent parallel-flow experiment by Pouryoussefi and Zhang gives pressure drop and thermal resistance of a 53 mm-long aluminum plate heat sink, tested at 4.7–12.5 m/s approach velocity. Its 80 × 110 mm test section, 20 mm long fin height, 4.5 mm pitch, assembly contact, alternate pin configuration, and pressure planes need to be represented if used for a matched comparison. [Sparrow NACA TN 3331, full PDF](https://digital.library.unt.edu/ark%3A/67531/metadc57449/m2/1/high_res_d/19930084124.pdf) · [Miyoshi et al., JFM](https://doi.org/10.1017/jfm.2024.505) · [Kirk and Hodes, JFM](https://www.cambridge.org/core/journals/journal-of-fluid-mechanics/article/explicit-formulas-for-forced-convection-in-a-shrouded-longitudinalfin-heat-sink-with-clearance/CF414BF3837E38CEFAA6D7A827271DC6) · [Pouryoussefi and Zhang, 2015, Figs. 4–5](https://www.jafmonline.net/article_1537_d1a69640d53a32a9fb13e93d1c8f3104.pdf)

## Materials, fabrication and metrology

- At 300 K and 101.3 kPa, rounded screening properties of dry air are density 1.177 kg/m³, viscosity 1.85 × 10⁻⁵ Pa s, heat capacity 1006 J/(kg K), and conductivity 0.0262 W/(m K), giving $Pr\approx0.71$. Density can be evaluated at the inlet as $\rho=p/(287.05T)$. If needed, the Sutherland fit uses 273.15 K, 1.716 × 10⁻⁵ Pa s and 110.4 K for reference temperature, reference viscosity and Sutherland constant. Use consistent temperature and air properties in any higher-accuracy comparison. [ISO 2533, full text](https://gso-sims-preview-doc-aws.s3-eu-west-1.amazonaws.com/iso-2533-1975-en.html) · [NASA Scientific Ballooning Handbook, §4.3 and Table AA-10](https://ntrs.nasa.gov/api/citations/20240004989/downloads/50th%20Anniversary%20Ed%20Scientific%20Ballooning%20Handbook.pdf) · [NIST Lemmon–Jacobsen abstract for transport equations](https://www.nist.gov/publications/viscosity-and-thermal-conductivity-equations-nitrogen-oxygen-argon-and-air)
- Manufacturers give typical room-temperature conductivity 201 W/(m K) for 6063-T6 extrusion and 167 W/(m K) for 6061-T6/T651 plate, both at 2700 kg/m³. A standard extrusion cut to length limits narrow-slot machining and keeps the core monolithic. Evaluate machined 6061 when a suitable profile or base thickness is unavailable. Check tool reach, slot-to-depth ratio, deburring, flatness, correct alloy/temper, fastening allowance and shroud seals. A bonded-fin fallback adds an uncertain fin-root contact. In the inspected Mouser listing an HH blower costs $15.34 for one unit with stock shown. The price excludes freight, tax, potential tariff, and guards. [Hydro, 6063 extrusion p. 2](https://www.hydro.com/globalassets/08-about-hydro/hydro-worldwide/germany/extrusion-germany/alloy-data-sheets/hydro-en-aw-6063.pdf) · [Kaiser Aluminum, 6061 plate p. 2](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1015/Kaiser_Aluminum_6061_Sheet_Coil_and_Plate.pdf) · [Boyd standard extrusion catalog](https://www.boydcorp.com/thermal/air-cooling/heat-sinks/aluminum-extrusion-profiles.html) · [Mouser listing, read 2026-11-26](https://www.mouser.com/en/ProductDetail/Delta-Electronics/BFB0512HH-F00?qs=%2FW4LtXOBxKtDPEV86Atw%252BQ%3D%3D)
- For electrical and temperature metrology, confirm installed probe repeatability and shared reference effects near the inlet and source conditions, then measure voltage at heater terminals and isolate heater current from fan current. Case mounting bias and exposed lead conduction can exceed instrument-only error. An existing calibrated anemometer traverse or a calibrated low-restriction flow element in a removable adapter can help constrain flow independently for V-14. Quantify fixture backpressure and reconnection repeatability. A pressure tap can support an operating-point bound when location, reference plane, cross-section and transmission are defined. At 10–100 Pa the equivalent water head is about 1–10 mm. The Sensirion SDP810-125Pa component quotes 3% of reading span accuracy plus 0.08 Pa zero accuracy under its stated conditions. Installed tubing, spatial gradients, range and zero checks still apply. Cutoff monitoring and the protected peak need their own transient observation plan. [AMCA 201-23, pressure definitions](https://www.amca.org/assets/resources/public/Standards%20for%20Member%20Download/amca-201-23.pdf) · [Sensirion SDP8xx digital, full datasheet §1.1](https://sensirion.com/en/media/documents/90500156/6167E43B/Sensirion_Differential_Pressure_Datasheet_SDP8xx_Digital.pdf)

## Disposition and access

A shrouded straight-fin exchanger and compact centrifugal blower are plausible pending installed flow, interface, bypass and cost confirmation. M2 can use the slab and developed duct verification references and add a prescribed-flow conjugate benchmark. M3 can then assess the shortlisted geometry's adapter jet, flow distribution and heat spreading. M4–M6 should establish metrology access, actual costs, materials and installed flow before acceptance. The present evidence supports retaining the baseline SYS and ENG-05 criteria.

Teertstra and both Delta full PDFs were available and the relevant plots and drawings were directly viewed. The cited Muzychka–Yovanovich, Miyoshi et al., Sparrow NACA, spreading/contact, AMCA, materials and sensor references were available in full and the relevant sections were read. The Kirk–Hodes and Pouryoussefi–Zhang full publications were available and relevant sections were read. NIST Lemmon–Jacobsen and ASTM D5470 were accessed as public abstract or scope pages. The original Sparrow–Baliga–Patankar 1978 paper was available as an author-institution abstract. Its details were taken from the accessible follow-up papers. [University of Minnesota record for Sparrow, Baliga and Patankar](https://experts.umn.edu/en/publications/forced-convection-heat-transfer-from-a-shrouded-fin-array-with-an/)
