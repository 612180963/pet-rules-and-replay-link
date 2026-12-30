"""Review normalized, trusted offline records after a stopped workflow."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    kind: str
    operation: str = ""
    observation: str = ""
    execution: str = ""
    phase: str = ""


@dataclass(frozen=True)
class Review:
    accepted: bool
    reason: str
    do_not_repeat: tuple[str, ...]


def review(entries, expected_operations, phases, execution):
    """Check an exact dispatch/receipt sequence, its approvals, and final checkpoint.

    phases maps each operation to its receipt phase. A local validator must
    normalize approvals and stop checkpoints before calling this function.
    """
    entries = tuple(entries)
    expected_operations = tuple(expected_operations)
    possibly_sent = tuple(dict.fromkeys(
        e.operation for e in entries if e.kind in {"dispatch", "receipt"} and e.operation
    ))

    def result(reason, accepted=False):
        return Review(accepted, reason, possibly_sent)

    if not expected_operations or len(set(expected_operations)) != len(expected_operations):
        return result("invalid_expected_sequence")
    if any(e.kind not in {"approved", "dispatch", "receipt", "stopped"} for e in entries):
        return result("unknown_record")
    if not entries or entries[-1].kind != "stopped":
        return result("missing_stop_checkpoint")
    if any(e.kind == "stopped" for e in entries[:-1]):
        return result("multiple_stop_checkpoints")
    activity = [(i, item) for i, item in enumerate(entries) if item.kind in {"dispatch", "receipt"}]
    shape = [(item.kind, item.operation) for _, item in activity]
    expected_shape = [(kind, op) for op in expected_operations for kind in ("dispatch", "receipt")]
    if shape != expected_shape:
        return result("unpaired_or_unexpected_activity")

    prior_receipt = -1
    for (index, attempt), (received, receipt) in zip(activity[::2], activity[1::2]):
        if not receipt.execution or not receipt.observation:
            return result("missing_receipt_anchor")
        if (attempt.execution, attempt.observation, attempt.phase) != (
            receipt.execution, receipt.observation, receipt.phase
        ) or not receipt.phase or receipt.phase != phases.get(receipt.operation):
            return result("receipt_mismatch")
        if receipt.execution != execution:
            return result("execution_changed")
        matches = [
            (i, approval) for i, approval in enumerate(entries[:index])
            if approval.kind == "approved" and approval.observation == receipt.observation
        ]
        if len(matches) != 1:
            return result("approval_missing_or_ambiguous")
        approval_index, approval = matches[0]
        if approval_index <= prior_receipt or approval.operation != receipt.operation:
            return result("approval_mismatch")
        if (approval.execution and approval.execution != execution) or (
            approval.phase and approval.phase != receipt.phase
        ):
            return result("approval_mismatch")
        prior_receipt = received

    stop, last = entries[-1], activity[-1][1]
    if not stop.observation or any(e.observation == stop.observation for e in entries[:-1]) or (
        stop.execution, stop.phase
    ) != (execution, last.phase):
        return result("checkpoint_mismatch")
    return result("observation_only", accepted=True)
