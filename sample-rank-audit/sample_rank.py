"""Count distinct subjects in an audited set of complete single-part samples."""

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable


@dataclass(frozen=True)
class Sample:
    record_id: str
    segment_id: str
    parts: int
    complete: bool
    duplicate: bool = False


@dataclass(frozen=True)
class Result:
    subject: str
    count: int | None
    rate: Fraction | None
    rank: int | None


def audit(samples: Iterable[Sample], observations: Iterable[tuple[str, str]],
          subjects: Iterable[str] = ()) -> tuple[int, list[Result]]:
    """Fold exact identities and reject conflicting eligible identity pairs.

    Observations must refer to the retained record ID. Known subjects supplied
    by the caller receive a true zero only when the denominator is nonzero.
    """
    retained: dict[str, str] = {}
    segments: dict[str, str] = {}
    for sample in samples:
        if (not sample.record_id or not sample.segment_id or sample.parts != 1
                or not sample.complete or sample.duplicate):
            continue
        old_segment = retained.get(sample.record_id)
        old_record = segments.get(sample.segment_id)
        if old_segment not in (None, sample.segment_id) or old_record not in (None, sample.record_id):
            raise ValueError("Ambiguous sample identity")
        retained[sample.record_id] = sample.segment_id
        segments[sample.segment_id] = sample.record_id

    denominator = len(retained)
    known = set(subjects)
    if denominator == 0:
        return 0, [Result(subject, None, None, None) for subject in sorted(known)]

    counts = Counter(subject for key, subject in set(observations)
                     if key in retained)
    ordered = sorted(known | counts.keys(), key=lambda subject: (-counts[subject], subject))
    results = []
    previous_count = None
    rank = 0
    for position, subject in enumerate(ordered, start=1):
        count = counts[subject]
        if count != previous_count:
            rank = position
            previous_count = count
        results.append(Result(subject, count, Fraction(count, denominator), rank if count else None))
    return denominator, results

