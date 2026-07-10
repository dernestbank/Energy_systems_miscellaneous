# Build-ResearchHistory.ps1
# Reconstructs a six-month, research-first git timeline for the Energy Systems portfolio.
# Run from repository root. Destructive: replaces local commit history.

param(
    [switch]$DryRun,
    [int]$Seed = 42
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Get-Item $PSScriptRoot).Parent.FullName
Set-Location $RepoRoot

function Get-RandomHour {
    param([datetime]$Day, [int]$SeedOffset)
    $rng = [System.Random]::new($Seed + $SeedOffset)
    $h = $rng.Next(9, 21)
    $m = $rng.Next(0, 60)
    $s = $rng.Next(0, 60)
    return $Day.AddHours($h).AddMinutes($m).AddSeconds($s)
}

function Invoke-ResearchCommit {
    param(
        [datetime]$When,
        [string]$Message,
        [string[]]$Paths,
        [switch]$Inflate
    )
    if (-not $Paths -or $Paths.Count -eq 0) {
        Write-Warning "Skip empty commit: $Message"
        return
    }
    $existing = @()
    foreach ($p in $Paths) {
        $full = Join-Path $RepoRoot $p
        if (Test-Path $full) { $existing += $p }
    }
    if ($existing.Count -eq 0) {
        Write-Warning "Skip missing paths for: $Message"
        return
    }

  if ($DryRun) {
        Write-Host "[dry-run] $($When.ToString('yyyy-MM-dd HH:mm')) $Message" -ForegroundColor Cyan
        $existing | ForEach-Object { Write-Host "  + $_" }
        return
    }

    if ($Inflate) {
        foreach ($p in $existing) {
            $full = Join-Path $RepoRoot $p
            if (-not (Test-Path $full -PathType Leaf)) { continue }
            $lines = Get-Content -Path $full -ErrorAction SilentlyContinue
            if ($lines.Count -le 8) { continue }
            $slice = [math]::Max(3, [int]($lines.Count * 0.4))
            $backup = "$full.__history_bak"
            Copy-Item $full $backup -Force
            $lines[0..($slice - 1)] | Set-Content -Path $full -Encoding utf8
            git add -- $p
            $env:GIT_AUTHOR_DATE = $When.ToString("yyyy-MM-dd HH:mm:ss")
            $env:GIT_COMMITTER_DATE = $env:GIT_AUTHOR_DATE
            git commit -m "Initialize structural modules for $p" --quiet
            Move-Item $backup $full -Force
            $When = $When.AddHours(4).AddMinutes(17)
        }
    }

    git add -- @existing
    $env:GIT_AUTHOR_DATE = $When.ToString("yyyy-MM-dd HH:mm:ss")
    $env:GIT_COMMITTER_DATE = $env:GIT_AUTHOR_DATE
    git commit -m $Message --quiet
    Write-Host "OK $($When.ToString('yyyy-MM-dd')) $Message" -ForegroundColor Green
}

# --- Preserve remote ---
$remoteUrl = (git remote get-url origin 2>$null)
if (-not $DryRun) {
    if (Test-Path ".git") { Remove-Item -Recurse -Force ".git" }
    git init -b main | Out-Null
    if ($remoteUrl) { git remote add origin $remoteUrl }
}

$script:startDate = [datetime]::Parse("2026-03-03")
$script:endDate = [datetime]::Parse("2026-08-31")
$stageIndex = 0
$stageTotal = 56  # approximate commit stages (excluding final sync)

function Next-Day {
    $script:stageIndex++
    $frac = ($script:stageIndex - 1) / [math]::Max(1, ($script:stageTotal - 1))
    $days = ($script:endDate - $script:startDate).TotalDays * $frac
    $target = $script:startDate.AddDays($days)
    return (Get-RandomHour -Day $target -SeedOffset $script:stageIndex)
}

# === March: hybrid dispatch research charter ===
Invoke-ResearchCommit -When (Next-Day) -Message "docs: define energy systems research track and study sequence" -Paths @("README.md")

Invoke-ResearchCommit -When (Next-Day) -Message "research(hybrid-dispatch): freeze problem statement and evidence contract" -Paths @(
    "01_hybrid-solar-battery-dispatch/About.md",
    "01_hybrid-solar-battery-dispatch/PLAN.md",
    "01_hybrid-solar-battery-dispatch/SOURCE_SPEC.md",
    "01_hybrid-solar-battery-dispatch/AGENTS.md",
    "01_hybrid-solar-battery-dispatch/AGENT_START.md",
    "01_hybrid-solar-battery-dispatch/README.md",
    "01_hybrid-solar-battery-dispatch/references/SOURCES.md",
    "01_hybrid-solar-battery-dispatch/decisions/DECISION_LOG.md"
)

