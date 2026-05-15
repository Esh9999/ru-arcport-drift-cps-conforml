# RU-ArcPort Drift-CPS

RU-ArcPort Drift-CPS is an educational Python prototype for synthetic event
stream simulation, OOD risk scoring, drift monitoring and adaptive decision
thresholding.

## Important note

The project uses a synthetic event stream. It does not use real camera,
sensor or infrastructure data. The goal is to demonstrate the logic of the
decision layer in a reproducible Python project.

## No external dependencies

This version uses only the Python standard library. It does not require
`numpy`, `pandas`, `scipy`, `scikit-learn` or `matplotlib`.

## What the project does

- generates a synthetic stream of events;
- calculates several OOD scores;
- combines scores into `risk_fusion`;
- monitors drift using PSI and KS statistics;
- adapts the decision threshold;
- saves CSV/JSON outputs;
- builds SVG charts for analysis.

## Project structure

```text
main.py              # Main entry point
simulate_stream.py   # Synthetic event stream generation
policy.py            # Decision policy and adaptive threshold logic
metrics.py           # Metric calculation
plots.py             # SVG plot generation
outputs/             # Generated CSV/JSON files
figures/             # Generated SVG plots
requirements.txt     # No external dependencies
pyproject.toml       # Ruff and Black settings
run_project.ps1      # PowerShell launch script
```

## Launch on Windows PowerShell

Open PowerShell in the project folder and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run_project.ps1
```

## Manual launch

```powershell
python main.py
```

## Generated results

After launch, the project creates:

```text
outputs/stream_events.csv
outputs/drift_monitor.csv
outputs/metrics_summary.csv
outputs/run_summary.json

figures/risk_fusion_threshold.svg
figures/drift_monitor.svg
figures/metrics_summary.svg
```

## Author

Fill in your full name and group before submitting.
