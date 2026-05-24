# Technical Memo — DER Hosting Capacity / Distribution Feeder Planning Case

## Purpose
Screen how much synthetic three-phase PV can be added at bus 675 of the public IEEE 13-node feeder before a frozen downstream-voltage or no-new/materially-worse thermal criterion fails, then compare reactive-power mitigation and representative storage/EV effects.

## Data and software
The feeder is the unedited IEEE 13-node OpenDSS reference case from DSS-Extensions `electricdss-tst`. Power flow uses OpenDSSDirect.py 0.9.4 / DSS-Python 0.15.7 in the project-local environment. DER locations, sizes, PF and screening thresholds are portfolio assumptions, not utility standards.

## Frozen screening criteria
- Downstream voltage: 0.95–1.05 pu; sourcebus, 650 and regulator bus rg60 excluded from the DER voltage gate because the untouched reference case has regulator behavior above 1.05 pu.
- Thermal: reference elements already above 100% are grandfathered, but a DER case may not worsen them by more than 1 percentage point. Elements initially at or below 100% may not exceed 100%.
- Hosting sweep resolution: 50 kW. Therefore reported hosting values are stepwise screening estimates, not exact continuous limits.

## Baseline
The untouched feeder converges. The all-bus voltage range is 0.96084–1.05605 pu; downstream load buses satisfy the frozen 0.95–1.05 pu band. The reference case contains pre-existing thermal exceedances, so ratings were not altered to manufacture a clean baseline.

## Hosting-capacity results
At unity PF, PV at bus 675 passes through **1,500 kW** and first fails at **1,550 kW** because downstream voltage reaches **1.05019 pu at bus 675**; thermal screening still passes at that point.

With PV absorbing reactive power at **PF = -0.95**, the screening estimate rises to **3,100 kW**. The **3,150 kW** case first fails thermally: Line.692675 reaches **100.62%** of its NormAmps reference rating while downstream voltage remains within band. This is a **107% increase** in the stepwise hosting estimate relative to unity PF for this synthetic placement and criterion set.

## Storage and EV probes
OpenDSS Storage syntax was verified on fresh solves using signed snapshot kW: negative kW charges and positive kW discharges. A 500 kW EV load at bus 680 and 500 kW BESS charging at bus 675 both increase source delivery as expected. Neither is a valid mitigation under the frozen thermal gate at that magnitude: each materially worsens the feeder's pre-existing Line.632670 overload. This negative result is retained rather than hidden.

## Validation
Final durable validation ran six tests successfully. Tests cover reference-feeder convergence/voltage, PV voltage direction, storage charge/discharge source-power direction, EV source-power direction, unity-PF threshold reproduction, and reactive-power hosting improvement. The final runner also verifies the 1.50/3.10 MW thresholds and parses the recruiter-facing SVG successfully.

## Limitations
This is snapshot hosting screening at one synthetic DER location. It does not represent time-series PV/load coincidence, protection, fault duty, harmonics, flicker, phase-specific DER allocation, regulator wear/control interactions, probabilistic customer adoption, detailed inverter Volt-VAR control, or a utility interconnection study. The reference feeder's native thermal exceedances make the no-new/materially-worse gate a documented portfolio convention rather than an external planning standard.

## Recommendation
Use the project as evidence of OpenDSS power-flow automation, constraint-based hosting-capacity screening, voltage/thermal diagnostics, DER element modeling and mitigation comparison. For production work, replace portfolio thresholds and placements with utility criteria, run QSTS/time-series scenarios, and add protection and operating-state studies.
