from fractions import Fraction
import unittest

from sample_rank import Result, Sample, audit


class SampleRankTests(unittest.TestCase):
    def test_unknown_is_not_zero(self):
        self.assertEqual(audit([], [("x", "A")], ["A"]),
                         (0, [Result("A", None, None, None)]))

    def test_complete_empty_sample_proves_zero(self):
        self.assertEqual(audit([Sample("x", "1", 1, True)], [], ["A"]),
                         (1, [Result("A", 0, Fraction(0), None)]))

    def test_filtering_and_dual_key_deduplication(self):
        samples = [
            Sample("a", "1", 1, True),
            Sample("a", "1", 1, True),
            Sample("c", "3", 2, True),
            Sample("d", "4", 1, False),
            Sample("e", "5", 1, True, True),
            Sample("f", "", 1, True),
        ]
        observed = [(key, key) for key in "abcdef"] + [("a", "a")]
        self.assertEqual(audit(samples, observed), (1, [Result("a", 1, Fraction(1), 1)]))

    def test_conflicting_record_or_segment_is_rejected(self):
        first = Sample("a", "1", 1, True)
        for conflict in (Sample("a", "2", 1, True), Sample("b", "1", 1, True)):
            for rows in ([first, conflict], [conflict, first]):
                with self.assertRaisesRegex(ValueError, "Ambiguous"):
                    audit(rows, [])

    def test_competition_rank_and_exact_rates(self):
        samples = [Sample(key, key, 1, True) for key in ("x", "y", "z")]
        observations = [("x", "A"), ("y", "A"), ("x", "B"),
                        ("y", "B"), ("z", "C"), ("z", "C")]
        self.assertEqual(audit(samples, reversed(observations), ["D"]), (3, [
            Result("A", 2, Fraction(2, 3), 1),
            Result("B", 2, Fraction(2, 3), 1),
            Result("C", 1, Fraction(1, 3), 3),
            Result("D", 0, Fraction(0), None),
        ]))

    def test_rejected_early_row_does_not_reserve_ids(self):
        samples = [Sample("x", "1", 1, False), Sample("x", "1", 1, True)]
        self.assertEqual(audit(samples, [("x", "A")]),
                         (1, [Result("A", 1, Fraction(1), 1)]))

