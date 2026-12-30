"""Associate incidents with exactly one offline replay record."""
from collections import defaultdict

IDENTITY = ("experiment", "strategy", "seed", "round")
METRICS = ("before", "after", "loss", "leaks")


def identity(row):
    key = tuple(row[field] for field in IDENTITY)
    if any(type(value) is not str or not value.strip() for value in key[:2]):
        raise ValueError("experiment and strategy must be nonempty strings")
    if type(key[2]) is not int or type(key[3]) is not int or key[3] < 1:
        raise ValueError("seed and positive round must be integers")
    return key


def metrics(row):
    values = tuple(row[field] for field in METRICS)
    if any(type(value) is not int for value in values):
        raise ValueError("all four metrics must be integers")
    return values


def link(incident, replay, *, first_round=1, last_round=12):
    key = identity(incident)
    expected = metrics(incident)
    if not first_round <= key[-1] <= last_round:
        return None, "outside_window"
    index = defaultdict(list)
    for row in replay:
        index[identity(row)].append(row)
    matches = index.get(key, ())
    if len(matches) > 1:
        return None, "ambiguous"
    if not matches:
        return None, "missing"
    row = matches[0]
    if metrics(row) != expected:
        return None, "metrics_mismatch"
    return row, None
