"""Micro-profile of suspected per-frame costs. No rendering loop needed."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from direct.showbase.ShowBase import ShowBase

base = ShowBase(windowType="none")
from world import World
from navigation import DistrictNavigation
from minimap import DistrictMap, MinimapOverlay

world = World(base.render)
nav = DistrictNavigation(world, cell_size=.75)
dmap = DistrictMap(world, nav, size=256)
mini = MinimapOverlay(base.aspect2d, dmap, heading_up=True)
mini.set_heading_up(True)

def timed(name, fn, n=30):
    fn()
    t0 = time.perf_counter()
    for _ in range(n):
        fn()
    dt = (time.perf_counter() - t0) / n * 1000
    print(f"{name}: {dt:.3f} ms/call")
    return dt

timed("nav.update same goal", lambda: nav.update((0.0, -2.0), (6.9, -27.5)))
timed("nav.update new goal", lambda: [nav.update((float(i), 0.0), (6.9, -27.5)) for i in range(1)][0])
timed("minimap oriented refresh", lambda: mini._refresh_oriented_texture((0.0, -2.0), 37.0))
timed("minimap update", lambda: mini.update((0.5, -1.5), heading=42, route=((0.0, 0.0), (1.0, 1.0)), markers=[(1.0, 1.0, "!")]))

import gameplay
from panda3d.core import Vec3
def cam_probe():
    origin = Vec3(0, 0, 1.26)
    offset = Vec3(0, -4.9, 0.8)
    lateral = Vec3(1, 0, 0)
    gameplay.collision_aware_camera_offset(world.walkable, origin, offset, lateral,
                                           list(world.camera_blocks))
timed("camera collision probe", cam_probe)

base.destroy()
print("done")
