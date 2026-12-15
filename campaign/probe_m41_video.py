"""M4.1 gameplay demonstration capture: a scripted tour of all three districts.

Writes JPEG frames to evidence/campaign_m41/video_frames/. Encode them with
tools/encode_m41_video.py (system Python + OpenCV).
"""
import argparse
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="m41vid_"))
os.environ["LOCALAPPDATA"] = str(TMP)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import main as game_main
from panda3d.core import Filename

OUT = Path(__file__).resolve().parent / "evidence" / "campaign_m41" / "video_frames"
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True, exist_ok=True)

game_main.settings = lambda: (0, 0.0)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
game.campaign.save.unlocked = ["m1", "m2", "m3"]
game.campaign.save.owned_tools = ["rake", "collector", "scanner", "shovel", "pump", "barricades"]

# (mission, x, y, heading, seconds, caption)
TOUR = [
    ("m1", 6.8, -30.0, 0.0, 7.0),
    ("m1", 4.6, -14.0, 0.0, 7.0),
    ("m1", 0.0, -2.0, 0.0, 7.0),
    ("m1", 22.6, 4.0, 180.0, 7.0),
    ("m1", 22.6, 20.0, 90.0, 6.0),
    ("m1", 0.0, 22.0, 270.0, 6.0),
    ("m2", 0.0, 50.0, 180.0, 7.0),
    ("m2", 0.0, 20.0, 180.0, 7.0),
    ("m2", 5.4, -22.0, 90.0, 7.0),
    ("m2", 0.0, -30.0, 180.0, 7.0),
    ("m2", -30.0, 0.0, 270.0, 7.0),
    ("m2", -34.0, 24.0, 180.0, 6.0),
    ("m3", 0.0, 50.0, 180.0, 7.0),
    ("m3", 0.0, 30.0, 180.0, 7.0),
    ("m3", 0.0, 4.0, 180.0, 7.0),
    ("m3", 5.5, 4.0, 200.0, 7.0),
    ("m3", 31.0, 10.0, 180.0, 7.0),
    ("m3", 0.0, 40.0, 180.0, 6.0),
]

state = {"i": 0, "t": 0.0, "frame": 0, "acc": 0.0, "mission": None, "from": None}
FPS = 12.0


def tick(task):
    dt = min(0.08, game.clock.getDt())
    if state["i"] >= len(TOUR):
        print("video frames:", state["frame"], flush=True)
        game.userExit()
        return task.done
    mission, tx, ty, th, dur = TOUR[state["i"]]
    if mission != state["mission"]:
        game.start_mission_flow(mission)
        game.begin_play_from_intro()
        game.storm = game.campaign.mission().storm
        state["mission"] = mission
        state["from"] = (tx, ty, th)
        state["t"] = 0.0
        game.actors.camera_distance = 4.6
        game.actors._cam_pitch = 8.0
        return task.cont
    state["t"] += dt
    f = min(1.0, state["t"] / dur)
    fx, fy, fh = state["from"]
    x = fx + (tx - fx) * f
    y = fy + (ty - fy) * f
    game.actors.player.root.setPos(x, y, game.world.ground_z(x, y))
    game.actors.heading = th
    game.actors._player_heading = th
    game.actors.player.root.setH(th)
    game.actors.has_camera = False
    state["acc"] += dt
    if state["acc"] >= 1.0 / FPS:
        state["acc"] = 0.0
        path = OUT / ("frame%05d.jpg" % state["frame"])
        game.win.getScreenshot().write(Filename.fromOsSpecific(str(path)))
        state["frame"] += 1
    if f >= 1.0:
        state["i"] += 1
        if state["i"] < len(TOUR):
            nxt = TOUR[state["i"]]
            if nxt[0] == mission:
                state["from"] = (tx, ty, th)
                state["t"] = 0.0
    return task.cont




game.taskMgr.add(tick, "m41 video", sort=70)
game.run()
