"""B9 visual acceptance capture in a visible window.

Drives the real game with the same key messages the keyboard sends and saves
one screenshot per screen state into ``evidence/bengaluru/b9``. The pointer is
never warped and no save file is written.
"""
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from panda3d.core import Filename  # noqa: E402

from main import Game  # noqa: E402

OUT = ROOT / "evidence" / "bengaluru" / "b9"


class Driver:
    def __init__(self, game):
        self.g = game
        OUT.mkdir(parents=True, exist_ok=True)
        for old in OUT.glob("*.png"):
            old.unlink()
        g = game
        send = g.messenger.send
        self.plan = [
            (1.0, None, None),
            (0.2, lambda: g.skip(), None),                 # opening -> menu
            (1.0, None, "00-main-menu"),
            (0.2, lambda: g.number(1), None),              # new story
            (1.4, None, "01-normal-exploration"),
            (0.2, lambda: send("w"), None),
            (1.2, None, "02-walking"),
            (0.2, lambda: send("shift"), None),
            (1.0, None, "03-running"),
            (0.2, lambda: (send("shift-up"), send("w-up")), None),
            (0.2, lambda: send("arrow_left"), None),
            (0.6, lambda: send("arrow_left-up"), "04-turning"),
            (0.2, lambda: g.actors.teleport(6.4, -3.6, 0), None),
            (0.4, lambda: g.use(), None),                  # Meera dialogue
            (0.7, None, "05-npc-dialogue"),
            (0.2, lambda: g.scan(), None),                 # engineering vision
            (0.6, None, "06-engineering-vision"),
            (0.2, lambda: g.use(), None),                  # analysis panel
            (0.6, None, "07-engineering-analysis"),
            (0.2, lambda: g.number(1), None),              # fund works
            (1.6, None, "08-construction"),
            (3.2, None, None),                             # repair returns to play
            (0.2, lambda: (send("w"), None)[1], None),
            (1.6, None, "09-monsoon"),
            (0.2, lambda: send("w-up"), None),
            (0.3, lambda: g.map_view(), None),
            (0.8, None, "10-full-map"),
            (0.2, lambda: g.escape(), None),
            (0.4, lambda: g.tech(), None),
            (1.6, None, "11-technology-centre"),
            (0.2, lambda: g.escape(), None),
            (0.8, lambda: g.compare(), None),
            (0.7, None, "12-two-futures"),
        ]
        self.index = 0
        self.next_at = 0.0
        self.done = False

    def shot(self, name):
        g = self.g
        g.graphicsEngine.renderFrame()
        path = OUT / (name + ".png")
        if not g.win.saveScreenshot(Filename.fromOsSpecific(str(path))):
            raise RuntimeError("screenshot failed: " + str(path))
        print("B9 CAPTURE", name, flush=True)

    def tick(self, task):
        if self.done:
            return task.done
        if task.time < self.next_at:
            return task.cont
        if self.index >= len(self.plan):
            self.done = True
            self.next_at = task.time + 0.5
            return task.cont
        wait, action, name = self.plan[self.index]
        if action:
            try:
                action()
            except Exception as error:  # keep the visible run alive for evidence
                print("B9 ACTION FAILED", self.index, type(error).__name__, error, flush=True)
        if name:
            self.shot(name)
        self.index += 1
        self.next_at = task.time + wait
        if self.index >= len(self.plan):
            self.next_at = task.time + 0.4
            self.done = True
        return task.cont


def main():
    parser = SimpleNamespace(verify=False)
    game = Game(parser)
    # Suppress mouse capture/warping during the scripted run; key messages still
    # drive the controller. No save file is written while verifying.
    game.verify = True
    game.actors.capture = lambda on: None
    driver = Driver(game)
    game.taskMgr.add(driver.tick, "b9 capture", sort=60)

    def finish(task):
        if driver.done and task.time >= driver.next_at + 0.2:
            print("B9 CAPTURE COMPLETE", flush=True)
            game.userExit()
            return task.done
        return task.cont

    game.taskMgr.add(finish, "b9 finish", sort=61)
    game.run()


if __name__ == "__main__":
    main()
