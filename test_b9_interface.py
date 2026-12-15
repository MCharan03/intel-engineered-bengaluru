"""B9 tests: screen visibility policy, dialogue payload and locomotion states."""
import unittest

from interface import hud_policy
from cinema import subtitle_payload, SubtitleBox
from gameplay import locomotion_state


class HudPolicyTests(unittest.TestCase):
    def test_exploration_shows_map_and_prompt(self):
        state = hud_policy("play", False, False)
        self.assertTrue(state["minimap"])
        self.assertTrue(state["prompt"])
        self.assertTrue(state["subtitle"])

    def test_engineering_vision_hides_map(self):
        state = hud_policy("play", True, False)
        self.assertFalse(state["minimap"])
        self.assertFalse(state["prompt"])
        self.assertTrue(state["subtitle"])

    def test_every_modal_screen_hides_map_and_prompt(self):
        for mode in ("choice", "map", "tech", "pause", "settings", "repair", "ending", "menu", "intro"):
            state = hud_policy(mode, False, False)
            self.assertFalse(state["minimap"], mode)
            self.assertFalse(state["prompt"], mode)
            self.assertFalse(state["subtitle"], mode)

    def test_live_subtitle_replaces_prompt(self):
        state = hud_policy("play", False, True)
        self.assertTrue(state["minimap"])
        self.assertFalse(state["prompt"])

    def test_map_returns_after_modal(self):
        self.assertFalse(hud_policy("choice", False, False)["minimap"])
        self.assertTrue(hud_policy("play", False, False)["minimap"])


class SubtitleTests(unittest.TestCase):
    def test_empty_line_cannot_draw_a_plate(self):
        self.assertIsNone(subtitle_payload("Meera", ""))
        self.assertIsNone(subtitle_payload("Meera", "   \n  "))
        self.assertIsNone(subtitle_payload(None, None))

    def test_payload_names_the_speaker_and_wraps(self):
        speaker, rows = subtitle_payload("meera", "Every June I lift the jasmine baskets onto that ledge.")
        self.assertEqual(speaker, "MEERA")
        self.assertEqual(" ".join(rows), "Every June I lift the jasmine baskets onto that ledge.")
        self.assertTrue(all(len(row) <= SubtitleBox.WRAP for row in rows))

    def test_whitespace_is_normalised(self):
        speaker, rows = subtitle_payload("  Joseph ", "The   inlet is\nflowing again.")
        self.assertEqual(speaker, "JOSEPH")
        self.assertEqual(" ".join(rows), "The inlet is flowing again.")


class LocomotionTests(unittest.TestCase):
    def test_animation_follows_speed(self):
        self.assertEqual(locomotion_state(0.0), "idle")
        self.assertEqual(locomotion_state(0.34), "idle")
        self.assertEqual(locomotion_state(0.4), "walk")
        self.assertEqual(locomotion_state(3.1), "walk")
        self.assertEqual(locomotion_state(4.4), "run")
        self.assertEqual(locomotion_state(5.9), "run")


if __name__ == "__main__":
    unittest.main()
