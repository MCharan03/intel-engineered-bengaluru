"""Visible B4.5 frame/component profiler; one fresh Intel game process per run.

This is a diagnostic companion to visible_benchmark.py. Selective Python timing
adds much less overhead than cProfile and keeps the matched traversal, vision,
turnaround, and comparison events. It cannot attribute driver/GPU stalls.
"""
import argparse
import gc
import json
import math
from pathlib import Path
import statistics
import sys
import time
import traceback

import numpy as np


def quantiles(samples):
    if not samples:
        return {"calls": 0, "total_ms": 0.0, "mean_ms": 0.0,
                "p95_ms": 0.0, "p99_ms": 0.0, "max_ms": 0.0}
    values = np.asarray(samples, dtype=np.float64)
    return {"calls": int(values.size), "total_ms": float(values.sum()),
            "mean_ms": float(values.mean()), "p95_ms": float(np.percentile(values, 95)),
            "p99_ms": float(np.percentile(values, 99)), "max_ms": float(values.max())}


def run(args):
    sys.path.insert(0, str(args.source.resolve()))
    import main
    import gameplay
    import world

    original_settings = main.settings
    main.settings = lambda: (args.preset, original_settings()[1])
    samples = {}

    def instrument(owner, method, key):
        original = getattr(owner, method)
        timings = samples.setdefault(key, [])

        def timed(*call_args, **call_kwargs):
            begin = time.perf_counter_ns()
            try:
                return original(*call_args, **call_kwargs)
            finally:
                timings.append((time.perf_counter_ns() - begin) / 1_000_000)

        setattr(owner, method, timed)

    # Separate overlapping aggregates deliberately: Gameplay.update includes
    # its movement, pedestrian, contact, and traffic subcalls.
    instrument(gameplay.Gameplay, "update", "actors.update_total")
    instrument(gameplay.Gameplay, "move", "actors.move")
    instrument(gameplay.Person, "pose", "pedestrian.pose_calls")
    instrument(gameplay.MissionContact, "update", "mission_contact.update_calls")
    instrument(world.World, "update", "world.update")
    instrument(main.Game, "tick", "game.tick_python")
    instrument(main.Game, "hud", "ui.hud")
    instrument(main.Game, "poll", "game.poll")

    gc_pauses = []
    gc_started = {}

    def gc_probe(phase, info):
        gen = info.get("generation", -1)
        if phase == "start":
            gc_started[gen] = time.perf_counter_ns()
        elif gen in gc_started:
            gc_pauses.append((time.perf_counter_ns() - gc_started.pop(gen)) / 1_000_000)

    gc.callbacks.append(gc_probe)
    game = main.Game(argparse.Namespace(verify=False))
    game.verify = True
    game.begin()
    game.actors.teleport(2, -32)
    game.actors.pitch = 10
    turnaround = 1
    game.messenger.send("w")
    rows, stalls, steps = [], [], []
    start = last = time.perf_counter()

    def drive(task):
        if game.mode == "play":
            for key in game.actors.keys:
                game.actors.keys[key] = key == "w"
            game.actors.heading = 0 if turnaround == 1 else 180
            game.actors.pitch = 10
        return task.cont

    def measure(task):
        nonlocal last, turnaround
        now = time.perf_counter()
        elapsed = now - start
        if elapsed > 3:
            interval = (now - last) * 1000
            rows.append(interval)
            if interval >= 30:
                stalls.append([round(elapsed, 3), round(interval, 3)])
        last = now
        if args.seconds >= 60:
            pos = game.actors.position
            if (pos.y >= 68 and turnaround == 1) or (pos.y <= -30 and turnaround == -1):
                turnaround *= -1
                game.actors.heading = 0 if turnaround == 1 else 180
                steps.append([round(elapsed, 2), "turn"])
            if 20 < elapsed < 21 and not any(step[1] == "vision" for step in steps):
                game.scan()
                steps.append([round(elapsed, 2), "vision"])
            if 45 < elapsed < 46 and not any(step[1] == "compare" for step in steps):
                game.compare()
                steps.append([round(elapsed, 2), "compare"])
        if elapsed < args.seconds + 3:
            return task.cont

        arr = np.asarray(rows, dtype=np.float64)
        slow = np.sort(arr)[-max(1, math.ceil(.01 * len(arr))):]
        output = {
            "status": "passed" if "intel" in game.adapter.lower() else "failed",
            "label": args.label, "source": str(args.source.resolve()),
            "preset": main.PRESETS[args.preset], "size": [game.win.getXSize(), game.win.getYSize()],
            "adapter": game.adapter, "driver": game.win.getGsg().getDriverVersion(),
            "cpu": game.cpu, "frames": len(arr), "duration_s": float(arr.sum() / 1000),
            "mean_fps": float(1000 / arr.mean()), "one_percent_low_fps": float(1000 / slow.mean()),
            "frame_p50_p95_p99_ms": np.percentile(arr, [50, 95, 99]).tolist(),
            "max_frame_ms": float(arr.max()), "stalls_over_30ms": stalls,
            "steps": steps,
            "actors": {"pedestrians": len(game.actors.walkers), "mission_contacts": len(game.actors.contacts),
                       "traffic": len(game.actors.traffic),
                       "traffic_wheel_rigs": sum(len(car.getPythonTag('wheel_rigs')) for car, *_ in game.actors.traffic)},
            "components": {key: quantiles(value) for key, value in samples.items()},
            "gc_pause_ms": quantiles(gc_pauses),
            "note": "Selective Python timings are sampled in-process; do not sum overlapping component totals. Renderer/driver/GPU work is not attributed."
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(output, indent=2), encoding="utf-8")
        print(json.dumps(output), flush=True)
        gc.callbacks.remove(gc_probe)
        game.userExit()
        return task.done

    game.taskMgr.add(drive, "profile traversal inputs", sort=19)
    game.taskMgr.add(measure, "profile visible frame intervals", sort=55)
    game.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--preset", type=int, choices=range(3), default=1)
    parser.add_argument("--label", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=60)
    opts = parser.parse_args()
    opts.source = opts.source.resolve()
    opts.out = opts.out.resolve()
    try:
        run(opts)
    except Exception:
        opts.out.parent.mkdir(parents=True, exist_ok=True)
        opts.out.write_text(json.dumps({"status": "failed", "error": traceback.format_exc()}, indent=2), encoding="utf-8")
        raise
