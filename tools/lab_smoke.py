"""B6 laboratory smoke check.

`--science` measures the OpenVINO devices without opening a window.
`--ui` opens the real window, drives the Intelligence Centre, saves screenshots
and exits. Every printed number comes from the current run.
"""
import argparse
import json
import time
from pathlib import Path

from panda3d.core import Filename


def science_only():
    import science
    import technology
    report = {}
    for device in technology.device_options():
        measured = technology.measure_inference(device, (), 180.0)
        report[device] = dict(full_name=measured["full_name"],
                              compile_ms=measured["compile_ms"],
                              cold_ms=measured["cold_ms"],
                              median_ms=measured["median_ms"],
                              p95_ms=measured["p95_ms"],
                              self_consistency_m=measured["self_consistency_m"])
    print(json.dumps(report, indent=2), flush=True)


def ui_check(out=Path("evidence/bengaluru/b6"), device=None):
    from main import Game
    out.mkdir(parents=True, exist_ok=True)
    game = Game(argparse.Namespace(verify=False))
    game.verify = True
    game.begin()
    state = dict(t=time.perf_counter(), phase=0, shots=[], errors=[])

    def shot(name):
        game.graphicsEngine.renderFrame()
        path = out / (name + ".png")
        game.win.saveScreenshot(Filename.fromOsSpecific(str(path.resolve())))
        state["shots"].append(str(path))

    def drive(task):
        now = time.perf_counter()
        elapsed = now - state["t"]
        try:
            centre = game.tech_centre
            if state["phase"] == 0 and elapsed > 2.0:
                shot("01-field")
                game.tech()
                assert game.mode == "tech", game.mode
                centre = game.tech_centre
                assert centre is not None and centre.open
                if device and device in centre.devices:
                    centre.device = device
                    centre.app.device = device
                state["phase"] = 1
                shot("02-centre")
                centre.key("r")
            elif centre is not None and state["phase"] == 1 and not centre.job and centre.result:
                shot("03-analysis" if centre.device == "CPU" else "03-analysis-gpu")
                paired = centre.result["paired"]
                state["snap"] = dict(device=centre.device,
                                     devices=list(centre.devices),
                                     full_name=centre.telemetry["full_name"],
                                     warm_median_ms=centre.telemetry["median_ms"],
                                     warm_p95_ms=centre.telemetry["p95_ms"],
                                     compile_ms=centre.telemetry["compile_ms"],
                                     cold_ms=centre.telemetry["cold_ms"],
                                     runs=centre.telemetry["runs"],
                                     land_mae_m=paired["forecast"]["mae_m"],
                                     peak_baseline_cm=100*paired["baseline"]["peak_m"],
                                     peak_improved_cm=100*paired["improved"]["peak_m"],
                                     solver_ms=paired["simulation_ms"])
                centre.key("l")
                centre.key("7")
                state["phase"] = 2
                state["wait"] = now
            elif centre is not None and state["phase"] == 2 and not centre.job and "drain" in centre.funded:
                shot("04-sandbox")
                centre.key("6")
                shot("05-model")
                centre.key("6")
                centre.key("0")
                centre.start_demo()
                shot("06-demo")
                state["phase"] = 3
                state["wait"] = now
            elif centre is not None and state["phase"] == 3 and not centre.job and elapsed > 1.0:
                centre.stop_demo()
                centre.leave()
                assert game.mode == "play", game.mode
                shot("07-return-field")
                summary = dict(state["snap"])
                summary.update(adapter=game.adapter, cpu=game.cpu,
                               story_budget=game.state.budget,
                               sandbox_spent=centre.spent,
                               mode_after_exit=game.mode,
                               shots=state["shots"],
                               seconds=round(elapsed, 2))
                (out / "lab-smoke.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
                print(json.dumps(summary, indent=2), flush=True)
                game.userExit()
                return task.done
            if elapsed > 150:
                raise TimeoutError(("smoke timeout", state["phase"]))
            return task.cont
        except SystemExit:
            raise
        except BaseException as error:
            import traceback
            traceback.print_exc()
            (out / "lab-smoke-failure.txt").write_text(traceback.format_exc())
            import os
            os._exit(2)

    game.taskMgr.add(drive, "laboratory smoke", sort=90)
    game.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--science", action="store_true")
    parser.add_argument("--ui", action="store_true")
    parser.add_argument("--device")
    args = parser.parse_args()
    if args.ui:
        ui_check(device=args.device)
    else:
        science_only()
