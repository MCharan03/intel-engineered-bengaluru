"""Per-district benchmark: frame times inside one loaded district (M4.1).

Usage:  ../runtime/python.exe bench_m41.py --mission m2 --out bench_m2.json
"""
import argparse
import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="m41bench_"))
os.environ["LOCALAPPDATA"] = str(TMP)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import main as game_main

parser = argparse.ArgumentParser()
parser.add_argument("--mission", default="m1")
parser.add_argument("--seconds", type=float, default=20.0)
parser.add_argument("--warmup", type=float, default=4.0)
parser.add_argument("--out", required=True)
parser.add_argument("--quality", type=int, default=0)
args = parser.parse_args()

game_main.settings = lambda: (args.quality, 0.0)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
game.campaign.save.unlocked = ["m1", "m2", "m3"]
game.campaign.save.owned_tools = ["rake", "collector", "scanner", "shovel", "pump", "barricades"]
game.start_mission_flow(args.mission)
game.begin_play_from_intro()
game.storm = game.campaign.mission().storm

VIEW = {"m1": (0.0, -6.0, 0.0), "m2": (0.0, 20.0, 180.0), "m3": (0.0, 24.0, 180.0)}
x, y, h = VIEW[args.mission]
game.actors.teleport(x, y, h)

state = {"t": 0.0, "frames": [], "done": False}


def tick(task):
    dt = game.clock.getDt()
    state["t"] += dt
    if state["t"] < args.warmup:
        return task.cont
    if state["t"] < args.warmup + args.seconds:
        state["frames"].append(dt)
        # Slow forward walk so the district streams like real play.
        game.actors.keys["w"] = True
        game.actors.keys["shift"] = False
        return task.cont
    game.actors.keys["w"] = False
    frames = state["frames"]
    if not frames:
        print("no frames", flush=True)
        game.userExit()
        return task.done
    ms = sorted(f * 1000.0 for f in frames)
    n = len(ms)
    p = lambda q: ms[min(n - 1, int(q * n))]
    report = {
        "mission": args.mission,
        "district": game.world.district_name,
        "bounds": list(game.world.district_bounds),
        "adapter": game.adapter,
        "quality": args.quality,
        "seconds": round(args.seconds, 1),
        "frames": n,
        "fps_mean": round(1000.0 / statistics.fmean(ms), 1),
        "fps_median": round(1000.0 / statistics.median(ms), 1),
        "frame_ms_p50": round(p(.50), 2),
        "frame_ms_p95": round(p(.95), 2),
        "frame_ms_p99": round(p(.99), 2),
        "frame_ms_max": round(ms[-1], 2),
        "fps_1pct_low": round(1000.0 / p(.99), 1),
    }
    Path(args.out).write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)
    game.userExit()
    return task.done




game.taskMgr.add(tick, "m41 bench", sort=70)
game.run()
