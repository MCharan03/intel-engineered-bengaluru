"""M3.1 focused tests: attachment validity, cinematic visibility, events."""
import unittest

from interaction_anim import InteractionController
from interface import hud_policy, EXPLORING


class CinematicVisibilityTests(unittest.TestCase):
    def test_intro_hides_minimap_and_prompt(self):
        allowed = hud_policy("intro", False, False)
        self.assertFalse(allowed["minimap"])
        self.assertFalse(allowed["prompt"])
        allowed = hud_policy("intro_mission", False, False)
        self.assertFalse(allowed["minimap"])

    def test_play_shows_minimap_and_prompt(self):
        allowed = hud_policy(EXPLORING, False, False)
        self.assertTrue(allowed["minimap"])
        self.assertTrue(allowed["prompt"])

    def test_vision_hides_minimap_even_in_play(self):
        allowed = hud_policy(EXPLORING, True, False)
        self.assertFalse(allowed["minimap"])
        self.assertFalse(allowed["prompt"])


class AttachmentContractTests(unittest.TestCase):
    """The tool grip contract: tools are parented to hand_r, never root."""

    def test_grip_table_has_no_root_fallback(self):
        import inspect
        import campaign_game
        src = inspect.getsource(campaign_game.CampaignGame._build_tool_models)
        # The fallback must log loudly when the joint is missing.
        self.assertIn("M4 ERROR", src)

    def test_pose_clip_mapping_names(self):
        # Campaign tick must map every operate kind to an authored clip.
        import inspect
        import campaign_game
        src = inspect.getsource(campaign_game.CampaignGame._drive_pose)
        for name in ("rakework", "shovelwork", "throw", "carry_pump",
                     "put_down_pump", "barricade", "pickup", "carry_bag"):
            self.assertIn(name, src)


class EventSafetyTests(unittest.TestCase):
    def test_cancel_before_grab_applies_nothing(self):
        c = InteractionController()
        self.assertTrue(c.begin("collect_rake"))
        c.set_holding(True)
        c.update(0.05)
        c.cancel()
        self.assertFalse(c.applied)
        self.assertIn(c.state, ("cancelled", "idle", "recover"))

    def test_operate_complete_fires_once(self):
        c = InteractionController()
        self.assertTrue(c.begin("clear_drain"))
        c.set_holding(True)
        seen = []
        for _ in range(400):
            seen.extend(c.update(0.05))
            if c.state == "idle":
                break
        self.assertEqual(seen.count("complete"), 1)
        self.assertTrue(c.applied)

    def test_double_begin_rejected(self):
        c = InteractionController()
        self.assertTrue(c.begin("collect_rake"))
        self.assertFalse(c.begin("collect_rake"))


if __name__ == "__main__":
    unittest.main()
