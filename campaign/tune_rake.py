"""Fast pose tuner: build only the protagonist (no world) and report hand and
tool geometry for candidate joint angles, so rake/shovel contact can be
tuned numerically before any screenshot run."""
import sys
from pathlib import Path

from direct.showbase.ShowBase import ShowBase
from panda3d.core import Vec3

sys.path.insert(0, str(Path(__file__).resolve().parent))
from protagonist import Protagonist, pose, KEYS

base = ShowBase(windowType="none")
p = Protagonist(base.render, "tuner")
p.root.setPos(0, 0, 0)


def settle(target, frames=40):
    p.set_locomotion(0.0)
    p.clear_action()
    p.set_action(target, 1.0, legs=True)
    for _ in range(frames):
        p.step(1 / 60.0)


def report(label, target):
    settle(target)
    r = p.hand_r.getPos(base.render)
    l = p.hand_l.getPos(base.render)
    axis = r - l
    length = axis.length()
    axis.normalize()
    head = r - axis * 1.04          # rake head hangs below the grip
    vert = abs(axis.z)
    print(f"{label:22s} R=({r.x:+.2f},{r.y:+0.2f},{r.z:+.2f}) "
          f"L=({l.x:+.2f},{l.y:+.2f},{l.z:+.2f}) gap={length:.2f} "
          f"shaft_vert={vert:.2f} head_z={head.z:+.2f} head_y={head.y:+.2f}")


for sRp in (0, 6, 14, 22):
    for eR in (70, 80, 90):
        for sLp in (30, 40, 50):
            for eL in (0, 10, 20):
                report(f"sR{sRp} eR{eR} sL{sLp} eL{eL}",
                       pose(sp=-16, cp=-16, hd=18, hz=.06,
                            tLp=22, tRp=10, kL=-28, kR=-16, aL=8, aR=6,
                            sRp=sRp, eR=eR, sLp=sLp, eL=eL,
                            sLr=8, sRr=-8, wRr=-6, wLr=10))
