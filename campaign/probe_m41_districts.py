"""M4.1 district probe: load each district, time it, test walkable + routes."""
import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="m41probe_"))
os.environ["LOCALAPPDATA"] = str(TMP)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import main as game_main

game_main.settings = lambda: (0, 0.0)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True

CHECKS = {
    "market": [(6.8, -30), (4.61, -14), (22.6, -6), (22.6, 16), (0, 22), (7.6, -20.5)],
    "residential": [(0, 50), (5.4, -22), (-5.4, 10), (-28.6, 30), (2.2, 12), (0, -30),
                    (0, 0), (-34, 0), (0, 30), (1.8, -45)],
    "underpass": [(0, 52), (0, 0), (5.5, 4), (2.6, -2), (11, -36), (0, 34), (-6.5, -30),
                  (31, 0), (11, 20), (9.8, -34.4)],
}
SPAWN = {"market": (6.8, -30), "residential": (0, 50), "underpass": (0, 52)}

for key in ("market", "residential", "underpass"):
    t = time.perf_counter()
    profile = game.set_district(key)
    switch = time.perf_counter() - t
    world = game.world
    tris = 0
    for path in profile["district"].findAllMatches("**/+GeomNode"):
        node = path.node()
        for gi in range(node.getNumGeoms()):
            tris += node.getGeom(gi).getPrimitive(0).getNumPrimitives()
    print("\n== %s  bounds=%s  load=%.2fs  tris=%d" % (profile["name"], profile["bounds"], switch, tris))
    for (x, y) in CHECKS[key]:
        print("   walkable(%6.1f,%6.1f)=%-5s z=%6.2f" % (x, y, world.walkable(x, y), world.ground_z(x, y)))
    for (x, y) in CHECKS[key][1:]:
        path = game.navigation.find_path(SPAWN[key], (x, y))
        length = sum(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5 for a, b in zip(path, path[1:]))
        print("   route %s -> (%.1f,%.1f): %d pts, %.1f m" % (SPAWN[key], x, y, len(path), length))

print("\nprobe complete")
game.userExit()
