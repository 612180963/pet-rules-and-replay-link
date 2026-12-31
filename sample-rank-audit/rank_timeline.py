"""Verify step-by-step leaderboard metadata against observations and a schedule."""

from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass(frozen=True)
class RankFrame:
    step: int
    first: int
    stop: int
    leaders: tuple[tuple[str, int, int], ...]


def verify_timeline(
    observations: Sequence[Iterable[str]],
    intervals: Sequence[tuple[int, int]],
    frames: Sequence[RankFrame],
) -> list[str]:
    """Compare each one-based step against its expected half-open frame range.

    Leader triples are subject, competition rank, and cumulative count.
    Leader ordering within a frame is immaterial.
    """
    if len(observations) != len(intervals):
        raise ValueError("Every observation step needs an expected frame interval")
    previous_stop = None
    for first, stop in intervals:
        if first < 0 or stop <= first or (previous_stop is not None and first != previous_stop):
            raise ValueError("Expected frame intervals must be positive and contiguous")
        previous_stop = stop

    by_step: dict[int, RankFrame] = {}
    errors = []
    for frame in frames:
        if not 1 <= frame.step <= len(intervals):
            errors.append(f"Unexpected step {frame.step}")
        elif frame.step in by_step:
            errors.append(f"Duplicate step {frame.step}")
        else:
            by_step[frame.step] = frame

    counts: Counter[str] = Counter()
    for step, (names, interval) in enumerate(zip(observations, intervals), start=1):
        counts.update(set(names))
        frame = by_step.get(step)
        if frame is None:
            errors.append(f"Missing step {step}")
            continue
        if (frame.first, frame.stop) != interval:
            errors.append(f"Step {step}: frame interval differs")

        score_ranks = {}
        for position, count in enumerate(sorted(counts.values(), reverse=True), start=1):
            score_ranks.setdefault(count, position)
        expected = Counter((name, score_ranks[count], count)
                           for name, count in counts.items() if score_ranks[count] <= 3)
        actual = Counter(frame.leaders)
        if actual != expected:
            errors.append(f"Step {step}: leaderboard names, ranks or counts differ")
    return errors

