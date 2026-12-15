"""Focused probe: hold E at the m2 b2 debris pile; log controller events."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import main as game_main

game_main.settings = lambda: (0, 0.12)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
save = game.campaign.save
save.unlocked = ["m1", "m2", "m3"]
save.owned_tools = ["rake", "collector", "scanner", "shovel", "pump", "barricades"]
save.completed = ["m1"]
import campaign_core
game.campaign = campaign_core.Campaign(save)
game.campaign_game.campaign = game.campaign
game.campaign_game.start_mission("m2")
try:
    game.campaign.begin_play()
except Exception:
    pass
game.mode = "play"
game.campaign_game.current_tool = "rake"
game.campaign_game._refresh_tool_model()
game.actors.teleport(-3.4, 50.0, 0)
game.messenger.send("e")

cg = game.campaign_game
orig_event = cg._controller_event


def logged(ev):
    print("EV", ev, "state", cg.controller.state, "applied", cg.controller.applied,
          "pending", cg._pending_apply.action if cg._pending_apply else None, flush=True)
    return orig_event(ev)


cg._controller_event = logged
started = time.perf_counter()


def control(task):
    if time.perf_counter() - started > 12:
        print("counters:", game.campaign.runtime.counters, flush=True)
        print("controller:", cg.controller.state, cg.controller.fraction, flush=True)
        game.taskMgr.remove("probe-control")
        game.userExit()
    return task.cont


game.taskMgr.add(control, "probe-control", sort=70)
game.run()
