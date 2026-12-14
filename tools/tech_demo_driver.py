"""Scripted NADI laboratory tour for the Intel technology demonstration video.

Every number on screen comes from a real solver or OpenVINO run started here.
The tour lasts about 76 seconds and then exits cleanly.
"""
import argparse
import ctypes
import time

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import main as game_main

# 1280 x 720, the size the 30 fps recorder keeps up with.
game_main.settings = lambda: (0, .65)

from main import Game  # noqa: E402


def run():
    game = Game(argparse.Namespace(verify=False))
    game.verify = True
    state = dict(started=time.perf_counter(), phase=0)

    def step(task):
        elapsed = time.perf_counter() - state["started"]
        centre = game.tech_centre
        if state["phase"] == 0 and elapsed > 1.2:
            game.begin()
            state["phase"] = 1
        elif state["phase"] == 1 and elapsed > 2.6:
            game.tech()
            centre = game.tech_centre
            centre.key("r")
            state["phase"] = 2
        elif centre is None:
            pass
        elif state["phase"] == 2 and elapsed > 12.0:
            centre.key("4")
            state["phase"] = 3
        elif state["phase"] == 3 and elapsed > 22.0:
            centre.key("4")
            state["phase"] = 4
        elif state["phase"] == 4 and elapsed > 30.0:
            centre.key("6")
            state["phase"] = 5
        elif state["phase"] == 5 and elapsed > 40.0:
            centre.key("6")
            centre.key("9")
            state["phase"] = 6
        elif state["phase"] == 6 and elapsed > 52.0:
            centre.key("b")
            state["phase"] = 7
        elif state["phase"] == 7 and elapsed > 58.0:
            centre.key("b")
            centre.key("3")
            state["phase"] = 8
        elif state["phase"] == 8 and elapsed > 70.0:
            centre.key("escape")
            state["phase"] = 9
        elif state["phase"] == 9 and elapsed > 75.0:
            game.userExit()
        return task.cont

    game.taskMgr.add(step, "technology demonstration tour", sort=95)
    game.run()


if __name__ == "__main__":
    run()
