from unittest import TestCase
from receipt_review import Entry, review
from checkpoint_evidence import reconcile


class Contradictions(TestCase):
    def test_conflicting_approval_or_unknown_entry(self):
        chain = [Entry("dispatch", "save", "a", "one", "pending"),
                 Entry("receipt", "save", "a", "one", "pending"),
                 Entry("stopped", observation="b", execution="one", phase="pending")]
        for extra in [[Entry("approved", "save", "a", "two")],
                      [Entry("approved", "save", "a"), Entry("unrecognized")]]:
            result = review(iter(extra + chain), ["save"], {"save":"pending"}, "one")
            self.assertFalse(result.accepted)
            self.assertEqual(result.do_not_repeat, ("save",))

    def test_missing_or_differently_typed_readings(self):
        for x, y in [(None, None), (1, True)]:
            with self.assertRaises(ValueError):
                reconcile([(1, 2)], [dict(source="x", stage=2, count=x),
                                      dict(source="y", stage=2, count=y)],
                          [], 2, ["count"], [])
