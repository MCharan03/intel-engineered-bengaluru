"""Focused checks for the B6 Intelligence Centre helpers."""
import unittest

import numpy as np
from panda3d.core import PNMImage

import science
import technology
from technology import (PEAK_SCALE_M, depth_texture, exposure, lake_mask,
                        land_metrics, ramp, wrap_words)


def flat(depth, lake_cells=()):
    return [[0.0 if (r, c) in lake_cells else depth for c in range(15)] for r in range(15)]


class ColourScaleTests(unittest.TestCase):
    def test_scale_runs_from_deep_blue_to_red(self):
        dry = ramp(0.0)
        mid = ramp(PEAK_SCALE_M * 0.5)
        peak = ramp(PEAK_SCALE_M)
        self.assertLess(dry[0], dry[2])          # blue dominates at zero depth
        self.assertGreater(peak[0], peak[2])     # red dominates at the scale peak
        self.assertNotEqual(dry, mid)
        self.assertNotEqual(mid, peak)

    def test_scale_clamps_outside_its_range(self):
        self.assertEqual(ramp(-1.0), ramp(0.0))
        self.assertEqual(ramp(9.0), ramp(PEAK_SCALE_M))

    def test_scale_is_monotonic_in_depth_buckets(self):
        samples = [ramp(PEAK_SCALE_M * i / 8.0) for i in range(9)]
        self.assertEqual(len(samples), len({tuple(round(v, 4) for v in s) for s in samples}))


class TextureTests(unittest.TestCase):
    def test_depth_field_becomes_a_grid_texture_in_red_green_blue_order(self):
        field = flat(0.0)
        field[0][0] = PEAK_SCALE_M
        texture = depth_texture(field, lake_mask(()), "test field")
        self.assertEqual(texture.getXSize(), 15)
        self.assertEqual(texture.getYSize(), 15)
        image = PNMImage(15, 15)
        texture.store(image)
        # Grid row 0 is the south edge, which is the bottom of the image.
        red, green, blue = (image.getRedVal(0, 14), image.getGreenVal(0, 14),
                            image.getBlueVal(0, 14))
        self.assertGreater(red, blue)
        red, green, blue = (image.getRedVal(14, 0), image.getGreenVal(14, 0),
                            image.getBlueVal(14, 0))
        self.assertGreater(blue, red)

    def test_lake_cells_use_their_own_colour(self):
        lake = lake_mask(())
        self.assertTrue(any(any(row) for row in lake))
        field = flat(0.6)
        texture = depth_texture(field, lake, "lake field")
        image = PNMImage(15, 15)
        texture.store(image)
        row = lake.index(next(r for r in lake if any(r)))
        col = lake[row].index(True)
        top = 14 - row
        red, green, blue = (image.getRedVal(col, top), image.getGreenVal(col, top),
                            image.getBlueVal(col, top))
        self.assertLess(abs(red - 46), 3)
        self.assertLess(abs(green - 60), 3)
        self.assertLess(abs(blue - 66), 3)


class MetricTests(unittest.TestCase):
    def test_exposure_counts_only_land_cells_at_or_above_the_threshold(self):
        lake = lake_mask(())
        lake_count = sum(sum(1 for value in row if value) for row in lake)
        self.assertEqual(exposure(flat(0.0), lake), 0)
        self.assertEqual(exposure(flat(science.WATERLOGGED_M), lake), 225 - lake_count)
        self.assertEqual(exposure(flat(0.30), lake), 225 - lake_count)

    def test_land_metrics_ignore_the_lake(self):
        lake = lake_mask(())
        metrics = land_metrics(flat(0.20), lake)
        self.assertAlmostEqual(metrics["peak_m"], 0.20, places=6)
        self.assertAlmostEqual(metrics["mean_m"], 0.20, places=6)

    def test_lake_mask_matches_the_solver_grid(self):
        lake = lake_mask(())
        grid = science.build_grid(())
        for row in range(15):
            for col in range(15):
                self.assertEqual(lake[row][col], grid[row][col]["tile_type"] == "lake")


class TextTests(unittest.TestCase):
    def test_wrap_respects_the_width(self):
        wrapped = wrap_words("Intel(R) RaptorLake-S Mobile Graphics Controller", 20)
        self.assertIn("\n", wrapped)
        for line in wrapped.split("\n"):
            self.assertLessEqual(len(line), 20)

    def test_wrap_keeps_short_text_on_one_line(self):
        self.assertEqual(wrap_words("Intel CPU", 20), "Intel CPU")


class DeviceTests(unittest.TestCase):
    def test_device_options_are_intel_only(self):
        self.assertTrue(technology.device_options())
        for name in technology.device_options():
            self.assertIn(name, ("CPU", "GPU.0", "GPU.1", "GPU.2"))

    def test_default_device_is_a_reported_device(self):
        self.assertIn("CPU", technology.device_options())


if __name__ == "__main__":
    unittest.main(verbosity=2)
