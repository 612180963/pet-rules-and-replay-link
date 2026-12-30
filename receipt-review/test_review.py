from dataclasses import replace
import unittest

from checkpoint_evidence import reconcile
from no_effect import proven_no_effect
from receipt_review import Entry, review


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.activity = [
            Entry("approved", "archive", "obs-a"),
            Entry("dispatch", "archive", "obs-a", "exec-a", "pending"),
            Entry("receipt", "archive", "obs-a", "exec-a", "pending"),
            Entry("stopped", observation="obs-b", execution="exec-a", phase="pending"),
        ]

    def check(self, rows=None, execution="exec-a"):
        return review(self.activity if rows is None else rows,
                      ("archive",), {"archive": "pending"}, execution)

    def test_exact_chain_returns_observation_only(self):
        positive = self.check()
        self.assertEqual((positive.accepted, positive.reason), (True, "observation_only"))
        self.assertEqual(positive.do_not_repeat, ("archive",))

    def test_execution_changed(self):
        self.assertEqual(self.check(execution="exec-b").reason, "execution_changed")

    def test_missing_receipt_still_suppresses_repeat(self):
        result = self.check(self.activity[:2] + self.activity[-1:])
        self.assertEqual(result.reason, "unpaired_or_unexpected_activity")
        self.assertEqual(result.do_not_repeat, ("archive",))

    def test_missing_anchor_and_mismatched_phase(self):
        for change, reason in [({"execution": ""}, "missing_receipt_anchor"),
                               ({"phase": "other"}, "receipt_mismatch")]:
            with self.subTest(change=change):
                rows = self.activity.copy()
                rows[2] = replace(rows[2], **change)
                self.assertEqual(self.check(rows).reason, reason)

    def test_duplicate_approval_and_wrong_checkpoint(self):
        self.assertEqual(self.check(self.activity[:1] + self.activity).reason,
                         "approval_missing_or_ambiguous")
        rows = self.activity[:-1] + [replace(self.activity[-1], phase="other")]
        self.assertEqual(self.check(rows).reason, "checkpoint_mismatch")


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.views = [{"source": "a", "stage": 2, "quantity": 4},
                      {"source": "b", "stage": 2, "quantity": 4}]

    def check(self, placements, history=((1, 2),)):
        return reconcile(history, self.views, placements, 2, ("quantity",), ["item", "item"])

    def test_independent_views_and_items(self):
        result = self.check([("item", "left", "c"), ("item", "right", "d")])
        self.assertEqual(result["item_counts"], {"item": 2})
        self.assertEqual(result["status"], "review_only")

    def test_duplicate_witness_and_disagreement(self):
        with self.assertRaisesRegex(ValueError, "duplicate_placement_evidence"):
            self.check([("item", "left", "c"), ("item", "right", "c")])
        self.views[1]["quantity"] = 3
        with self.assertRaisesRegex(ValueError, "observation_conflict"):
            self.check([])

    def test_gap_in_history(self):
        with self.assertRaisesRegex(ValueError, "incomplete_transition_chain"):
            self.check([], history=())

    def test_wrong_item_despite_matching_count(self):
        with self.assertRaisesRegex(ValueError, "historical_items_conflict"):
            self.check([("item", "left", "c"), ("other", "right", "d")])


class NoEffectTests(unittest.TestCase):
    def test_rejection_and_fresh_observations_are_both_needed(self):
        attempt = dict(execution="e", revision=1, attempt="a", target="t", at=10)
        rejection = dict(attempt, at=11, source="pre_queue_rejection", final=True, pending=False)
        observations = [
            dict(execution="e", revision=1, target="t", observation=str(i), at=i,
                 prior_state=True, target_visible=True, continuity=True,
                 pending=False, transition_seen=False)
            for i in (19, 20, 21)
        ]
        self.assertTrue(proven_no_effect(attempt, rejection, observations))
        self.assertFalse(proven_no_effect(attempt, {}, observations))
        self.assertFalse(proven_no_effect(attempt, rejection, observations[:2]))
        self.assertFalse(proven_no_effect(attempt, dict(rejection, attempt="other"), observations))
        suspect = [dict(observations[0], at=float("nan")), *observations[1:]]
        self.assertFalse(proven_no_effect(attempt, rejection, suspect))
        repeated = [observations[0], dict(observations[1], observation="19"), observations[2]]
        self.assertFalse(proven_no_effect(attempt, rejection, repeated))
