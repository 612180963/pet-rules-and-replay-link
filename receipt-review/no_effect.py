"""Determine whether an attempted transition has affirmative no-effect evidence."""
from math import isfinite


def finite(value):
    return type(value) is int or (type(value) is float and isfinite(value))


def proven_no_effect(attempt, rejection, observations, *, minimum_delay=8):
    """A timeout or a stable prior state alone cannot establish non-delivery."""
    keys = ("execution", "revision", "attempt", "target")
    sent_at = attempt.get("at")
    rejected_at = rejection.get("at")
    if (any(not attempt.get(key) for key in keys)
            or not finite(sent_at) or not finite(rejected_at)
            or not finite(minimum_delay) or minimum_delay < 0
            or rejected_at < sent_at
            or any(rejection.get(key) != attempt[key] for key in keys)
            or rejection.get("source") not in {"pre_queue_rejection", "authoritative_no_transition"}
            or rejection.get("final") is not True or rejection.get("pending") is not False):
        return False
    if len(observations) < 3:
        return False
    last = max(sent_at + minimum_delay, rejected_at)
    sources = set()
    for evidence in observations:
        at, source = evidence.get("at"), evidence.get("observation")
        if (not finite(at) or at <= last or not isinstance(source, str)
                or not source.strip() or source in sources
                or ("attempt" in evidence and evidence["attempt"] != attempt["attempt"])
                or any(evidence.get(key) != attempt[key] for key in ("execution", "revision", "target"))
                or not all(evidence.get(key) is True for key in ("prior_state", "target_visible", "continuity"))
                or evidence.get("pending") is not False or evidence.get("transition_seen") is not False):
            return False
        last = at
        sources.add(source)
    return True
