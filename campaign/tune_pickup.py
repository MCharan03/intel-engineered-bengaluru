"""Numeric tuning for the pickup squat: print hand height/reach for candidate
postures so the grip lands at ground level in FRONT of the engineer."""
import sys
from pathlib import Path

from direct.showbase.ShowBase import ShowBase

sys.path.insert(0, str(Path(__file__).resolve().parent))
from protagonist import Protagonist, pose

base = ShowBase(windowType="none")
p = Protagonist(base.render, "tuner")

for hz in (0.22, 0.30, 0.36):
    for thigh in (60, 70, 80):
        for cp in (30, 40, 50):
            for sh in (30, 45, 60):
                p.set_locomotion(0.0)
                p.clear_action()
                knee = -(thigh + 18)
                p.set_action(pose(hz=hz, tLp=thigh, tRp=thigh - 4,
                                  kL=knee, kR=knee + 4, aL=-knee * .55, aR=-knee * .55,
                                  sp=-cp * .5, cp=-cp, hd=cp * .8,
                                  sLp=sh, sRp=sh, eL=12, eR=14), 1.0)
                for _ in range(40):
                    p.step(1 / 60.0)
                r = p.hand_r.getPos(base.render)
                if 0.18 < r.z < 0.45 and r.y > 0.20:
                    print(f"hz={hz} thigh={thigh} cp={cp} sh={sh} -> "
                          f"hand=({r.x:+.2f},{r.y:+.2f},{r.z:+.2f})")
