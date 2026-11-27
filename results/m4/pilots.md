# M4A pilot and interruption record

| Run | Observed disposition |
| --- | --- |
| m4-geometry-pilot-01 | Original supervisor retained the M2 20 GiB minimum, which blocked generation despite the explicit 16 GiB M4A exception. An isolated M4 supervisor now reuses the existing shared lock, resource conventions and process-group cleanup while preserving M2/M3 behavior. |
| m4-geometry-pilot-02 | CAD detected A02 duct/A11F cap overlap of 431.968 mm³. A sloped cap return clears the tapered duct. |
| m4-geometry-pilot-03 | Found fan washer pocket/cap fastener interference. Corrected pocket depth and cap side-hole span. |
| m4-geometry-pilot-04 / m4-full-pilot-01 | STEP solid bounds and per-part values passed. The aggregate volume comparison was affected by default loft integration. Adaptive per-solid OCP volume used in check and independently replayed. Isolated rear mesh fragments were removed. |
| m4-full-pilot-02 / axial first artifact | Assembly and mechanical drawings generated. Independent audit found lower terminal cap gap of 1.55 mm bare, pin and hardware concerns, and drawing layout. The original digital candidate is preserved under `.m2-work/m4-axial-first-artifact` with its original manifest. |
| m4-full-pilot-03 / m4-full-pilot-04 | Studied extended caps, then rotated heater across Y and restored original guard form. Rev A passing pilot had closed geometry and clear shroud/drawing layouts. Production adds explicit shortest-distance checks for the two boot proxies. |
| Electrical review before D-026 | In an early isolated-channel arrangement, one auxiliary hold weld could reapply heater power on cooldown. Corrected relay pin pairs and changed to two physical sensors in series for a common trip of both latches. Independent graph replay covers this topology. |
| Disk/usage resumption | The authorized 16 GiB minimum halted final regeneration when host space fell to 14.45 GiB. The director restored volume space and the resumed preflight observed approximately 17.41 GiB. No lower reserve, new software, cloud solver or physical work was authorized or used. The completed thermal sensitivity and passing CAD pilots were reused. |
| Publication pilots | Repositioned orthographic/callout fields and changed electrical drawings to actual NC series symbols and conditional optocoupler output. The accepted publication contains the exact priced semiconductor selection and nominal external bench layout. |
