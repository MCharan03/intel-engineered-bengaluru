"""M4 character inspection probe.

Boots the real game, freezes the engineer at a clear spot and renders
front / side / rear views plus every interaction pose, close range, from a
fixed camera. Also prints measured hand and grip geometry so the contact can
be checked numerically as well as visually.

    ../runtime/python.exe probe_m4_char.py
"""
import argparse
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import main as game_main
from panda3d.core import Vec3

OUT = Path(__file__).resolve().parent / "evidence" / "campaign_m4" / "character"
OUT.mkdir(parents=True, exist_ok=True)

game_main.settings = lambda: (0, 0.12)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
cg = game.campaign_game
game.mode = "play"

# Own the whole kit so every tool model exists for the shots.
if game.campaign.runtime is None:
    game.campaign_game.start_mission("m1")
rt = game.campaign.runtime
rt.phase = "INTRO"   # freeze the campaign tick; we drive poses directly
rt.counters.update(has_rake=True, has_collector=True, has_shovel=True,
                   has_pump=True, has_barricades=True)
game.campaign.state = "INTRO"

game.actors.teleport(0.0, -6.0, 0.0)
actors = game.actors
# Stop the game's own follow camera from overwriting the inspection camera.
actors.move = lambda dt: None
prot = actors.player

SHOTS = [
    # label, pose name, t, camera azimuth (deg), distance, aim height
    ("00-face", None, 0.0, 0, 0.85, 1.45),
    ("01-idle-front", None, 0.0, 0, 2.55, 0.95),
    ("02-idle-side", None, 0.0, 90, 2.55, 0.95),
    ("03-idle-rear", None, 0.0, 180, 2.55, 0.95),
    ("04-walk", None, 0.0, 45, 2.7, 0.95),
    ("05-crouch", "crouch", 1.0, 55, 2.3, 0.85),
    ("06-bend-forward", "bend", 1.0, 90, 2.5, 0.85),
    ("07-pickup-low", "pickup", 0.45, 60, 2.4, 0.75),
    ("08-pickup-lift", "pickup", 0.68, 60, 2.4, 0.95),
    ("09-rakework-a", "rakework", 0.20, 60, 2.6, 0.85),
    ("10-rakework-b", "rakework", 0.70, 60, 2.6, 0.85),
    ("11-shovelwork", "shovelwork", 0.30, 60, 2.6, 0.85),
    ("12-carry-bag", "carry_bag", 0.0, 40, 2.6, 0.95),
    ("13-carry-pump", "carry_pump", 0.0, 40, 2.7, 0.95),
    ("14-put-down-pump", "put_down_pump", 0.75, 60, 2.5, 0.80),
    ("15-throw-windup", "throw", 0.38, 70, 2.6, 1.05),
    ("16-throw-release", "throw", 0.70, 70, 2.6, 1.05),
    ("17-scan", "scan", 0.9, 50, 2.3, 1.15),
    ("18-barricade", "barricade", 0.85, 60, 2.5, 0.85),
]

TOOL_FOR = {
    "rakework": "rake", "shovelwork": "shovel", "carry_tool": "rake",
    "scan": "scanner", "carry_pump": "pump",
}

state = {"index": -1, "t": 0.0, "captured": False}
start = time.perf_counter()


def set_shot(label, pose_name, t, az, dist, aim_z):
    for tool, model in cg.tool_models.items():
        model.hide()
    if pose_name in TOOL_FOR:
        tool = TOOL_FOR[pose_name]
        cg.current_tool = tool
        cg.tool_models[tool].show()
    else:
        cg.current_tool = None
    if pose_name is None:
        prot.clear_action()
    else:
        prot.set_action(__import__("protagonist").action_pose(pose_name, t),
                        1.0, legs=True)
    # settle the smoothing so the shot shows the final pose
    for _ in range(28):
        prot.set_locomotion(0.0)
        prot.step(1 / 30.0)
    cg.align_held_tools()
    a = math.radians(az)
    p = actors.position
    cam = game.camera
    cam.setPos(p.x + math.sin(a) * dist, p.y + math.cos(a) * dist,
               game.world.ground_z(p.x, p.y) + aim_z + 1.05)
    cam.lookAt(p.x, p.y, game.world.ground_z(p.x, p.y) + aim_z)
    return label


def control(task):
    state["t"] += globalClock.getDt()
    if state["t"] < 0.45:
        return task.cont
    if state["index"] + 1 >= len(SHOTS):
        game.taskMgr.remove("probe")
        game.userExit()
        return task.done
    state["index"] += 1
    state["t"] = 0.0
    state["captured"] = False
    set_shot(*SHOTS[state["index"]])
    return task.cont


def capture(task):
    if state["index"] < 0 or state["captured"] or state["t"] < 0.30:
        return task.cont
    shot = SHOTS[state["index"]]
    label = shot[0]
    path = OUT / (label + ".png")
    from panda3d.core import Filename
    image = game.win.getScreenshot()
    ok = image.write(Filename.fromOsSpecific(str(path)))
    print("  wrote", path.name, ok, path.exists(), flush=True)
    # measurements
    ref = game.render
    hr = actors.hand_r.getPos(ref)
    hl = actors.hand_l.getPos(ref)
    ground = game.world.ground_z(actors.position.x, actors.position.y)
    tool = cg.current_tool
    grip = ""
    if tool and tool in cg.tool_models:
        model = cg.tool_models[tool]
        if not model.isHidden():
            gp = model.getPos(ref)
            local_head = Vec3(0, 0, -1.06 if tool == "rake" else -1.20)
            head = ref.getRelativePoint(model, local_head)
            grip = (f"grip_err={(gp - hr).length():.3f}m "
                    f"head_z={head.z - ground:+.2f} head_fwd={(head - hr).length():.2f}")
            head = model.getPos(ref) + model.getQuat(ref).getForward() * 0.0
    print(f"SHOT {label:18s} handR_z={hr.z - ground:+.3f} handL_z={hl.z - ground:+.3f} "
          f"hand_gap={(hr - hl).length():.3f} {grip} "
          f"head_y_offset={prot.head.getPos(ref).z - ground:.2f}", flush=True)
    state["captured"] = True
    return task.cont


game.taskMgr.add(control, "probe", sort=60)
game.taskMgr.add(capture, "probe-capture", sort=61)
game.run()
print("done in", round(time.perf_counter() - start, 1), "s")
