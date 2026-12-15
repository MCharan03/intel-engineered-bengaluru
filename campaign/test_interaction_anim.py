"""Focused tests for the M3 interaction state machine (headless, no Panda)."""
import unittest

from interaction_anim import (
    InteractionController, ALIGN, REACH, GRAB, LIFT, OPERATE, RELEASE,
    RECOVER, IDLE, pose_for, carry_for, CARRY_SPEED,
)


def drive(ctrl, seconds, holding=True, step=0.05):
    ctrl.set_holding(holding)
    events = []
    t = 0.0
    while t < seconds:
        events.extend(ctrl.update(step))
        t += step
        if not ctrl.active:
            break
    return events


class PickupFlow(unittest.TestCase):
    def test_pickup_grab_before_complete_and_single_apply(self):
        c = InteractionController()
        self.assertTrue(c.begin("collect_waste"))
        events = drive(c, 3.0)
        # grab event fires (visual attach), then apply, ends idle.
        self.assertIn("grab", events)
        self.assertIn("apply:grab", events)
        self.assertEqual(events.count("apply:grab"), 1)
        self.assertEqual(c.state, IDLE)
        self.assertFalse(c.active)

    def test_pickup_fraction_progresses(self):
        c = InteractionController()
        c.begin("collect_tools")
        c.set_holding(True)
        seen = [c.fraction]
        for _ in range(10):
            c.update(0.1)
            seen.append(c.fraction)
        self.assertTrue(all(b >= a for a, b in zip(seen, seen[1:])))
        self.assertGreater(seen[-1], 0.5)

    def test_no_second_begin_while_active(self):
        c = InteractionController()
        self.assertTrue(c.begin("collect_waste"))
        self.assertFalse(c.begin("collect_waste"))

    def test_cancel_before_grab_applies_nothing(self):
        c = InteractionController()
        c.begin("collect_waste")
        c.set_holding(True)
        c.update(0.1)  # still in ALIGN, before REACH ends
        events = drive(c, 0.05, holding=False)
        self.assertIn("cancelled", events)
        self.assertNotIn("apply:grab", c.fired)
        self.assertEqual(c.state, IDLE)
        # A fresh interaction can start after cancel.
        self.assertTrue(c.begin("collect_waste"))

    def test_release_in_recover_tail_still_completes(self):
        c = InteractionController()
        c.begin("collect_waste")
        events = drive(c, 1.0)  # through GRAB, into LIFT/RECOVER region
        self.assertIn("apply:grab", events)
        events2 = drive(c, 2.0, holding=False)
        self.assertEqual(c.state, IDLE)


class PlaceFlow(unittest.TestCase):
    def test_place_release_event_once(self):
        c = InteractionController()
        c.begin("place_pump")
        events = drive(c, 3.0)
        self.assertIn("release", events)
        self.assertIn("apply:release", events)
        self.assertEqual(events.count("apply:release"), 1)
        self.assertEqual(c.state, IDLE)

    def test_place_cancel_before_release_no_apply(self):
        c = InteractionController()
        c.begin("place_barricade")
        c.set_holding(True)
        c.update(0.3)  # ALIGN+LOWER start; RELEASE not reached
        events = drive(c, 0.05, holding=False)
        self.assertIn("cancelled", events)
        self.assertFalse(c.applied)


class OperateFlow(unittest.TestCase):
    def test_rake_completes_only_at_end(self):
        c = InteractionController()
        c.begin("clear_drain")
        events = drive(c, 1.0)
        self.assertNotIn("complete", events)
        self.assertTrue(c.active)
        self.assertEqual(c.state, OPERATE)
        events = drive(c, 3.0)
        self.assertIn("complete", events)
        self.assertEqual(c.state, IDLE)

    def test_rake_cancel_mid_operate_no_complete(self):
        c = InteractionController()
        c.begin("clear_drain")
        drive(c, 1.0)
        events = drive(c, 0.05, holding=False)
        self.assertIn("cancelled", events)
        self.assertNotIn("complete", c.fired)
        self.assertFalse(c.applied)

    def test_stroke_phase_advances_while_operating(self):
        c = InteractionController()
        c.begin("clear_debris")
        drive(c, 0.6)
        p1 = c.stroke_phase
        drive(c, 0.4)
        self.assertNotEqual(p1, c.stroke_phase)

    def test_scan_completes(self):
        c = InteractionController()
        c.begin("inspect")
        events = drive(c, 3.0)
        self.assertIn("complete", events)


class PoseAndCarry(unittest.TestCase):
    def test_reach_pose_bends_and_reaches(self):
        c = InteractionController()
        c.begin("collect_waste")
        c.set_holding(True)
        drive(c, 0.30)  # into REACH
        pose = pose_for(c)
        self.assertGreater(pose["pitch"], 10)
        self.assertLess(pose["arm_pitch"], -20)

    def test_idle_pose_is_neutral(self):
        c = InteractionController()
        pose = pose_for(c)
        self.assertEqual(pose["pitch"], 0.0)
        self.assertEqual(pose["crouch"], 0.0)

    def test_carry_modes(self):
        self.assertEqual(carry_for(IDLE, 0, "rake", True), "pump")
        self.assertEqual(carry_for(IDLE, 2, "collector", False), "bag")
        self.assertEqual(carry_for(OPERATE, 0, "rake", False), "")
        self.assertLess(CARRY_SPEED["pump"], CARRY_SPEED["bag"])
        self.assertLess(CARRY_SPEED["rake"], 1.0)

    def test_pump_carry_pose_leans_forward(self):
        c = InteractionController()
        pose = pose_for(c, carrying="pump")
        self.assertGreaterEqual(pose["pitch"], 8.0)
        self.assertLessEqual(pose["arm_pitch"], -30.0)


if __name__ == "__main__":
    unittest.main()
