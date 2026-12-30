import math
import unittest
from joint_motion import DURATIONS, offset, pose


class JointMotionTests(unittest.TestCase):
    def test_one_shots_return_to_base(self):
        base = pose(.47)
        for action, seconds in DURATIONS.items():
            if action == "drag":
                continue
            with self.subTest(action=action):
                self.assertEqual(pose(.47, action=action, age=0), base)
                self.assertEqual(pose(.47, action=action, age=seconds), base)
                self.assertEqual(offset(.47, action=action, age=seconds), offset(.47))

    def test_gait_alternates(self):
        a, b = pose(.3, walking=True), pose(.9, walking=True)
        self.assertGreater(a["left_thigh"], 0)
        self.assertLess(b["left_thigh"], 0)
        self.assertAlmostEqual(a["left_thigh"], b["right_thigh"])

    def test_finite_and_independent(self):
        a = pose(float("nan"), speaking=True, action="nod", age=.2)
        self.assertEqual(len(a), 10)
        self.assertTrue(all(map(math.isfinite, a.values())))
        a.clear()
        self.assertEqual(len(pose(0, speaking=True, action="nod", age=.2)), 10)


if __name__ == "__main__":
    unittest.main()
