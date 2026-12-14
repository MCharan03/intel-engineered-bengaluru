"""Visible-window frame pacing test. Run one fresh process per sample."""
import argparse
import gc
import json
import math
from pathlib import Path
import sys
import time
import traceback

import numpy as np


def run(args):
    source = args.source.resolve()
    sys.path.insert(0, str(source))
    import main
    original_settings = main.settings
    def preset_settings():
        _, volume = original_settings()
        return args.preset, volume
    main.settings = preset_settings
    game = main.Game(argparse.Namespace(verify=False))
    game.verify = True  # Inhibit user saves; launch and simulate the normal visible game.
    game.begin()
    if args.freeze_gc:
        gc.freeze()
    game.actors.teleport(2, -32)
    game.actors.pitch = 10
    game.messenger.send("w")
    game.proc.cpu_percent()
    rows, usage, stalls = [], [], []
    start = last = usage_stamp = time.perf_counter()
    turnaround = 1
    steps = []
    def drive(task):
        # Inject the same held controls every frame so unrelated desktop key events
        # cannot rotate the camera or release forward motion between samples.
        if game.mode=="play":
            for key in game.actors.keys:
                game.actors.keys[key] = key=="w"
            game.actors.heading = 0 if turnaround==1 else 180
            game.actors.pitch = 10
        return task.cont
    game.taskMgr.add(drive,"matched traversal inputs",sort=19)
    def measure(task):
        nonlocal last, usage_stamp, turnaround
        now = time.perf_counter()
        elapsed = now-start
        if elapsed > 3:
            frame_ms=(now-last)*1000
            rows.append(frame_ms)
            if frame_ms>=30:stalls.append([round(elapsed,3),round(frame_ms,3)])
            if now-usage_stamp >= 1:
                usage.append((game.proc.memory_info().rss/1048576, game.proc.cpu_percent()))
                usage_stamp = now
        last = now
        if args.extended or args.seconds>=60:
            # Long samples reverse within the route so they keep moving during measurement.
            p=game.actors.position
            if (p.y>=68 and turnaround==1) or (p.y<=-30 and turnaround==-1):
                turnaround *= -1
                game.actors.heading = 0 if turnaround==1 else 180
                steps.append([round(elapsed,2),"turn"])
            if 20<elapsed<21 and not any(s[1]=="vision" for s in steps):
                game.scan()
                steps.append([round(elapsed,2),"vision"])
            if 45<elapsed<46 and not any(s[1]=="compare" for s in steps):
                game.compare()
                steps.append([round(elapsed,2),"compare"])
        if elapsed < args.seconds+3:
            return task.cont
        f=np.asarray(rows)
        slow=np.sort(f)[-max(1,math.ceil(.01*len(f))):]
        size=[game.win.getXSize(),game.win.getYSize()]
        expected=list(main.SIZES[args.preset])
        result = dict(status="passed" if size==expected and "intel" in game.adapter.lower() else "failed",
            label=args.label, scenario="extended" if args.extended else "north street", warmup_s=3,
            requested_preset=main.PRESETS[args.preset], requested_size=expected, size=size,adapter=game.adapter,
            api=game.win.getGsg().getDriverVersion(), cpu=game.cpu, frames=len(f),
            duration_s=float(f.sum()/1000), mean_fps=float(1000/f.mean()),
            one_percent_low_fps=float(1000/slow.mean()),
            frame_p50_p95_p99_ms=np.percentile(f,[50,95,99]).tolist(),
            max_frame_ms=float(f.max()),rss_peak_mib=max(u[0] for u in usage),
            process_cpu_mean_pct=float(np.mean([u[1] for u in usage])),
            stalls_over_30ms=stalls,
            start_position=[2,-32],end_position=list(game.actors.position),steps=steps,
            science_error=game.error,model_device=(game.result or {}).get("forecast",{}).get("device"))
        if not args.extended and args.seconds==30 and (abs(game.actors.position.x-2)>.25 or game.actors.position.y<65):
            result.update(status="failed",failure_reason="Unexpected traversal endpoint")
        if game.error or not game.result or abs(game.actors.position.y+32)<1:
            result["status"]="failed"
        args.out.write_text(json.dumps(result,indent=2))
        print(json.dumps(result),flush=True)
        game.userExit()
        return task.done
    game.taskMgr.add(measure,"sample visible frame intervals",sort=55)
    game.run()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--preset",type=int,choices=range(3),required=True)
    parser.add_argument("--label",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--seconds",type=int,default=30)
    parser.add_argument("--extended",action="store_true")
    parser.add_argument("--freeze-gc",action="store_true")
    options=parser.parse_args()
    options.out=options.out.resolve()
    options.out.parent.mkdir(parents=True,exist_ok=True)
    try:
        run(options)
    except Exception:
        options.out.write_text(json.dumps(dict(status="failed",error=traceback.format_exc()),indent=2))
        raise
