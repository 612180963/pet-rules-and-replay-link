"""Contrast a historical checkpoint with independent corroborating records."""
from collections import Counter


def reconcile(history, observations, placements, expected_stage, stable_fields, historical_items):
    """Return a review-only snapshot or raise ValueError for contradictory evidence.

    Callers supply trusted source tags, ordered transitions, and normalized
    placement witnesses. The result carries no operational permission.
    """
    if type(expected_stage) is not int or expected_stage < 2:
        raise ValueError("invalid_checkpoint_stage")
    if tuple(history) != tuple((i, i + 1) for i in range(1, expected_stage)):
        raise ValueError("incomplete_transition_chain")
    if len(observations) != 2:
        raise ValueError("two_observations_required")
    left, right = observations
    if not left.get("source") or not right.get("source") or left["source"] == right["source"]:
        raise ValueError("independent_sources_required")
    stable_fields = tuple(stable_fields)
    if not stable_fields or any(left.get(field) is None or right.get(field) is None
           or type(left[field]) is not type(right[field]) or left[field] != right[field]
           for field in stable_fields):
        raise ValueError("observation_conflict")
    if left.get("stage") != expected_stage or right.get("stage") != expected_stage:
        raise ValueError("stage_conflict")
    capacity = len(historical_items)
    if (len(placements) != capacity
            or any(not item or not slot or not source for item, slot, source in placements)):
        raise ValueError("incomplete_placements")
    if len({slot for _, slot, _ in placements}) != capacity or (
        len({source for _, _, source in placements}) != capacity
    ):
        raise ValueError("duplicate_placement_evidence")
    item_counts = Counter(item for item, _, _ in placements)
    if item_counts != Counter(historical_items):
        raise ValueError("historical_items_conflict")
    return {
        "status": "review_only",
        "stage": expected_stage,
        "confirmed": {field: left[field] for field in stable_fields},
        "item_counts": dict(item_counts),
    }
