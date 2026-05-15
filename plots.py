"""SVG plot generation for RU-ArcPort Drift-CPS."""

from __future__ import annotations

from pathlib import Path

from simulate_stream import Event


def _scale(
    value: float,
    source_min: float,
    source_max: float,
    target_min: float,
    target_max: float,
) -> float:
    """Scale a value from one interval to another."""
    if source_max == source_min:
        return target_min

    ratio = (value - source_min) / (source_max - source_min)
    return target_min + ratio * (target_max - target_min)


def _polyline(points: list[tuple[float, float]], stroke: str) -> str:
    """Build an SVG polyline element."""
    points_text = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return (
        f'<polyline points="{points_text}" fill="none" '
        f'stroke="{stroke}" stroke-width="2"/>'
    )


def _write_svg(path: Path, title: str, body: str) -> None:
    """Write a complete SVG file."""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="520">
    <rect width="100%" height="100%" fill="white"/>
    <text x="40" y="40" font-family="Arial" font-size="24">{title}</text>
    <line x1="70" y1="460" x2="1040" y2="460" stroke="black"/>
    <line x1="70" y1="70" x2="70" y2="460" stroke="black"/>
    {body}
</svg>
'''
    path.write_text(svg, encoding="utf-8")


def plot_risk_and_threshold(events: list[Event], figures_dir: Path) -> None:
    """Plot risk_fusion and theta_cp as an SVG chart."""
    max_frame = max(int(event["frame"]) for event in events)
    risks = [float(event["risk_fusion"]) for event in events]
    thresholds = [float(event["theta_cp"]) for event in events]

    step = max(1, len(events) // 900)
    risk_points: list[tuple[float, float]] = []
    threshold_points: list[tuple[float, float]] = []

    for event in events[::step]:
        frame = int(event["frame"])
        x = _scale(frame, 0, max_frame, 70, 1040)
        risk_y = _scale(float(event["risk_fusion"]), 0, 1, 460, 80)
        theta_y = _scale(float(event["theta_cp"]), 0, 1, 460, 80)
        risk_points.append((x, risk_y))
        threshold_points.append((x, theta_y))

    body = "\n".join(
        [
            _polyline(risk_points, "#3b6ea8"),
            _polyline(threshold_points, "#d1495b"),
            '<text x="80" y="500" font-family="Arial" font-size="16">Frame</text>',
            '<text x="15" y="90" font-family="Arial" font-size="16">Score</text>',
            (
                '<text x="820" y="95" font-family="Arial" font-size="16" '
                'fill="#3b6ea8">risk_fusion</text>'
            ),
            (
                '<text x="820" y="120" font-family="Arial" font-size="16" '
                'fill="#d1495b">theta_cp</text>'
            ),
            (
                f'<text x="80" y="485" font-family="Arial" font-size="14">'
                f'max risk: {max(risks):.3f}</text>'
            ),
            (
                f'<text x="240" y="485" font-family="Arial" font-size="14">'
                f'final theta: {thresholds[-1]:.3f}</text>'
            ),
        ]
    )
    _write_svg(
        figures_dir / "risk_fusion_threshold.svg",
        "Risk fusion and adaptive threshold",
        body,
    )


def plot_drift_monitor(
    drift_monitor: list[dict[str, float | int]],
    figures_dir: Path,
) -> None:
    """Plot PSI and KS as an SVG chart."""
    if not drift_monitor:
        _write_svg(figures_dir / "drift_monitor.svg", "Drift monitoring", "")
        return

    max_window = max(int(row["window_end"]) for row in drift_monitor)
    max_value = max(
        max(float(row["psi"]) for row in drift_monitor),
        max(float(row["ks"]) for row in drift_monitor),
        0.1,
    )

    psi_points: list[tuple[float, float]] = []
    ks_points: list[tuple[float, float]] = []

    for row in drift_monitor:
        x = _scale(int(row["window_end"]), 0, max_window, 70, 1040)
        psi_y = _scale(float(row["psi"]), 0, max_value, 460, 80)
        ks_y = _scale(float(row["ks"]), 0, max_value, 460, 80)
        psi_points.append((x, psi_y))
        ks_points.append((x, ks_y))

    body = "\n".join(
        [
            _polyline(psi_points, "#4f772d"),
            _polyline(ks_points, "#7b2cbf"),
            (
                '<text x="80" y="500" font-family="Arial" font-size="16">'
                'Window end frame</text>'
            ),
            '<text x="15" y="90" font-family="Arial" font-size="16">Value</text>',
            (
                '<text x="820" y="95" font-family="Arial" font-size="16" '
                'fill="#4f772d">PSI</text>'
            ),
            (
                '<text x="820" y="120" font-family="Arial" font-size="16" '
                'fill="#7b2cbf">KS</text>'
            ),
        ]
    )
    _write_svg(figures_dir / "drift_monitor.svg", "Drift monitoring statistics", body)


def plot_metrics(
    metrics_summary: list[dict[str, float | str]],
    figures_dir: Path,
) -> None:
    """Plot AUROC values as an SVG bar chart."""
    bar_width = 120
    gap = 55
    max_height = 340

    parts = []
    for index, row in enumerate(metrics_summary):
        x = 110 + index * (bar_width + gap)
        auroc = float(row["auroc"])
        height = auroc * max_height
        y = 460 - height

        parts.append(
            f'<rect x="{x}" y="{y:.2f}" width="{bar_width}" '
            f'height="{height:.2f}" fill="#3b6ea8"/>'
        )
        parts.append(
            f'<text x="{x}" y="485" font-family="Arial" '
            f'font-size="12" transform="rotate(20 {x},485)">'
            f'{row["method"]}</text>'
        )
        parts.append(
            f'<text x="{x + 35}" y="{y - 8:.2f}" '
            f'font-family="Arial" font-size="14">{auroc:.3f}</text>'
        )

    body = "\n".join(parts)
    _write_svg(figures_dir / "metrics_summary.svg", "AUROC by OOD scoring method", body)


def build_all_plots(
    events: list[Event],
    drift_monitor: list[dict[str, float | int]],
    metrics_summary: list[dict[str, float | str]],
    figures_dir: Path,
) -> None:
    """Build all project SVG plots."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    plot_risk_and_threshold(events, figures_dir)
    plot_drift_monitor(drift_monitor, figures_dir)
    plot_metrics(metrics_summary, figures_dir)
