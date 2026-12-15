"""Headless tests for the Operation Monsoon campaign logic."""
import unittest

from campaign_core import Campaign, CampaignSave, HoldInteraction, TOOLS
from gameplay_water import Zone, ZONES, pump_rate_m3s


class TestHoldInteraction(unittest.TestCase):
    def test_progress_and_cancel(self):
        h = HoldInteraction(2.0)
        h.begin()
        self.assertFalse(h.advance(1.0))
        self.assertAlmostEqual(h.fraction, 0.5)
        h.cancel()
        self.assertEqual(h.fraction, 0.0)
        self.assertFalse(h.advance(5.0))  # inactive after cancel

    def test_completes_at_duration(self):
        h = HoldInteraction(1.0)
        h.begin()
        self.assertTrue(h.advance(1.0))
        self.assertEqual(h.fraction, 1.0)
        self.assertFalse(h.active)


class TestMissionTotals(unittest.TestCase):
    def test_m1_flow_requires_physical_actions(self):
        c = Campaign()
        c.start("m1")
        c.begin_play()
        # Drain before collecting the rake must fail.
        ok, _ = c.apply("clear_drain", "d1", tool="rake")
        self.assertFalse(ok)
        ok, _ = c.apply("collect_tools")
        self.assertTrue(ok)
        ok, _ = c.apply("clear_drain", "d1", tool="shovel")  # wrong tool
        self.assertFalse(ok)
        for i in range(1, 6):
            # M4 blockage model: 100/75/50/25/0 % -> four strokes to clear.
            for stroke in range(4):
                ok, _ = c.apply("clear_drain", f"d{i}", tool="rake")
                self.assertTrue(ok, f"drain {i} stroke {stroke + 1}")
            self.assertEqual(c.blockage(f"d{i}"), 0.0)
        # Duplicate completion is rejected.
        ok, _ = c.apply("clear_drain", "d1", tool="rake")
        self.assertFalse(ok)
        for i in range(1, 7):
            ok, _ = c.apply("collect_waste", f"w{i}", tool="collector")
            self.assertTrue(ok, f"waste {i}")
            if c.runtime.counters.get("carrying", 0) >= 3:
                ok, _ = c.apply("deposit_waste", tool="collector")
                self.assertTrue(ok)
        if c.runtime.counters.get("carrying", 0) > 0:
            c.apply("deposit_waste", tool="collector")
        self.assertEqual(c.runtime.counters["waste_deposited"], 6)
        event = c.update(3.0, depth=0.05)
        self.assertEqual(event, "completed")
        self.assertEqual(c.save.credits, 150)
        self.assertIn("shovel", c.save.owned_tools)
        self.assertIn("m2", c.save.unlocked)

    def test_reward_once_on_replay(self):
        c = Campaign()
        c.start("m1"); c.begin_play()
        c.apply("collect_tools")
        for i in range(1, 6):
            for _stroke in range(4):
                c.apply("clear_drain", f"d{i}", tool="rake")
        for i in range(1, 7):
            c.apply("collect_waste", f"w{i}", tool="collector")
            if c.runtime.counters.get("carrying", 0) >= 3:
                c.apply("deposit_waste", tool="collector")
        if c.runtime.counters.get("carrying", 0) > 0:
            c.apply("deposit_waste", tool="collector")
        c.update(3.0, depth=0.0)
        first = c.save.credits
        # Replay: same physical actions, no second reward, still completes.
        c.start("m1", replay=True); c.begin_play()
        c.apply("collect_tools")
        for i in range(1, 6):
            for _stroke in range(4):
                c.apply("clear_drain", f"d{i}", tool="rake")
        for i in range(1, 7):
            c.apply("collect_waste", f"w{i}", tool="collector")
            if c.runtime.counters.get("carrying", 0) >= 3:
                c.apply("deposit_waste", tool="collector")
        if c.runtime.counters.get("carrying", 0) > 0:
            c.apply("deposit_waste", tool="collector")
        event = c.update(3.0, depth=0.0)
        self.assertEqual(event, "completed")
        self.assertEqual(c.save.credits, first)
        self.assertEqual(c.save.completed.count("m1"), 1)

    def test_m2_flow(self):
        c = Campaign()
        c.save.unlocked.append("m2")
        c.save.owned_tools += ["rake", "collector", "scanner"]
        c.start("m2"); c.begin_play()
        ok, _ = c.apply("inspect", "h1", tool="rake")
        self.assertFalse(ok)
        for i in range(1, 4):
            ok, _ = c.apply("inspect", f"h{i}", tool="scanner")
            self.assertTrue(ok)
        for i in range(1, 3):
            ok, _ = c.apply("clear_debris", f"b{i}", tool="rake")
            self.assertTrue(ok)
        ok, _ = c.apply("start_pump", tool="pump")
        self.assertFalse(ok)
        ok, _ = c.apply("collect_pump")
        self.assertTrue(ok)
        ok, _ = c.apply("place_pump", tool="rake")
        self.assertFalse(ok)
        ok, _ = c.apply("place_pump", tool="pump")
        self.assertTrue(ok)
        ok, _ = c.apply("start_pump", tool="pump")
        self.assertTrue(ok)
        event = c.update(3.0, depth=0.05)
        self.assertEqual(event, "completed")
        self.assertIn("barricades", c.save.owned_tools)
        self.assertIn("m3", c.save.unlocked)

    def test_m3_flow(self):
        c = Campaign()
        c.save.unlocked.append("m3")
        c.save.owned_tools += ["rake", "collector", "scanner", "shovel", "pump"]
        c.start("m3"); c.begin_play()
        ok, _ = c.apply("inspect", "u1", tool="scanner")
        self.assertTrue(ok)
        ok, _ = c.apply("collect_barricades")
        self.assertTrue(ok)
        for i in range(1, 4):
            ok, _ = c.apply("place_barricade", f"b{i}")
            self.assertTrue(ok)
        ok, _ = c.apply("clear_debris", "block", tool="shovel")
        self.assertTrue(ok)
        c.apply("collect_pump")
        c.apply("place_pump", tool="pump")
        c.apply("start_pump", tool="pump")
        event = c.update(3.0, depth=0.10)
        self.assertEqual(event, "completed")
        self.assertEqual(c.status("m3"), "RESULTS")