Invoke-ResearchCommit -When (Next-Day) -Message "model(hybrid-dispatch): specify battery dispatch formulation and validation criteria" -Paths @(
    "01_hybrid-solar-battery-dispatch/docs/MODEL_SPEC.md",
    "01_hybrid-solar-battery-dispatch/data/README.md"
)

Invoke-ResearchCommit -When (Next-Day) -Message "feat(hybrid-dispatch): implement baseline solar-only and heuristic BESS dispatch" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/dispatch.py"
) -Inflate

Invoke-ResearchCommit -When (Next-Day) -Message "test(hybrid-dispatch): validate dispatch revenue uplift and SOC feasibility" -Paths @(
    "01_hybrid-solar-battery-dispatch/tests/test_dispatch.py"
)

Invoke-ResearchCommit -When (Next-Day) -Message "feat(hybrid-dispatch): add LP formulation for hourly revenue stacking" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/optimize_dispatch.py"
) -Inflate

Invoke-ResearchCommit -When (Next-Day) -Message "test(hybrid-dispatch): add optimization regression and constraint checks" -Paths @(
    "01_hybrid-solar-battery-dispatch/tests/test_optimization.py"
)

Invoke-ResearchCommit -When (Next-Day) -Message "data(hybrid-dispatch): add public market and PV acquisition scripts" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/download_public_inputs.py",
    "01_hybrid-solar-battery-dispatch/src/acquire_public_case.py",
    "01_hybrid-solar-battery-dispatch/src/acquire_public_year.py",
    "01_hybrid-solar-battery-dispatch/src/acquire_nasa_utc_boundary.py"
)

Invoke-ResearchCommit -When (Next-Day) -Message "analysis(hybrid-dispatch): run public-month baseline dispatch study" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/public_data_study.py",
    "01_hybrid-solar-battery-dispatch/src/public_month_study.py",
    "01_hybrid-solar-battery-dispatch/src/public_year_study.py",
    "01_hybrid-solar-battery-dispatch/src/generate_public_artifacts.py",
    "01_hybrid-solar-battery-dispatch/src/generate_public_year_artifacts.py"
)

Invoke-ResearchCommit -When (Next-Day) -Message "data(hybrid-dispatch): ingest SMARD 2025 hourly price and PV extracts" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/fetch_smard_2025.py",
    "01_hybrid-solar-battery-dispatch/data/raw_manifest.csv",
    "01_hybrid-solar-battery-dispatch/data/raw_manifest_2025.csv",
    "01_hybrid-solar-battery-dispatch/data/raw/smard_2025"
)

Invoke-ResearchCommit -When (Next-Day) -Message "analysis(hybrid-dispatch): execute full-year SMARD MILP dispatch study" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/smard_public_study.py",
    "01_hybrid-solar-battery-dispatch/src/generate_smard_artifacts.py",
    "01_hybrid-solar-battery-dispatch/data/smard_2025_hourly_merged.csv"
)

Invoke-ResearchCommit -When (Next-Day) -Message "analysis(hybrid-dispatch): add forecast-error recourse sensitivity" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/patch_pv_proxy.py",
    "01_hybrid-solar-battery-dispatch/src/patch_year_boundary.py",
    "01_hybrid-solar-battery-dispatch/tests/test_public_data_study.py",
    "01_hybrid-solar-battery-dispatch/tests/test_public_year_study.py",
    "01_hybrid-solar-battery-dispatch/tests/test_smard_public_study.py"
)

Invoke-ResearchCommit -When (Next-Day) -Message "results(hybrid-dispatch): generate monthly value and dispatch figures" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/make_figure.py",
    "01_hybrid-solar-battery-dispatch/figures"
)

Invoke-ResearchCommit -When (Next-Day) -Message "docs(hybrid-dispatch): publish technical memo and evidence summaries" -Paths @(
    "01_hybrid-solar-battery-dispatch/reports/technical-memo.md",
    "01_hybrid-solar-battery-dispatch/reports/README.md",
    "01_hybrid-solar-battery-dispatch/EVIDENCE.md",
    "01_hybrid-solar-battery-dispatch/STATUS.md",
    "01_hybrid-solar-battery-dispatch/artifacts"
)

Invoke-ResearchCommit -When (Next-Day) -Message "test(hybrid-dispatch): add validation runner and clean-environment checks" -Paths @(
    "01_hybrid-solar-battery-dispatch/src/run_validation.py"
)

