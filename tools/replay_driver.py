"""Run the validated story replay at 1600 x 900 without saving screenshots.

Used for the final gameplay recording. It is DPI aware, so a 1600 x 900 request
gives a 1600 x 900 client area on a scaled Windows desktop.
"""
import argparse
import ctypes
import os

os.environ.setdefault("B5_EXTERNAL_CAPTURE", "1")
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import main as game_main  # noqa: E402

game_main.settings = lambda: (0, .65)

from verify_game import Replay  # noqa: E402
from main import Game  # noqa: E402


class QuietReplay(Replay):
    """The validated replay, with captures disabled so the frame rate stays clean."""

    def capture(self, name):
        self.g.graphicsEngine.renderFrame()


def run():
    game = Game(argparse.Namespace(verify=False))
    game.verify = True
    replay = QuietReplay(game)
    game.replay = replay
    game.taskMgr.add(replay.tick, "record traversal", sort=55)
    game.run()


if __name__ == "__main__":
    run()
