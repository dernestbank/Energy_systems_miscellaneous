# Technical Memo — Renewable Interconnection Queue Screening

## Decision
Prioritize active renewable/storage interconnection requests for deeper development diligence using auditable queue signals; do **not** interpret the score as build probability, power-flow feasibility, deliverability, or an interconnection-cost estimate.

## Data
Primary input is Berkeley Lab/GridTracker **Queued Up 2026**, CC BY 4.0, covering U.S. transmission interconnection requests through end-2025. The immutable workbook is 15,571,236 bytes, SHA-256 `794582D3281C6A305E9615FCFEC3FAE9DC85BE2165216D33760B677E976A08B6`.

The project-level sheet contains 38,201 rows. Because `entity|q_id` is not unique (135 collision keys / 270 rows), the analysis preserves every source row and adds a deterministic Excel-row identifier. Sixteen negative MW component cells and missing component MW are preserved/flagged rather than silently corrected.

## Method
Active non-fossil renewable/storage requests are screened with five transparent components: interconnection-study maturity (35%), reported capacity (20%, log-scaled), proposed-online timing (20%), regional queue-pressure rank (15%), and source-field data quality (10%). The regional pressure metric is active clean-energy MW divided by historically operational clean-energy MW; it is a queue-load proxy, **not** a physical transmission-constraint model.

A separate logistic known-outcome experiment uses 2000–2016 requests for training and 2017–2020 for time-held-out testing. It is retained as negative evidence and excluded from the ranking because calibration underperformed a constant-rate baseline.

## Validated results
The raw active generation total is 1,312.020 GW, reconciling to Berkeley Lab's published 1,312 GW within 0.020 GW. Reported storage totals 552.750 GW versus the publication's ~749 GW because the public project-level workbook explicitly omits imputed storage MW where hybrid component MW is missing.

The raw sheet contains 8,513 active rows, 269 more than the workbook's published regional-summary total of 8,244; all 269 excess rows are in ERCOT (1,796 raw versus 1,527 summary). This discrepancy is retained as a source-definition issue, not “fixed.”

The screening population contains 7,598 active clean-energy rows representing 1,558.087 GW of reported capacity. The baseline score's median is 0.6953. In 5,000 random Dirichlet weight draws, 201 rows appear in the top decile at least 80% of the time, providing a robustness subset for deeper diligence.

The highest baseline-ranked rows include ISO-NE offshore-wind and battery requests and SPP wind/solar requests with executed IAs, near-term schedules, complete source fields, and favorable queue-pressure components. Rankings are examples of prioritization mechanics, not investment recommendations.

## Validation
`python -m pytest -q tests/test_queue_study.py` passes 9/9 checks. Tests cover source dimensions and duplicate-key handling, nonnegative analytical capacity fields, generation headline reconciliation, visibility of the storage-imputation gap, time-held-out outcome diagnostics, score bounds/order, 5-component weight robustness, schedule edge cases, and rejection of invalid weights.

The historical outcome experiment produced ROC AUC 0.6159 and Brier 0.1433 versus constant-rate Brier 0.1267; it is therefore not used as a ranking component. `figures/queue_research_summary.svg` also parses successfully as XML.

## Limitations and recommendation
No power-flow model, upgrade-cost estimate, transmission-line distance, load-center distance, land-control, permitting, financing, or congestion study is included. The source has state/county/POI text but no project coordinates; the geographic artifact is therefore a state-level queue-capacity map. Use the robust top-decile set only as a first-pass diligence queue, followed by ISO studies, transmission topology, deliverability, site control, permitting, commercial, and financing review.