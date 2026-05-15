"""Metric calculation for OOD scoring methods."""

from __future__ import annotations

from simulate_stream import Event


def _rank_scores(scores: list[float]) -> list[float]:
    """Assign average ranks to scores while handling ties."""
    indexed_scores = sorted(enumerate(scores), key=lambda item: item[1])
    ranks = [0.0 for _ in scores]
    index = 0

    while index < len(indexed_scores):
        tie_end = index
        while (
            tie_end + 1 < len(indexed_scores)
            and indexed_scores[tie_end + 1][1] == indexed_scores[index][1]
        ):
            tie_end += 1

        average_rank = (index + tie_end + 2) / 2.0
        for tie_index in range(index, tie_end + 1):
            original_index = indexed_scores[tie_index][0]
            ranks[original_index] = average_rank

        index = tie_end + 1

    return ranks


def calculate_auroc(labels: list[int], scores: list[float]) -> float:
    """Calculate AUROC using the rank-sum formula."""
    positive_count = sum(labels)
    negative_count = len(labels) - positive_count

    if positive_count == 0 or negative_count == 0:
        return 0.0

    ranks = _rank_scores(scores)
    positive_rank_sum = sum(
        rank for rank, label in zip(ranks, labels) if label == 1
    )

    auc = (
        positive_rank_sum
        - positive_count * (positive_count + 1) / 2.0
    ) / (positive_count * negative_count)

    return auc


def calculate_fpr_at_tpr(
    labels: list[int],
    scores: list[float],
    target_tpr: float = 0.95,
) -> float:
    """Calculate FPR at the closest available target TPR value."""
    pairs = sorted(zip(scores, labels), key=lambda item: item[0], reverse=True)

    positives = max(sum(labels), 1)
    negatives = max(len(labels) - sum(labels), 1)
    true_positives = 0
    false_positives = 0

    best_fpr = 1.0
    best_gap = 1.0

    for _, label in pairs:
        if label == 1:
            true_positives += 1
        else:
            false_positives += 1

        tpr = true_positives / positives
        fpr = false_positives / negatives
        gap = abs(tpr - target_tpr)

        if gap < best_gap:
            best_gap = gap
            best_fpr = fpr

    return best_fpr


def calculate_metrics(events: list[Event]) -> list[dict[str, float | str]]:
    """Calculate AUROC and FPR@95TPR for all scoring methods."""
    labels = [int(event["is_ood"]) for event in events]
    methods = [
        "mahalanobis_score",
        "energy_score",
        "entropy_score",
        "inverse_max_probability",
        "risk_fusion",
    ]

    rows: list[dict[str, float | str]] = []
    for method in methods:
        scores = [float(event[method]) for event in events]
        rows.append(
            {
                "method": method,
                "auroc": round(calculate_auroc(labels, scores), 4),
                "fpr_at_95_tpr": round(
                    calculate_fpr_at_tpr(labels, scores),
                    4,
                ),
            }
        )

    return rows
