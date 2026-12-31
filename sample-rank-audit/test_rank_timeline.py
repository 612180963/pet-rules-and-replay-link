from dataclasses import replace
import unittest

from rank_timeline import RankFrame, verify_timeline


class RankTimelineTests(unittest.TestCase):
    observations = [("A", "B", "C", "D", "D"), ("A", "B"), ("A", "C"), ()]
    intervals = [(10, 12), (12, 15), (15, 20), (20, 21)]
    frames = [
        RankFrame(1, 10, 12, (("A", 1, 1), ("B", 1, 1), ("C", 1, 1), ("D", 1, 1))),
        RankFrame(2, 12, 15, (("A", 1, 2), ("B", 1, 2), ("C", 3, 1), ("D", 3, 1))),
        RankFrame(3, 15, 20, (("A", 1, 3), ("B", 2, 2), ("C", 2, 2))),
        RankFrame(4, 20, 21, (("A", 1, 3), ("B", 2, 2), ("C", 2, 2))),
    ]

    def test_full_ties_and_empty_step(self):
        self.assertEqual(verify_timeline(self.observations, self.intervals, self.frames), [])
        self.assertEqual(verify_timeline([()], [(0, 1)], [RankFrame(1, 0, 1, ())]), [])

    def test_final_roster_hides_historical_leader(self):
        final_names = {row[0] for row in self.frames[-1].leaders}
        truncated = [replace(f, leaders=tuple(row for row in f.leaders if row[0] in final_names))
                     for f in self.frames]
        errors = verify_timeline(self.observations, self.intervals, truncated)
        self.assertEqual(errors, [
            "Step 1: leaderboard names, ranks or counts differ",
            "Step 2: leaderboard names, ranks or counts differ",
        ])

    def test_interval_count_rank_and_duplicate_row(self):
        for changes in ({"first": 11}, {"stop": 13}, {"leaders": (("A", 1, 99),)},
                        {"leaders": (("A", 3, 1),)}, {"leaders": self.frames[0].leaders * 2}):
            with self.subTest(changes=changes):
                frames = [replace(self.frames[0], **changes), *self.frames[1:]]
                self.assertTrue(verify_timeline(self.observations, self.intervals, frames))

    def test_missing_duplicate_and_extra_step(self):
        frames = [self.frames[0], self.frames[0], self.frames[2], self.frames[3],
                  RankFrame(5, 21, 22, ())]
        self.assertEqual(verify_timeline(self.observations, self.intervals, frames),
                         ["Duplicate step 1", "Unexpected step 5", "Missing step 2"])

    def test_rejects_invalid_expected_schedule(self):
        with self.assertRaises(ValueError):
            verify_timeline([(), ()], [(0, 1), (2, 3)], [])

