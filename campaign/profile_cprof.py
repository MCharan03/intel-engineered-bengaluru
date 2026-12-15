"""cProfile the live play loop for ~14 s, then print top cumulative costs."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import cProfile
import pstats
import io
import main as game_main

game_main.settings = lambda: (0, 0.12)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
game.campaign_game.start_mission("m1")
try:
    game.campaign.begin_play()
except Exception:
    pass
game.mode = "play"
game.actors.teleport(0, -32)
game.actors.pitch = 10
game.messenger.send("w")

started = time.perf_counter()
profiler = cProfile.Profile()
profiling = [False]


def control(task):
    elapsed = time.perf_counter() - started
    if elapsed > 4 and not profiling[0]:
        profiling[0] = True
        profiler.enable()
    if elapsed > 18:
        if profiling[0]:
            profiler.disable()
        game.taskMgr.remove("profile-control")
        s = io.StringIO()
        pstats.Stats(profiler, stream=s).sort_stats("cumulative").print_stats(28)
        print(s.getvalue()[:6000], flush=True)
        game.userExit()
    return task.cont


game.taskMgr.add(control, "profile-control", sort=70)
game.run()
