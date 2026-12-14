"""Measure a visible moving traversal without screen capture or encoding."""
import argparse
import json
import time
from pathlib import Path
import numpy as np

import main as game_main

parser = argparse.ArgumentParser()
parser.add_argument("--seconds", type=float, default=33.0)
parser.add_argument("--warmup", type=float, default=3.0)
parser.add_argument("--out", default="evidence/traversal.json")
parser.add_argument("--label", default="New story, walking north, visible window, no capture")
args = parser.parse_args()

if args.seconds > 40:
    # Extended runs need the same Intel Balanced preset as the 60 second runs.
    game_main.settings = lambda: (1, .65)

game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
game.begin()
game.actors.teleport(2, -32)
game.actors.pitch = 10
game.messenger.send("w")
samples = []
memory = []
cpu = []
started = time.perf_counter()
last = started
sampled = started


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
        array = np.array(samples)
        fps = 1000.0 / float(np.mean(array))
        lows = 1000.0 / float(np.percentile(array, 99))
        data = dict(label=args.label, adapter=game.adapter,
                    size=[game.win.getXSize(), game.win.getYSize()],
                    windowed=not game.win.getProperties().getFullscreen(),
                    seconds=float(array.sum() / 1000), frames=int(len(array)),
                    fps_mean=float(fps), fps_median=float(1000.0 / np.median(array)),
                    fps_one_percent_low=float(lows),
                    frame_ms_p50_p95_p99=np.percentile(array, [50, 95, 99]).tolist(),
                    frame_ms_max=float(array.max()),
                    rss_peak_mib=float(max(memory)), process_cpu_mean=float(np.mean(cpu[1:])),
                    start_position=[2, -32], end_position=list(game.actors.position),
                    scenario=args.label)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=2), encoding="utf8")
        print(json.dumps(data, indent=2), flush=True)
        game.userExit()
    return task.cont


game.taskMgr.add(measure, "traversal benchmark", sort=55)
game.run()
