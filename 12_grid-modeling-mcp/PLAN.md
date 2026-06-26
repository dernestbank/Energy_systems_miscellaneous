---
title: "Grid Modeling MCP — Agentic Grid Analysis Interface"
type: detailed-project-plan
track: Energy Systems, Grid & Quantitative Energy
status: planned
created: 2026-08-26
updated: 2026-08-26
tags: [portfolio, evidence-building, career]
---
# Detailed Plan

## Outcome
Demonstrate: See SOURCE_SPEC.md for the role gap this project closes.

## Phase 0 — Scope and evidence contract
- [ ] Confirm the exact decision/question.
- [ ] Review SOURCE_SPEC.md and freeze a minimum credible scope.
- [ ] Populate references/SOURCES.md with source, date, license and intended use.
- [ ] Classify inputs as raw/public, synthetic, literature-derived, or calculated.
- [ ] Define units, conventions, assumptions and exclusions.
- [ ] Define validation criteria before implementation.
- [ ] Record important software/package versions.

## Phase 1 — Source-specific implementation
- [ ] expose validated PyPSA/pandapower/OpenDSS workflows through MCP only after the underlying engineering models are working. Candidate tools include power-flow execution, bus/line inspection, DER scenario changes, hosting-capacity runs, scenario comparison, capacity-expansion runs and energy-balance validation

## Phase 2 — Technical validation
- [ ] Execute project-specific validation: Define an independent benchmark, reconciliation, or test appropriate to the project.
- [ ] Add an independent calculation, benchmark, reference case, or reconciliation where possible.
- [ ] Add at least one negative/failure test where applicable.
- [ ] Check units, balances, constraints, or inventory completeness as appropriate.
- [ ] Re-run from clean inputs and verify reproducibility.
- [ ] Record uncertainty and limitations.

## Phase 3 — Recruiter-readable evidence
- [ ] Create one high-signal figure, dashboard, drawing, map, or artifact understandable in under 60 seconds.
- [ ] Write reports/technical-memo.md with problem, data, method, validation, result, limitation and recommendation.
- [ ] Export key artifacts to open formats where practical.
- [ ] Add concise results to README.md.
- [ ] Populate EVIDENCE.md with exact computed metrics only.

## Phase 4 — Interview and ATS packaging
- [ ] Write a 30-second explanation.
- [ ] Write a 2-minute technical explanation.
- [ ] Draft 2–3 resume bullets backed by exact artifacts.
- [ ] Record ATS keywords genuinely unlocked by implementation.
- [ ] Map likely interview questions to evidence.

## Phase 5 — GitHub/publication
- [ ] Remove secrets, private paths and restricted data.
- [ ] Verify setup from a clean environment.
- [ ] Run validation one final time.
- [ ] Verify links and visuals render correctly.
- [ ] Publish only after the evidence gate passes.
- [ ] Add final repo/demo link to EVIDENCE.md.

## Promotion gate
- [ ] Core scope implemented.
- [ ] Validation passed.
- [ ] Recruiter-readable artifact created.
- [ ] Technical memo completed.
- [ ] Evidence boundary preserved: the MCP must expose tested engineering capability; it must not substitute for learning or validating the underlying grid model.
- [ ] Resume-safe claims reviewed against actual outputs.
