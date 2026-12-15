"""Drive all eight judge demonstration steps and record what actually happened."""
import argparse
import json
import time
from pathlib import Path

from main import Game

OUT = Path("evidence/bengaluru/final/judge-demo-report.json")


def main():
    game = Game(argparse.Namespace(verify=False))
    game.verify = True
    game.begin()
    state = dict(started=time.perf_counter(), phase=0, seen=[], next_press=0.0,
                 errors=[])
    report = {}

    def tick(task):
        elapsed = time.perf_counter() - state["started"]
        centre = game.tech_centre
        if state["phase"] == 0 and elapsed > 1.5:
            game.tech()
            centre = game.tech_centre
            report["adapter"] = game.adapter
            report["devices"] = list(centre.devices)
            report["initial_device"] = centre.device
            centre.start_demo()
            state["phase"] = 1
            state["next_press"] = 0.0
        elif state["phase"] == 1:
            if centre.demo is None:
                state["phase"] = 2
                return task.cont
            if not centre.job and time.perf_counter() >= state["next_press"]:
                step = centre.demo_step
                entry = dict(step=step,
                             device=centre.device,
                             inference_done=centre.telemetry is not None,
                             warm_ms=round(centre.telemetry["median_ms"], 4) if centre.telemetry else None,
                             mae_mm=round(1000 * centre.result["paired"]["forecast"]["mae_m"], 3)
                             if centre.result else None,
                             funded=list(centre.funded),
                             spent=centre.spent,
                             story_budget=game.state.budget,
                             peak_baseline_cm=round(100 * centre.result["paired"]["baseline"]["peak_m"], 2)
                             if centre.result else None,
                             peak_improved_cm=round(100 * centre.result["paired"]["improved"]["peak_m"], 2)
                             if centre.result else None)
                state["seen"].append(entry)
                centre.key("n")
                state["next_press"] = time.perf_counter() + 1.0
        elif state["phase"] == 2:
            report["steps_seen"] = state["seen"]
            report["steps_completed"] = len({row["step"] for row in state["seen"]})
            report["returned_to_lab"] = centre.open and game.mode == "tech"
            centre.start_demo()
            state["phase"] = 3
        elif state["phase"] == 3 and elapsed > 2.0:
            report["restart_works"] = centre.demo_step == 0 and centre.demo is not None
            centre.key("n")
            centre.stop_demo()
            report["skip_returns_to_lab"] = centre.demo is None and centre.open
            centre.key("escape")
            report["returned_to_field"] = game.mode == "play" and not centre.open
            report["story_budget_untouched"] = game.state.budget
            report["sandbox_spent"] = centre.spent
            report["seconds"] = round(time.perf_counter() - state["started"], 1)
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(json.dumps(report, indent=2), encoding="utf8")
            print(json.dumps(report, indent=2), flush=True)
            game.userExit()
            return task.done
        return task.cont

    game.taskMgr.add(tick, "judge demonstration check", sort=95)
    game.run()


if __name__ == "__main__":
    main()