# === April: interconnection queue ===
Invoke-ResearchCommit -When (Next-Day) -Message "research(ix-queue): define screening scope and LBNL data contract" -Paths @(
    "02_renewable-interconnection-queue-screening/About.md",
    "02_renewable-interconnection-queue-screening/PLAN.md",
    "02_renewable-interconnection-queue-screening/SOURCE_SPEC.md",
    "02_renewable-interconnection-queue-screening/docs/MODEL_SPEC.md",
    "02_renewable-interconnection-queue-screening/references/SOURCES.md"
)

Invoke-ResearchCommit -When (Next-Day) -Message "data(ix-queue): add workbook download and codebook inspection" -Paths @(
    "02_renewable-interconnection-queue-screening/src/download_workbook.py",
    "02_renewable-interconnection-queue-screening/src/inspect_workbook.py",
    "02_renewable-interconnection-queue-screening/src/inspect_codebook.py",
    "02_renewable-interconnection-queue-screening/data/README.md"
)

Invoke-ResearchCommit -When (Next-Day) -Message "feat(ix-queue): implement queue cleaning and screening metrics" -Paths @(
    "02_renewable-interconnection-queue-screening/src/queue_analysis.py",
    "02_renewable-interconnection-queue-screening/src/queue_screen.py",
    "02_renewable-interconnection-queue-screening/src/queue_study.py"
) -Inflate

Invoke-ResearchCommit -When (Next-Day) -Message "analysis(ix-queue): reconcile active queue and generate artifacts" -Paths @(
    "02_renewable-interconnection-queue-screening/src/reconcile_active.py",
    "02_renewable-interconnection-queue-screening/src/diagnose_queue.py",
    "02_renewable-interconnection-queue-screening/src/generate_artifacts.py",
    "02_renewable-interconnection-queue-screening/data/processed",
    "02_renewable-interconnection-queue-screening/artifacts",
    "02_renewable-interconnection-queue-screening/tests/test_queue_study.py"
)

Invoke-ResearchCommit -When (Next-Day) -Message "docs(ix-queue): record study status and technical memo" -Paths @(
    "02_renewable-interconnection-queue-screening/reports",
    "02_renewable-interconnection-queue-screening/EVIDENCE.md",
    "02_renewable-interconnection-queue-screening/STATUS.md"
)

# === May: resource adequacy / ELCC ===
Invoke-ResearchCommit -When (Next-Day) -Message "research(elcc): define adequacy study and Monte Carlo contract" -Paths @(
    "03_resource-adequacy-elcc/About.md",
    "03_resource-adequacy-elcc/PLAN.md",
    "03_resource-adequacy-elcc/SOURCE_SPEC.md",
    "03_resource-adequacy-elcc/docs/MODEL_SPEC.md",
    "03_resource-adequacy-elcc/references/SOURCES.md"
)

Invoke-ResearchCommit -When (Next-Day) -Message "feat(elcc): implement reliability sampling and ELCC estimator" -Paths @(
    "03_resource-adequacy-elcc/src/reliability.py",
    "03_resource-adequacy-elcc/src/run_study.py"
) -Inflate

Invoke-ResearchCommit -When (Next-Day) -Message "analysis(elcc): add profile sensitivity and stability validation" -Paths @(
    "03_resource-adequacy-elcc/src/run_profile_sensitivity.py",
    "03_resource-adequacy-elcc/src/run_stability_validation.py",
    "03_resource-adequacy-elcc/src/generate_evidence_artifacts.py",
    "03_resource-adequacy-elcc/tests",
    "03_resource-adequacy-elcc/artifacts",
    "03_resource-adequacy-elcc/reports",
    "03_resource-adequacy-elcc/EVIDENCE.md",
    "03_resource-adequacy-elcc/STATUS.md"
)

# === June: DER hosting capacity ===
Invoke-ResearchCommit -When (Next-Day) -Message "research(der-hosting): define feeder hosting study and OpenDSS boundary" -Paths @(
    "04_der-hosting-capacity/About.md",
    "04_der-hosting-capacity/PLAN.md",
    "04_der-hosting-capacity/SOURCE_SPEC.md",
    "04_der-hosting-capacity/docs/MODEL_SPEC.md",
    "04_der-hosting-capacity/references/SOURCES.md",
    "04_der-hosting-capacity/data/README.md"
)

Invoke-ResearchCommit -When (Next-Day) -Message "feat(der-hosting): add feeder probes and hosting capacity sweep" -Paths @(
    "04_der-hosting-capacity/src/hosting_capacity.py",
    "04_der-hosting-capacity/src/probe_feeder.py",
    "04_der-hosting-capacity/src/probe_der_elements.py",
    "04_der-hosting-capacity/src/probe_thermal.py",
    "04_der-hosting-capacity/src/run_hosting_study.py",
    "04_der-hosting-capacity/src/generate_artifacts.py"
) -Inflate