class TestSaveRoundTrip(unittest.TestCase):
    def test_round_trip(self):
        import tempfile, pathlib
        save = CampaignSave()
        save.credits = 350
        save.completed = ["m1"]
        save.rewards_claimed = ["m1"]
        save.unlocked = ["m1", "m2"]
        save.owned_tools = ["rake", "collector", "shovel"]
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "campaign.json"
            save.write(path)
            back = CampaignSave.read(path)
            self.assertIsNotNone(back)
            self.assertEqual(back.credits, 350)
            self.assertEqual(back.completed, ["m1"])
            self.assertIn("shovel", back.owned_tools)
            self.assertIn("m2", back.unlocked)


class TestGameplayWater(unittest.TestCase):
    def test_bounded_and_conservative(self):
        z = Zone("market")
        z.set_drains(5, 5)
        z.set_rain(False)
        initial_volume = z.volume_m3()
        removed = 0.0
        for _ in range(120):  # short run: drained but not yet at the floor
            removed += z.step(1.0)
        self.assertLess(z.depth, 0.34)
        self.assertGreaterEqual(z.depth, 0.0)
        self.assertAlmostEqual(z.volume_m3() + removed, initial_volume, places=3)

    def test_pump_drains_faster_than_no_pump(self):
        a, b = Zone("underpass"), Zone("underpass")
        a.set_rain(False); b.set_rain(False); b.set_pump(True)
        for _ in range(300):
            a.step(1.0); b.step(1.0)
        self.assertLess(b.depth, a.depth)

    def test_depth_at_tapers_outside(self):
        z = Zone("residential")
        self.assertEqual(z.depth_at(100, 100, (0, 0), 10.0), 0.0)
        self.assertGreater(z.depth_at(0, 0, (0, 0), 10.0), 0.0)

    def test_zone_configs(self):
        for zid, cfg in ZONES.items():
            self.assertGreater(cfg["area_m2"], 0)
            self.assertLessEqual(cfg["initial"], cfg["max"])
            self.assertGreater(pump_rate_m3s(zid), 0)


if __name__ == "__main__":
    unittest.main()
