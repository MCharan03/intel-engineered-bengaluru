"""M3 campaign benchmark: visible-window walk with warmup frames excluded.

Forces one quality preset, starts a mission (so the campaign scene, water
sheet and traffic are live), walks forward with the mouse centred, and
reports post-warmup frame percentiles plus a slow-frame tail sample.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

import main as game_main

parser = argparse.ArgumentParser()
parser.add_argument("--quality", type=int, default=0)
parser.add_argument("--seconds", type=float, default=30.0)
parser.add_argument("--warmup", type=float, default=4.0)
parser.add_argument("--out", required=True)
parser.add_argument("--label", default="Campaign M3 traversal")
parser.add_argument("--no-shadow", action="store_true")
args = parser.parse_args()

game_main.settings = lambda: (args.quality, 0.12)
import traceback
try:
    game = game_main.Game(argparse.Namespace(verify=False))
except Exception:
    traceback.print_exc()
    raise SystemExit(1)
game.verify = True
game.campaign_game.start_mission("m1")
game._msg_until = 0.0
try:
    game.campaign.begin_play()
except Exception:
    import traceback; traceback.print_exc()
game.mode = "play"
game.actors.teleport(0, -32)
if args.no_shadow:
    try:
        game.world.sun.setShadowCaster(False)
    except Exception:
        pass
game.actors.pitch = 10
game.messenger.send("w")

samples = []
memory = []
cpu = []
started = time.perf_counter()
last = started
sampled = started
task_name = "m3-bench-measure"


def measure(task):
    global last, sampled
    now = time.perf_counter()
    elapsed = now - started
    if elapsed > args.warmup:
        samples.append((now - last) * 1000)
        if now - sampled >= 1:
            sampled = now
            memory.append(game.proc.memory_info().rss / 1048576)
            cpu.append(game.proc.cpu_percent())
    last = now
    if elapsed >= args.seconds:
        game.taskMgr.remove(task_name)
        array = np.array(samples)
        fps = 1000.0 / float(np.mean(array))
        lows = 1000.0 / float(np.percentile(array, 99))
        slow = sorted(samples, reverse=True)[:10]
        data = dict(label=args.label, adapter=game.adapter,
                    size=[game.win.getXSize(), game.win.getYSize()],
                    windowed=not game.win.getProperties().getFullscreen(),
                    seconds=float(array.sum() / 1000), frames=int(len(array)),
                    fps_mean=float(fps), fps_median=float(1000.0 / np.median(array)),
                    fps_one_percent_low=float(lows),
                    frame_ms_p50_p95_p99=np.percentile(array, [50, 95, 99]).tolist(),
                    frame_ms_max=float(array.max()),
                    slow_frames_ms=[float(v) for v in slow],
                    rss_peak_mib=float(max(memory)) if memory else 0.0,
                    process_cpu_mean=float(np.mean(cpu[1:])) if len(cpu) > 1 else 0.0,
                    end_position=list(game.actors.position))
        out = Path(args.out)
        if not out.is_absolute():
            out = Path(__file__).resolve().parent / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=2))
        print(json.dumps(data, indent=2), flush=True)
        game.userExit()
    return task.cont


_hb = [0.0]
def _heartbeat(task):
    now = time.perf_counter()
    if now - _hb[0] > 20:
        _hb[0] = now
        print(f"BENCH t={now-started:.0f}s mode={game.mode} pos=({game.actors.position.x:.1f},{game.actors.position.y:.1f}) samples={len(samples)}", flush=True)
    return task.cont

game.taskMgr.add(measure, task_name, sort=55)
game.run()
