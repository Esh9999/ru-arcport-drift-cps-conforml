"""Synthetic stream generation for RU-ArcPort Drift-CPS."""

from __future__ import annotations

from dataclasses import dataclass
import random


@dataclass(frozen=True)
class StreamConfig:
    """Configuration for synthetic event stream generation."""

    frames_total: int = 12_000
    random_seed: int = 42


Event = dict[str, int | float | str]


def _phase_for_frame(frame: int, frames_total: int) -> str:
    """Return the environment phase for the current frame."""
    first_border = int(frames_total * 0.40)
    second_border = int(frames_total * 0.70)

    if frame < first_border:
        return "nominal"
    if frame < second_border:
        return "snow_drift"
    return "fog_night"


def _domain_for_phase(phase: str) -> str:
    """Map the stream phase to a readable domain name."""
    domains = {
        "nominal": "clear_day",
        "snow_drift": "snow_background",
        "fog_night": "low_visibility",
    }
    return domains[phase]


def _quality_for_phase(phase: str, rng: random.Random) -> float:
    """Generate observation quality depending on the current phase."""
    if phase == "nominal":
        value = rng.gauss(0.86, 0.06)
    elif phase == "snow_drift":
        value = rng.gauss(0.62, 0.09)
    else:
        value = rng.gauss(0.48, 0.10)

    return min(max(value, 0.05), 1.0)


def _ood_probability_for_phase(phase: str) -> float:
    """Return OOD event probability for each stream phase."""
    if phase == "nominal":
        return 0.07
    if phase == "snow_drift":
        return 0.18
    return 0.25


def _clip(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    """Clip a numeric value to the selected interval."""
    return min(max(value, lower), upper)


def _generate_scores(
    is_ood: int,
    quality: float,
    phase: str,
    rng: random.Random,
) -> dict[str, float]:
    """Generate synthetic OOD scores.

    The generated values are not real measurements. They imitate how a
    decision layer may behave under nominal and degraded conditions.
    """
    drift_shift = {
        "nominal": 0.00,
        "snow_drift": 0.18,
        "fog_night": 0.28,
    }[phase]

    label_shift = 0.42 if is_ood else 0.00
    quality_penalty = max(0.0, 1.0 - quality) * 0.35
    base = drift_shift + label_shift + quality_penalty

    scores = {
        "mahalanobis_score": rng.gauss(0.20 + base, 0.08),
        "energy_score": rng.gauss(0.18 + base * 0.90, 0.07),
        "entropy_score": rng.gauss(0.15 + base * 0.75, 0.06),
        "inverse_max_probability": rng.gauss(0.12 + base * 0.65, 0.05),
    }

    return {key: _clip(value) for key, value in scores.items()}


def _calculate_risk_fusion(scores: dict[str, float], quality: float) -> float:
    """Combine partial OOD scores into one final risk score."""
    risk = (
        0.32 * scores["mahalanobis_score"]
        + 0.28 * scores["energy_score"]
        + 0.20 * scores["entropy_score"]
        + 0.20 * scores["inverse_max_probability"]
    )
    quality_penalty = max(0.0, 1.0 - quality) * 0.25
    return _clip(risk + quality_penalty)


def generate_stream(config: StreamConfig) -> list[Event]:
    """Generate a synthetic event stream for the experiment."""
    rng = random.Random(config.random_seed)
    events: list[Event] = []

    for frame in range(config.frames_total):
        phase = _phase_for_frame(frame, config.frames_total)
        domain = _domain_for_phase(phase)
        quality = _quality_for_phase(phase, rng)
        ood_probability = _ood_probability_for_phase(phase)
        is_ood = int(rng.random() < ood_probability)

        scores = _generate_scores(is_ood, quality, phase, rng)
        risk_fusion = _calculate_risk_fusion(scores, quality)

        events.append(
            {
                "frame": frame,
                "time_s": round(frame / 25.0, 2),
                "phase": phase,
                "domain": domain,
                "quality": round(quality, 4),
                "is_ood": is_ood,
                **{key: round(value, 4) for key, value in scores.items()},
                "risk_fusion": round(risk_fusion, 4),
            }
        )

    return events
