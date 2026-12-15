"""Live profile: time minimap update, camera probe and hud inside the real loop."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import main as game_main
from minimap import MinimapOverlay
import gameplay

game_main.settings = lambda: (0, 0.12)

stats = {"minimap": [], "camera": [], "hud": []}

_orig_mm = MinimapOverlay.update
def mm_update(self, *a, **kw):
    t0 = time.perf_counter()
    r = _orig_mm(self, *a, **kw)
    stats["minimap"].append((time.perf_counter() - t0) * 1000)
    return r
MinimapOverlay.update = mm_update

_orig_cam = gameplay.collision_aware_camera_offset
def cam_probe(*a, **kw):
    t0 = time.perf_counter()
    r = _orig_cam(*a, **kw)
    stats["camera"].append((time.perf_counter() - t0) * 1000)
    return r
gameplay.collision_aware_camera_offset = cam_probe

game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True

_orig_hud = game_main.Game.hud
def hud_timed(self):
    t0 = time.perf_counter()
    r = _orig_hud(self)
    stats["hud"].append((time.perf_counter() - t0) * 1000)
    return r
game_main.Game.hud = hud_timed

game.campaign_game.start_mission("m1")
try:
    game.campaign.begin_play()
except Exception:
    pass
game.mode = "play"
game.actors.teleport(0, -32)
game.messenger.send("w")

started = time.perf_counter()
def finish(task):
    elapsed = time.perf_counter() - started
    if elapsed > 18:
        game.taskMgr.remove("profile-finish")
        import numpy as np
        for name, vals in stats.items():
            if vals:
                arr = np.array(vals)
                print(f"{name}: n={len(arr)} mean={arr.mean():.2f}ms p50={np.percentile(arr,50):.2f} p95={np.percentile(arr,95):.2f} max={arr.max():.2f}")
            else:
                print(f"{name}: no calls")
        game.userExit()
    return task.cont

game.taskMgr.add(finish, "profile-finish", sort=60)
game.run()
