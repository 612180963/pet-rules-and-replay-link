import unittest

from replay_link import link


class LinkTests(unittest.TestCase):
    event = dict(experiment="demo", strategy="alpha", seed=17, round=5,
                 before=20, after=18, loss=2, leaks=1)

    def test_exact(self):
        self.assertEqual(link(self.event, [self.event]), (self.event, None))

    def test_identity_changes(self):
        for field, other in [("experiment", "other"), ("strategy", "beta"),
                             ("seed", 18), ("round", 6)]:
            with self.subTest(field=field):
                self.assertEqual(link(self.event, [dict(self.event, **{field: other})]),
                                 (None, "missing"))

    def test_metrics_change_individually(self):
        for field in ("before", "after", "loss", "leaks"):
            with self.subTest(field=field):
                self.assertEqual(link(self.event, [dict(self.event, **{field: 99})]),
                                 (None, "metrics_mismatch"))

    def test_duplicate_identity_even_if_only_one_matches(self):
        self.assertEqual(link(self.event, [self.event, dict(self.event, leaks=99)]),
                         (None, "ambiguous"))

    def test_outside_window(self):
        event = dict(self.event, round=13)
        self.assertEqual(link(event, [event]), (None, "outside_window"))

    def test_malformed(self):
        with self.assertRaises(ValueError):
            link(dict(self.event, seed=True), [self.event])
        row = dict(self.event)
        del row["loss"]
        with self.assertRaises(KeyError):
            link(self.event, [row])


if __name__ == "__main__":
    unittest.main()
