"""M4 in-game visual probe: rain, wet road, puddles, water edge and the rake
in the engineer's hands during a real production hold on a drain."""
import argparse
import math
import os
import sys
import tempfile
import time
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="m4scene_"))
os.environ["LOCALAPPDATA"] = str(TMP)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import main as game_main
from panda3d.core import Filename

OUT = Path(__file__).resolve().parent / "evidence" / "campaign_m4" / "scene"
OUT.mkdir(parents=True, exist_ok=True)

game_main.settings = lambda: (0, 0.12)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
cg = game.campaign_game

game.start_mission_flow("m1")
game.begin_play_from_intro()
game.actors.teleport(4.0, -15.0, 20)
game.actors.camera_distance = 2.9
game.actors.shoulder = .38
game.actors.pitch = 12

shots = []
started = time.monotonic()
state = {"released": False}


def shot(name):
    image = game.win.getScreenshot()
    image.write(Filename.fromOsSpecific(str(OUT / (name + ".png"))))
    print("SHOT", name, "depth", round(cg.zone.depth, 3),
          "blockage", f"{game.campaign.blockage('d1'):.0%}",
          "tool", cg.current_tool,
          "state", cg.controller.state, flush=True)


def control(task):
    t = time.monotonic() - started
    if t < 1.2:
        return task.cont
    if t > 1.4 and not state.get("dbg"):
        m = cg.tool_models.get("rake")
        pr = game.actors.player
        print("DBG tool_exists", m is not None, "hidden", (m.isHidden() if m is not None else None),
              "worldpos", (m.getPos(game.render) if m is not None else None),
              "action", actors_name(pr), "hand", game.actors.hand_r.getPos(game.render), flush=True)
        state["dbg"] = True
    if not state.get("collected"):
        # grant the rake through the rack interaction counter
        rt = game.campaign.runtime
        rt.counters["has_rake"] = True
        rt.counters["has_collector"] = True
        state["collected"] = True
        cg._refresh_tool_model()
        cg.current_tool = "rake"
        cg._refresh_tool_model()
        game.actors.teleport(4.61, -12.9, 0)
        return task.cont
    if t < 2.0:
        return task.cont
    if not state.get("shot1"):
        shot("01-rain-street")
        state["shot1"] = True
    if t > 2.4 and not state.get("pressed"):
        game.messenger.send("e")
        state["pressed"] = True
    if t > 3.4 and not state.get("shot2"):
        shot("02-rake-contact")
        state["shot2"] = True
    if t > 4.4 and not state.get("shot3"):
        shot("03-rake-mid")
        state["shot3"] = True
    if t > 6.2 and not state.get("shot4"):
        shot("04-drain-cleared")
        state["shot4"] = True
    if t > 8.0:
        game.messenger.send("e-up")
        game.taskMgr.remove("probe")
        game.userExit()
        return task.done
    return task.cont


def actors_name(pr):
    return getattr(pr, "_action", None) is not None


game.taskMgr.add(control, "probe", sort=45)
game.run()
print("done", flush=True)
