"""Decision policy and drift-aware threshold adaptation."""

from __future__ import annotations

from dataclasses import dataclass
import math

from simulate_stream import Event


@dataclass(frozen=True)
class PolicyConfig:
    """Configuration for the adaptive decision policy."""

    alpha: float = 0.10
    window_size: int = 400
    psi_threshold: float = 0.25
    ks_threshold: float = 0.18
    ewma_weight: float = 0.35


def _quantile(values: list[float], probability: float) -> float:
    """Calculate a simple quantile value for a list of numbers."""
    if not values:
        raise ValueError("Cannot calculate quantile for an empty list.")

    sorted_values = sorted(values)
    position = (len(sorted_values) - 1) * probability
    lower_index = math.floor(position)
    upper_index = math.ceil(position)

    if lower_index == upper_index:
        return sorted_values[int(position)]

    lower_value = sorted_values[lower_index]
    upper_value = sorted_values[upper_index]
    fraction = position - lower_index
    return lower_value + (upper_value - lower_value) * fraction


def _build_histogram(values: list[float], edges: list[float]) -> list[int]:
    """Build histogram counts for selected bin edges."""
    counts = [0 for _ in range(len(edges) - 1)]

    for value in values:
        for index in range(len(edges) - 1):
            is_last_bin = index == len(edges) - 2
            left = edges[index]
            right = edges[index + 1]

            if left <= value < right or (is_last_bin and value <= right):
                counts[index] += 1
                break

    return counts


def calculate_psi(
    reference_values: list[float],
    current_values: list[float],
    bins: int = 10,
) -> float:
    """Calculate Population Stability Index for two distributions."""
    raw_edges = [
        _quantile(reference_values, index / bins)
        for index in range(bins + 1)
    ]
    edges = sorted(set(raw_edges))

    if len(edges) < 3:
        return 0.0

    reference_counts = _build_histogram(reference_values, edges)
    current_counts = _build_histogram(current_values, edges)

    reference_total = max(sum(reference_counts), 1)
    current_total = max(sum(current_counts), 1)
    epsilon = 1e-6

    psi = 0.0
    for reference_count, current_count in zip(reference_counts, current_counts):
        reference_share = max(reference_count / reference_total, epsilon)
        current_share = max(current_count / current_total, epsilon)
        psi += (current_share - reference_share) * math.log(
            current_share / reference_share
        )

    return psi


def calculate_ks(
    reference_values: list[float],
    current_values: list[float],
) -> float:
    """Calculate a two-sample Kolmogorov-Smirnov statistic."""
    reference_sorted = sorted(reference_values)
    current_sorted = sorted(current_values)
    all_values = sorted(set(reference_sorted + current_sorted))

    reference_index = 0
    current_index = 0
    max_distance = 0.0

    for value in all_values:
        while (
            reference_index < len(reference_sorted)
            and reference_sorted[reference_index] <= value
        ):
            reference_index += 1

        while (
            current_index < len(current_sorted)
            and current_sorted[current_index] <= value
        ):
            current_index += 1

        reference_cdf = reference_index / len(reference_sorted)
        current_cdf = current_index / len(current_sorted)
        max_distance = max(max_distance, abs(reference_cdf - current_cdf))

    return max_distance


def _extract_risk(events: list[Event]) -> list[float]:
    """Extract risk_fusion values from event dictionaries."""
    return [float(event["risk_fusion"]) for event in events]


def apply_policy(
    events: list[Event],
    config: PolicyConfig,
) -> tuple[list[Event], list[dict[str, float | int]], dict[str, float]]:
    """Apply adaptive decision policy to the event stream."""
    reference_events = events[: config.window_size]
    reference = _extract_risk(reference_events)
    theta = _quantile(reference, 1.0 - config.alpha)
    theta_initial = theta

    processed_events: list[Event] = []
    drift_monitor: list[dict[str, float | int]] = []

    for index, event in enumerate(events):
        if index >= config.window_size and index % config.window_size == 0:
            window_start = index - config.window_size
            window_end = index
            current = _extract_risk(events[window_start:window_end])

            psi = calculate_psi(reference, current)
            ks_value = calculate_ks(reference, current)
            drift_update = int(
                psi >= config.psi_threshold or ks_value >= config.ks_threshold
            )

            if drift_update:
                new_theta = _quantile(current, 1.0 - config.alpha)
                theta = (
                    config.ewma_weight * new_theta
                    + (1.0 - config.ewma_weight) * theta
                )

            drift_monitor.append(
                {
                    "window_start": window_start,
                    "window_end": window_end,
                    "psi": round(psi, 4),
                    "ks": round(ks_value, 4),
                    "drift_update": drift_update,
                    "theta_cp": round(theta, 4),
                }
            )

        risk = float(event["risk_fusion"])
        status = "UNKNOWN" if risk > theta else "ACCEPT"
        alarm_flag = int(status == "UNKNOWN" and risk > theta * 1.15)

        enriched_event = {
            **event,
            "theta_cp": round(theta, 4),
            "status": status,
            "alarm_flag": alarm_flag,
        }
        processed_events.append(enriched_event)

    unknown_count = sum(
        1 for event in processed_events if event["status"] == "UNKNOWN"
    )
    alarm_count = sum(int(event["alarm_flag"]) for event in processed_events)

    psi_max = max((float(row["psi"]) for row in drift_monitor), default=0.0)
    ks_max = max((float(row["ks"]) for row in drift_monitor), default=0.0)

    summary = {
        "frames_total": float(len(processed_events)),
        "alpha": float(config.alpha),
        "window_size": float(config.window_size),
        "theta_initial": round(theta_initial, 4),
        "theta_final": round(theta, 4),
        "unknown_share": round(unknown_count / len(processed_events), 4),
        "alarm_share": round(alarm_count / len(processed_events), 4),
        "psi_max": round(psi_max, 4),
        "ks_max": round(ks_max, 4),
    }

    return processed_events, drift_monitor, summary
