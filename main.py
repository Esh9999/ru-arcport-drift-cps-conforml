"""Main entry point for RU-ArcPort Drift-CPS."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from metrics import calculate_metrics
from plots import build_all_plots
from policy import PolicyConfig, apply_policy
from simulate_stream import Event, StreamConfig, generate_stream


def save_csv(rows: list[dict[str, Any]], output_path: Path) -> None:
    """Save a list of dictionaries to a CSV file."""
    if not rows:
        output_path.write_text("", encoding="utf-8")
        return

    with output_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def save_summary(summary: dict[str, float], output_path: Path) -> None:
    """Save experiment summary as JSON."""
    output_path.write_text(
        json.dumps(summary, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )


def run_experiment() -> None:
    """Run the full synthetic experiment pipeline."""
    project_dir = Path(__file__).resolve().parent
    outputs_dir = project_dir / "outputs"
    figures_dir = project_dir / "figures"

    outputs_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    stream_config = StreamConfig(frames_total=12_000, random_seed=42)
    policy_config = PolicyConfig(alpha=0.10, window_size=400)

    raw_events: list[Event] = generate_stream(stream_config)
    events, drift_monitor, summary = apply_policy(raw_events, policy_config)
    metrics_summary = calculate_metrics(events)

    save_csv(events, outputs_dir / "stream_events.csv")
    save_csv(drift_monitor, outputs_dir / "drift_monitor.csv")
    save_csv(metrics_summary, outputs_dir / "metrics_summary.csv")
    save_summary(summary, outputs_dir / "run_summary.json")

    build_all_plots(events, drift_monitor, metrics_summary, figures_dir)

    print("Experiment completed successfully.")
    print(f"Generated outputs: {outputs_dir}")
    print(f"Generated figures: {figures_dir}")


if __name__ == "__main__":
    run_experiment()
