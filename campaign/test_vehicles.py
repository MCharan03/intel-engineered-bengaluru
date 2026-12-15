import json
import math
import unittest
from pathlib import Path

from gameplay import (traffic_gap_ahead, traffic_heading_degrees,
                      traffic_should_brake, vehicle, wheel_spin_degrees)
from panda3d.core import NodePath,Vec3

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "assets" / "vehicles" / "vehicle-config.json"


class VehicleAssetConfigTests(unittest.TestCase):
    def test_assets_have_forward_axis_and_expected_wheels(self):
        config = json.loads(CONFIG.read_text(encoding="utf8"))
        axes = config["coordinate_system"]
        self.assertEqual(axes["source_forward"], "-Y")
        self.assertEqual(axes["panda_forward"], "+Y")
        self.assertEqual(axes["asset_local_orientation_correction_degrees"], 180)
        self.assertEqual(axes["heading_degrees"], {"forward": 0, "reverse": 180})
        counts = {"bus": 4, "auto": 3, "sedan": 4, "scooter": 2}
        for kind, expected in counts.items():
            row = config["vehicles"][kind]
            self.assertEqual(len(row["wheels"]), expected)
            self.assertTrue((ROOT / "assets" / "vehicles" / "blender" / row["asset"]).is_file())
            for x, y, z, radius in row["wheels"]:
                self.assertLessEqual(abs(x), 1.0)
                self.assertLessEqual(abs(y), 1.0)
                self.assertLessEqual(abs(z), 1.0)
                self.assertGreater(radius, 0.0)
        for stem in ("indian-auto-rickshaw", "low-poly-auto-rickshaw", "low-poly-city-bus",
                     "low-poly-sedan", "low-poly-scooter"):
            self.assertTrue((ROOT / "assets" / "vehicles" / "source" / f"{stem}.glb").is_file())


class VehicleKinematicsTests(unittest.TestCase):
    def test_vehicle_forward_axis_matches_both_lane_directions(self):
        parent=NodePath("traffic test root")
        for direction in (1,-1):
            car=vehicle(parent,loader=None,kind="sedan")
            car.setH(traffic_heading_degrees(direction))
            nose=car.getQuat(parent).xform(Vec3(0,1,0))
            self.assertAlmostEqual(nose.x,0.0,places=5)
            self.assertAlmostEqual(nose.y,float(direction),places=5)
            car.removeNode()
        parent.removeNode()

    def test_wheel_spin_tracks_distance_and_reverses_with_travel_direction(self):
        one_revolution = 2.0 * math.pi * 0.25
        self.assertAlmostEqual(wheel_spin_degrees(one_revolution, 0.25, 1), -360.0, places=5)
        self.assertAlmostEqual(wheel_spin_degrees(one_revolution, 0.25, -1), 360.0, places=5)
        self.assertAlmostEqual(wheel_spin_degrees(one_revolution / 2, 0.25, 1), -180.0, places=5)

    def test_lane_gap_is_forward_and_wrap_safe(self):
        self.assertEqual(traffic_gap_ahead(-10, -2, 1), 8)
        self.assertEqual(traffic_gap_ahead(4, -3, -1), 7)
        self.assertEqual(traffic_gap_ahead(86, -46, 1), 5)
        self.assertEqual(traffic_gap_ahead(-46, 86, -1), 5)

    def test_lane_follow_brakes_only_for_close_leader_or_signal(self):
        self.assertTrue(traffic_should_brake(0, 1, [7]))
        self.assertFalse(traffic_should_brake(0, 1, [9]))
        self.assertFalse(traffic_should_brake(0, -1, [7]))
        self.assertTrue(traffic_should_brake(0, 1, [], signal_stop=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
