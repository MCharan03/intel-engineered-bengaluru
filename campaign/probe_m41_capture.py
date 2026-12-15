"""M4.1 visual capture: one screenshot per district viewpoint (task driven)."""
import argparse
import os
import sys
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="m41cap_"))
os.environ["LOCALAPPDATA"] = str(TMP)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import main as game_main
from panda3d.core import Filename

OUT = Path(__file__).resolve().parent / "evidence" / "campaign_m41"
OUT.mkdir(parents=True, exist_ok=True)

game_main.settings = lambda: (0, 0.0)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
game.campaign.save.unlocked = ["m1", "m2", "m3"]
game.campaign.save.owned_tools = ["rake", "collector", "scanner", "shovel", "pump", "barricades"]

STEPS = [
    ("m1", "market/01-main-street", 4.0, -18.0, 0.0, 9.0, 4.6),
    ("m1", "market/02-side-street", 22.6, 4.0, 180.0, 8.0, 4.4),
    ("m1", "market/03-side-junction", 20.0, 20.0, 90.0, 10.0, 5.0),
    ("m2", "residential/01-main-lane", 0.0, 40.0, 180.0, 9.0, 4.8),
    ("m2", "residential/02-house-gate", 5.4, -18.0, 90.0, 7.0, 4.0),
    ("m2", "residential/03-pump-pocket", 0.0, -24.0, 180.0, 10.0, 5.2),
    ("m2", "residential/04-cross-lane", -30.0, 0.0, 270.0, 8.0, 4.6),
    ("m2", "residential/05-west-lane", -34.0, 24.0, 180.0, 9.0, 4.8),
    ("m3", "underpass/01-approach", 0.0, 44.0, 180.0, 8.0, 4.8),
    ("m3", "underpass/02-under-bridge", 0.0, 10.0, 180.0, 6.0, 4.4),
    ("m3", "underpass/03-basin", 4.0, 2.0, 200.0, 12.0, 5.4),
    ("m3", "underpass/04-diversion", 31.0, 10.0, 180.0, 9.0, 4.8),
    ("m3", "underpass/05-walkway", 11.0, -20.0, 0.0, 7.0, 4.2),
]

state = {"i": 0, "wait": 0, "mission": None}


def tick(task):
    if state["i"] >= len(STEPS):
        game.world.transform("road", True)
        game.actors.teleport(0.0, 40.0, 180.0)
        state["i"] += 1
        if state["i"] > len(STEPS):
            print("capture complete", flush=True)
            game.userExit()
            return task.done
        state["wait"] = 0
        return task.cont
    mission, name, x, y, h, pitch, dist = STEPS[state["i"]]
    if state["wait"] == 0:
        if mission != state["mission"]:
            game.start_mission_flow(mission)
            game.begin_play_from_intro()
            game.storm = game.campaign.mission().storm
            state["mission"] = mission
        game.actors.teleport(x, y, h)
        game.actors.camera_distance = dist
        game.actors._cam_pitch = pitch
        game.actors.has_camera = False
        state["wait"] = 1
        return task.cont
    state["wait"] += 1
    if state["wait"] > 12:
        folder = OUT / name.split("/")[0]
        folder.mkdir(parents=True, exist_ok=True)
        path = (folder / (name.split("/")[1] + ".png")).resolve()
        game.win.getScreenshot().write(Filename.fromOsSpecific(str(path)))
        print("shot", path, flush=True)
        state["i"] += 1
        state["wait"] = 0
    return task.cont


game.taskMgr.add(tick, "m41 capture", sort=60)
game.run()
