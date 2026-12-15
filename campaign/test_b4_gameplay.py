import unittest
from panda3d.core import Vec3

from gameplay import collision_aware_camera_offset,safe_camera_fraction
from story import Story


class MissionStateTests(unittest.TestCase):
    def test_decision_requires_review_and_cannot_charge_twice(self):
        story=Story()
        self.assertFalse(story.decide(True))
        story.stage=3
        self.assertTrue(story.decide(True))
        self.assertEqual(story.budget,45)
        self.assertFalse(story.decide(True))
        self.assertEqual(story.budget,45)
        story.stage=3
        self.assertTrue(story.decide(False))
        self.assertEqual(story.budget,45)

    def test_camera_stops_before_nonwalkable_sample(self):
        fraction=safe_camera_fraction(lambda x,y:y<6,Vec3(0,0,1),Vec3(0,10,0),30)
        self.assertLess(fraction,.6)
        self.assertGreaterEqual(fraction,.1)

    def test_camera_avoids_tree_canopy_volume(self):
        blocks=[(0,4,1.4,.5,8.0)]
        fraction=safe_camera_fraction(lambda x,y:True,Vec3(0,0,2),Vec3(0,8,0),30,blocks)
        self.assertLess(fraction,.4)

    def test_camera_uses_clear_shoulder_to_avoid_tree(self):
        offset,fraction,side=collision_aware_camera_offset(
            lambda x,y:True,Vec3(0,0,2),Vec3(0,8,0),Vec3(1,0,0),[(0,4,1,1,8)])
        self.assertEqual(fraction,1.0)
        self.assertNotEqual(side,0)
        self.assertNotEqual(offset.x,0)

    def test_clear_camera_path_skips_unneeded_shoulder_probes(self):
        calls=[]
        def walkable(x,y):
            calls.append((x,y));return True
        _,fraction,side=collision_aware_camera_offset(
            walkable,Vec3(0,0,2),Vec3(0,8,0),Vec3(1,0,0),[(80,80,2,0,10)])
        self.assertEqual(fraction,1.0)
        self.assertEqual(side,0)
        self.assertEqual(len(calls),16)  # M3: 16 path samples (was 30) on a clear direct path


if __name__=="__main__":
    unittest.main(verbosity=2)
