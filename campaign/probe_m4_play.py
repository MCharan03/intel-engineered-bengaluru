"""M4 gameplay probe on a genuinely new campaign save.

Drives the production input path (the same "e" / "e-up" events the keyboard
generates) and prints the interaction state, blockage, drain capacity and
simulated depth. Verifies:
  * a fresh campaign starts with no equipment and shows none
  * the tool rack grants the rake and sack
  * one drain needs four rake strokes (100/75/50/25/0 %)
  * cleaning raises drain capacity and lowers simulated depth
  * garbage pickup, carry and bin disposal use the throw path
"""
import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

# Isolated save so a real player profile is never touched.
TMP = Path(tempfile.mkdtemp(prefix="m4probe_"))
os.environ["LOCALAPPDATA"] = str(TMP)

sys.path.insert(0, str(Path(__file__).resolve().parent))

import main as game_main
import campaign_core

game_main.settings = lambda: (0, 0.12)
game = game_main.Game(argparse.Namespace(verify=False))
game.verify = True
cg = game.campaign_game

print("FRESH SAVE", json_save := (campaign_core.SAVE), flush=True)
print("start unlocked", game.campaign.save.unlocked, "credits", game.campaign.save.credits, flush=True)
game.start_mission_flow("m1")
game.begin_play_from_intro()

rt = game.campaign.runtime
print("phase", rt.phase, "owned", cg._available_tools(), flush=True)
print("tool visible at start:",
      {t: (not m.isHidden()) for t, m in cg.tool_models.items()}, flush=True)

steps = []


def step(label, action, hold=0.0, teleport=None):
    steps.append([label, action, hold, teleport])


step("go to rack", None, 0, (6.4, -26.2))
step("collect rack", "hold", 2.2)
step("go to drain d1", None, 0, (4.61, -12.0))
step("rake stroke 1", "hold", 2.8)
step("rake stroke 2", "hold", 2.8)
step("rake stroke 3", "hold", 2.8)
step("rake stroke 4", "hold", 2.8)
step("go to waste w1", None, 0, (6.8, -16.4))
step("pick up waste", "hold", 1.6)
step("go to bin", None, 0, (7.6, -18.6))
step("deposit waste", "hold", 1.6)
step("report", None, 0)

index = -1
phase = "idle"
t0 = time.monotonic()
deadline = t0 + 5


def report(tag):
    rt = game.campaign.runtime
    c = rt.counters
    print(f"[{tag}] tool={cg.current_tool} owned={cg._available_tools()} "
          f"state={cg.controller.state} kind={cg.controller.kind} "
          f"blockage={game.campaign.blockage('d1'):.0%} "
          f"capacity={game.campaign.drain_capacity():.0%} "
          f"drains={c.get('drains', 0)} carrying={c.get('carrying', 0)} "
          f"deposited={c.get('waste_deposited', 0)} "
          f"depth={cg.zone.depth:.3f} removed={cg.zone.removed_m3:.1f} "
          f"tool_shown={ {t: (not m.isHidden()) for t, m in cg.tool_models.items() if not m.isHidden()} }",
          flush=True)


def control(task):
    global index, phase, t0, deadline
    now = time.monotonic()
    if index < 0:
        index = 0
        label, action, hold, tp = steps[0]
        t0 = now
        deadline = now + 1.0
        if tp:
            game.actors.teleport(tp[0], tp[1], 0)
        print("STEP", label, flush=True)
        report(label)
        return task.cont
    label, action, hold, tp = steps[index]
    if action == "hold" and phase == "idle":
        game.messenger.send("e")
        phase = "holding"
        t0 = now
        deadline = now + hold
        print("STEP", label, "(holding)", flush=True)
    if phase == "holding" and now >= deadline:
        game.messenger.send("e-up")
        phase = "idle"
        report(label)
        index += 1
        if index >= len(steps):
            game.taskMgr.remove("probe")
            game.userExit()
            return task.done
        nxt = steps[index]
        print("STEP", nxt[0], flush=True)
        if nxt[3]:
            game.actors.teleport(nxt[3][0], nxt[3][1], 0)
        deadline = now + (nxt[2] if nxt[1] == "hold" else .4)
        if nxt[1] == "report":
            report(nxt[0])
            index += 1
        return task.cont
    if phase == "idle" and now >= deadline:
        index += 1
        if index >= len(steps):
            game.taskMgr.remove("probe")
            game.userExit()
            return task.done
        nxt = steps[index]
        print("STEP", nxt[0], flush=True)
        report(nxt[0])
        if nxt[3]:
            game.actors.teleport(nxt[3][0], nxt[3][1], 0)
        deadline = now + (nxt[2] if nxt[1] == "hold" else .4)
    return task.cont


game.taskMgr.add(control, "probe", sort=55)
game.run()
print("done", flush=True)
