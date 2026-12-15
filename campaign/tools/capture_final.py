"""B7 final evidence capture at 1600 x 900.

Reuses the validated visible-window replay but writes only to
evidence/bengaluru/final, so B4 and B5 evidence is preserved.
"""
import json
import os
import time
from pathlib import Path

from panda3d.core import Filename

os.environ["B5_EXTERNAL_CAPTURE"] = "1"

import main as game_main

# Intel Balanced preset: 1600 x 900, the size the performance report uses.
game_main.settings = lambda: (1, .65)

from verify_game import Replay  # noqa: E402


class FinalReplay(Replay):
    def __init__(self, game):
        super().__init__(game)
        self.final = Path("evidence/bengaluru/final")
        self.final.mkdir(parents=True, exist_ok=True)
        self.extras = set()
        self.log = []

    def save(self, name):
        game = self.g
        game.graphicsEngine.renderFrame()
        path = self.final / (name + ".png")
        game.win.saveScreenshot(Filename.fromOsSpecific(str(path.resolve())))
        self.log.append(name)

    def vehicle_shot(self, index, name):
        game = self.g
        car = game.actors.traffic[index][0]
        point = car.getPos(game.render)
        game.camera.setPos(point.x + 4.2, point.y - 3.4, point.z + 2.0)
        game.camera.lookAt(point.x, point.y, point.z + 0.85)
        self.save(name)
        game.actors.has_camera = False

    def capture(self, name):
        self.save(name)
        if name == "protagonist-closeup" and "map" not in self.extras:
            self.extras.add("map")
            self.g.map_view()
            self.save("district-map")
            self.g.close_map()
        if name == "protagonist-running" and "vehicles" not in self.extras:
            self.extras.add("vehicles")
            self.vehicle_shot(0, "vehicle-bus")
            self.vehicle_shot(1, "vehicle-auto")
        if name == "06-restored" and "ending" not in self.extras:
            self.extras.add("ending")

    def run(self, task):
        result = super().run(task)
        return result


def main():
    import argparse
    started = time.perf_counter()
    game = game_main.Game(argparse.Namespace(verify=False))
    game.verify = True
    replay = FinalReplay(game)
    game.replay = replay
    game.taskMgr.add(replay.tick, "record traversal", sort=55)

    def finish(task):
        if game.mode == "menu" and game.scene_time > 1:
            pass
        return task.cont

    game.run()
    (Path("evidence/bengaluru/final") / "capture-log.json").write_text(
        json.dumps(dict(shots=replay.log, size=[game.win.getXSize(), game.win.getYSize()],
                        adapter=game.adapter, events=replay.steps,
                        seconds=round(time.perf_counter() - started, 1)), indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