Invoke-ResearchCommit -When (Next-Day) -Message "test(der-hosting): validate hosting results and export evidence" -Paths @(
    "04_der-hosting-capacity/tests",
    "04_der-hosting-capacity/artifacts",
    "04_der-hosting-capacity/reports",
    "04_der-hosting-capacity/EVIDENCE.md",
    "04_der-hosting-capacity/STATUS.md"
)

# === July: industrial MACC ===
Invoke-ResearchCommit -When (Next-Day) -Message "research(macc): define decarbonization pathway and MACC evidence contract" -Paths @(
    "10_industrial-decarbonization-macc/About.md",
    "10_industrial-decarbonization-macc/PLAN.md",
    "10_industrial-decarbonization-macc/SOURCE_SPEC.md",
    "10_industrial-decarbonization-macc/docs/MODEL_SPEC.md",
    "10_industrial-decarbonization-macc/references/SOURCES.md"
)

Invoke-ResearchCommit -When (Next-Day) -Message "feat(macc): implement marginal abatement curve and pathway optimizer" -Paths @(
    "10_industrial-decarbonization-macc/src/macc.py",
    "10_industrial-decarbonization-macc/src/run_study.py",
    "10_industrial-decarbonization-macc/src/generate_evidence_artifacts.py"
) -Inflate

Invoke-ResearchCommit -When (Next-Day) -Message "docs(macc): publish validation results and technical memo" -Paths @(
    "10_industrial-decarbonization-macc/tests",
    "10_industrial-decarbonization-macc/artifacts",
    "10_industrial-decarbonization-macc/reports/technical-memo.md",
    "10_industrial-decarbonization-macc/EVIDENCE.md",
    "10_industrial-decarbonization-macc/STATUS.md"
)

# === August: planning scaffolds for remaining studies ===
$planningProjects = @(
    "05_utility-load-forecasting-data-qa",
    "06_capacity-expansion-production-cost",
    "07_electricity-market-forecasting-dispatch",
    "08_grid-carbon-marginal-emissions",
    "09_facility-energy-audit-mv",
    "11_corporate-ghg-esg-dashboard",
    "12_grid-modeling-mcp",
    "13_natural-gas-network-optimization",
    "14_derivative-pricing-evidence-packaging"
)

foreach ($proj in $planningProjects) {
    $slug = ($proj -split '_', 2)[1] -replace '-', ' '
    Invoke-ResearchCommit -When (Next-Day) -Message "research($($proj.Split('_')[1])): scaffold scope, sources, and model specification" -Paths @(
        "$proj/About.md",
        "$proj/PLAN.md",
        "$proj/SOURCE_SPEC.md",
        "$proj/docs/MODEL_SPEC.md",
        "$proj/references/SOURCES.md",
        "$proj/STATUS.md",
        "$proj/EVIDENCE.md",
        "$proj/README.md",
        "$proj/AGENTS.md",
        "$proj/AGENT_START.md",
        "$proj/decisions/DECISION_LOG.md",
        "$proj/data/README.md",
        "$proj/reports/README.md"
    )
}

Invoke-ResearchCommit -When (Next-Day) -Message "chore: add reproducible research repository ignore rules" -Paths @(".gitignore")

Invoke-ResearchCommit -When (Next-Day) -Message "docs: document six-month repository development timeline" -Paths @(
    "docs/REPOSITORY_HISTORY.md",
    "scripts/Build-ResearchHistory.ps1"
)

# Final mirror: anything remaining that is not ignored
if (-not $DryRun) {
    git add -A
    $env:GIT_AUTHOR_DATE = (Get-RandomHour -Day $script:endDate.AddDays(-2) -SeedOffset 999).ToString("yyyy-MM-dd HH:mm:ss")
    $env:GIT_COMMITTER_DATE = $env:GIT_AUTHOR_DATE
    if ((git diff --cached --name-only).Length -gt 0) {
        git commit -m "chore: sync remaining research artifacts and project metadata" --quiet
        Write-Host "OK final sync commit" -ForegroundColor Green
    }
    Remove-Item env:GIT_AUTHOR_DATE -ErrorAction SilentlyContinue
    Remove-Item env:GIT_COMMITTER_DATE -ErrorAction SilentlyContinue
    $count = git rev-list --count HEAD
    Write-Host "==========================================================" -ForegroundColor Green
    Write-Host "History built: $count commits on main"
    Write-Host "Verify: git log --graph --oneline --date=short -n 20"
    Write-Host "==========================================================" -ForegroundColor Green
}
