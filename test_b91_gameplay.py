"""B9.1 focused checks: blending, turning, accel limits and flood caps."""
import unittest

from gameplay import (approach_scalar, approach_velocity, blend_weights,
                      capped_speed, locomotion_state, turn_toward_degrees,
                      water_speed_factor)


class BlendWeightsTests(unittest.TestCase):
    def test_weights_sum_to_one_and_crossfade(self):
        for pace in (0.0, 0.5, 1.2, 3.15, 4.0, 4.9, 5.9):
            w = blend_weights(pace)
            self.assertAlmostEqual(sum(w.values()), 1.0, places=6)
            self.assertTrue(all(0.0 <= v <= 1.0 for v in w.values()))
        self.assertEqual(blend_weights(0.0), {"idle": 1.0, "walk": 0.0, "run": 0.0})
        self.assertAlmostEqual(blend_weights(3.15)["walk"], 1.0, places=6)
        self.assertAlmostEqual(blend_weights(5.9)["run"], 1.0, places=6)
        mid = blend_weights(4.0)
        self.assertGreater(mid["walk"], 0.0)
        self.assertGreater(mid["run"], 0.0)

    def test_locomotion_state_thresholds_unchanged(self):
        self.assertEqual(locomotion_state(0.0), "idle")
        self.assertEqual(locomotion_state(0.4), "walk")
        self.assertEqual(locomotion_state(4.4), "run")


class TurningTests(unittest.TestCase):
    def test_shortest_arc_across_wrap(self):
        result = turn_toward_degrees(350.0, 10.0, 0.1)
        # Shortest path is +20 degrees through 360, never -340.
        self.assertTrue(350.0 < result <= 360.0 or 0.0 <= result < 10.0)

    def test_never_overshoots_or_exceeds_rate(self):
        for dt in (0.016, 0.05, 0.2):
            result = turn_toward_degrees(0.0, 90.0, dt, max_rate=300.0)
            self.assertLessEqual(result, 90.0)
            self.assertLessEqual(result, 300.0 * dt + 1e-9)
        self.assertAlmostEqual(turn_toward_degrees(0.0, 90.0, 5.0), 90.0, places=5)

    def test_180_turn_eases_without_teleport(self):
        first = turn_toward_degrees(0.0, 180.0, 0.016)
        moved = min(first, 360.0 - first)
        self.assertGreater(moved, 0.0)
        self.assertLess(moved, 30.0)


class ApproachTests(unittest.TestCase):
    def test_velocity_is_rate_limited_but_converges(self):
        vx, vy = approach_velocity(0.0, 0.0, 3.15, 0.0, 13.0 * 0.016)
        self.assertAlmostEqual(vx, 0.208, places=6)
        self.assertAlmostEqual(vy, 0.0)
        vx, vy = approach_velocity(vx, vy, 3.15, 0.0, 100.0)
        self.assertEqual((vx, vy), (3.15, 0.0))

    def test_scalar_approach_used_for_traffic(self):
        self.assertAlmostEqual(approach_scalar(5.8, 0.0, 4.5 * 0.1), 5.35)
        self.assertAlmostEqual(approach_scalar(0.0, 5.8, 2.2 * 0.1), 0.22)


class FloodedMovementTests(unittest.TestCase):
    def test_dry_speed_unchanged(self):
        self.assertEqual(water_speed_factor(0.0), 1.0)
        self.assertEqual(capped_speed(5.9, 0.0), 5.9)
        self.assertEqual(capped_speed(3.15, 0.01), 3.15)

    def test_shallow_water_slows_but_keeps_running(self):
        self.assertLess(capped_speed(5.9, 0.15), 5.9)
        self.assertGreater(capped_speed(5.9, 0.15), 3.15)

    def test_deep_water_caps_at_walk_and_slows(self):
        self.assertLessEqual(capped_speed(5.9, 0.4), 3.15)
        self.assertLess(capped_speed(3.15, 0.4), 3.15)
        self.assertGreaterEqual(water_speed_factor(1.0), 0.35)


if __name__ == "__main__":
    unittest.main()
