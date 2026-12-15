"""M4 pose correction.

Sign conventions for this rig (verified with probe_m4_char):
  * chest/spine pitch NEGATIVE = fold forward (the M3 rig was backwards)
  * shoulder pitch POSITIVE   = swing the arm forward from the chest
  * elbow pitch POSITIVE      = bend the forearm up/forward
  * knee pitch NEGATIVE       = shin swings back (a real knee bend)
  * hip/thigh pitch POSITIVE  = leg swings forward
Long tools (rake, shovel) now hang BELOW the grip, so the top hand holds the
end of the handle and the working head reaches the ground.
"""
from pathlib import Path

# ------------------------------------------------ tool models: head below grip
p = Path(__file__).with_name("campaign_world.py")
src = p.read_text(encoding="utf8")
src = src.replace('''    if tool == "rake":
        # Handle up from grip, head bar at far end, steel teeth.
        m.box(0, 0, .55, .045, .045, 1.10, "8a6a45")
        m.box(0, 0, 1.12, .05, .07, .10, "6e5638")          # grip cap joint
        m.box(0, .02, -.28, .44, .035, .045, "9aa0a4")      # head bar (working end below grip)        m.box(0, 0, -.30, .44, .035, .045, "9aa0a4")
        for i in range(6):
            x = -.175 + i * .07
            m.box(x, 0, -.42, .022, .022, .20, "c8ccd0")''',
'''    if tool == "rake":
        # Grip is at the TOP of the handle; the head hangs below so the top
        # hand holds the shaft end as a real rake is held.
        m.box(0, 0, .02, .05, .05, .10, "6e5638")            # grip cap
        m.box(0, 0, -.66, .045, .045, 1.30, "8a6a45")        # shaft down
        m.box(0, .02, -1.31, .46, .035, .05, "9aa0a4")       # head bar
        for i in range(6):
            x = -.18 + i * .072
            m.box(x, 0, -1.42, .022, .022, .18, "c8ccd0")''')
src = src.replace('''    elif tool == "shovel":
        m.box(0, 0, .50, .04, .04, 1.00, "8a6a45")          # shaft up from grip
        m.box(0, 0, 1.02, .17, .05, .05, "6e5638")          # D-handle crossbar
        m.box(0, 0, -.20, .05, .05, .36, "7a7f84")          # socket
        m.box(0, .05, -.48, .30, .26, .035, "9aa0a4")       # blade
        m.box(0, .16, -.48, .26, .05, .03, "7a7f84")        # blade lip''',
'''    elif tool == "shovel":
        m.box(0, 0, .04, .17, .05, .06, "6e5638")           # D-handle at grip
        m.box(0, 0, -.58, .04, .04, 1.20, "8a6a45")         # shaft down
        m.box(0, 0, -1.22, .05, .05, .30, "7a7f84")         # socket
        m.box(0, .06, -1.44, .30, .28, .035, "9aa0a4")      # blade
        m.box(0, .19, -1.50, .26, .05, .03, "7a7f84")       # blade lip''')
p.write_text(src, encoding="utf8")

# ------------------------------------------------------- campaign_game tweaks
p = Path(__file__).with_name("campaign_game.py")
src = p.read_text(encoding="utf8")
src = src.replace('''        if model.isEmpty() or not model.isShown():''',
                  '''        if model.isEmpty() or model.isHidden():''')
src = src.replace('''        axis = l - r
        if axis.length() < .10:
            return
        axis.normalize()                      # up the handle toward the left fist''',
'''        axis = r - l
        if axis.length() < .10:
            return
        axis.normalize()          # model +Z = head -> grip, i.e. up the shaft''')
p.write_text(src, encoding="utf8")

# ------------------------------------------------------------------- poses
p = Path(__file__).with_name("protagonist.py")
src = p.read_text(encoding="utf8")
start = src.index("def action_pose(")
src = src[:start] + '''def action_pose(name, t=0.0, carry=""):
    """Return the target pose for an interaction.

    ``t`` is progress through a staged action (0..1) or the stroke phase of a
    work cycle. Every bend is forward: negative pitch on spine/chest folds
    the body toward the ground; the root is never rotated.
    """
    t = max(0.0, min(1.0, float(t)))
    if name == "pickup":
        if t < .30:                       # lower: knees and hips first
            k = ease(t / .30)
            return pose(hz=.10 * k, tLp=30 * k, tRp=28 * k, kL=-40 * k, kR=-38 * k,
                        aL=12 * k, aR=12 * k, sp=-12 * k, cp=-20 * k, hd=14 * k,
                        sLp=16 * k, sRp=14 * k, eL=10, eR=12)
        if t < .58:                       # reach and grip at the object
            k = ease((t - .30) / .28)
            return pose(hz=.22, tLp=54, tRp=50, kL=-74, kR=-70, aL=20, aR=20,
                        sp=-24, cp=-46 - 6 * k, hd=30,
                        sLp=52 + 8 * k, sRp=50 + 8 * k, eL=14, eR=16,
                        sLr=6, sRr=-6, wLr=10, wRr=-10)
        if t < .82:                       # lift the object to waist height
            k = ease((t - .58) / .24)
            return pose(hz=.22 - .16 * k, tLp=54 - 26 * k, tRp=50 - 24 * k,
                        kL=-74 + 34 * k, kR=-70 + 32 * k, aL=20 - 8 * k, aR=20 - 8 * k,
                        sp=-24 + 10 * k, cp=-52 + 26 * k, hd=30 - 16 * k,
                        sLp=60 - 26 * k, sRp=58 - 24 * k,
                        eL=14 + 44 * k, eR=16 + 44 * k,
                        sLr=6, sRr=-6, wLr=10, wRr=-10)
        k = ease((t - .82) / .18)         # stand up holding it
        return pose(hz=.06 * (1 - k), tLp=28 * (1 - k), tRp=26 * (1 - k),
                    kL=-40 * (1 - k), kR=-38 * (1 - k), aL=12 * (1 - k), aR=12 * (1 - k),
                    sp=-14 * (1 - k), cp=-26 * (1 - k), hd=14 * (1 - k),
                    sLp=34 + 8 * k, sRp=34 + 8 * k, eL=58 - 12 * k, eR=60 - 12 * k)
    if name == "carry_bag":
        s = sin(t * 2 * pi)
        # bag hangs from the left fist; the right arm swings a little
        return pose(sLp=4, eL=10, wLr=6, sLr=4,
                    sRp=2 + 12 * s, eR=14 + 6 * s, sp=-3, cp=-2,
                    hz=.006, hy=.01)
    if name == "carry_tool":
        # rake/shovel carried in the right hand, shaft angled back, head clear
        return pose(sRp=10, sRr=-10, eR=26, wR=-6, wRr=-8,
                    sLp=2, eL=12, sp=-4, cp=-3, hz=.008)
    if name == "carry_pump":
        return pose(sLp=38, sRp=38, eL=78, eR=78, sLr=12, sRr=-12,
                    wLr=18, wRr=-18, sLy=-6, sRy=6,
                    sp=-8, cp=-5, hz=.012, hd=6,
                    tLp=8, tRp=8, kL=-10, kR=-10)
    if name == "put_down_pump":
        k = ease(t)
        return pose(hz=.16 * k, tLp=36 * k, tRp=34 * k, kL=-52 * k, kR=-50 * k,
                    aL=16 * k, aR=16 * k, sp=-18 * k, cp=-38 * k, hd=20 * k,
                    sLp=38 + 4 * k, sRp=38 + 4 * k, eL=78 - 30 * k, eR=78 - 30 * k,
                    sLr=12, sRr=-12, wLr=18, wRr=-18)
    if name == "barricade":
        k = ease(t)
        return pose(hz=.18 * k, tLp=40 * k, tRp=36 * k, kL=-56 * k, kR=-52 * k,
                    aL=16 * k, aR=16 * k, sp=-20 * k, cp=-40 * k, hd=22 * k,
                    sLp=42 - 6 * k, sRp=44 - 6 * k, eL=70 - 22 * k, eR=72 - 24 * k)
    if name == "throw":
        if t < .40:                       # wind the arm back
            k = ease(t / .40)
            return pose(sRp=-8 - 54 * k, eR=18 + 62 * k, wRr=-14 * k, sRr=-8 * k,
                        sp=4 * k, cp=3 * k, hd=-4 * k, tRp=-8 * k, kR=-6 * k)
        if t < .62:                       # swing forward
            k = ease((t - .40) / .22)
            return pose(sRp=-62 + 128 * k, eR=80 - 62 * k, wRr=-14 + 14 * k,
                        sp=4 - 16 * k, cp=3 - 8 * k, hd=-4 + 14 * k)
        if t < .78:                       # release
            k = ease((t - .62) / .16)
            return pose(sRp=66 - 6 * k, eR=18 - 4 * k, sp=-12 + 4 * k,
                        cp=-5 + 3 * k, hd=10 + 2 * k)
        k = ease((t - .78) / .22)         # follow through
        return pose(sRp=60 - 44 * k, eR=14 + 8 * k, sp=-8 + 6 * k, hd=12 - 8 * k)
    if name in ("rakework", "shovelwork"):
        s = sin(t * 2 * pi)
        c = cos(t * 2 * pi)
        if name == "rakework":
            # long pull stroke: right hand leads low, left hand above it,
            # both shoulders and elbows drive the shaft
            pull = .5 + .5 * s
            return pose(sp=-14 - 7 * pull, cp=-12 - 8 * pull, hd=16 + 6 * pull,
                        hz=.04 + .03 * pull,
                        tLp=20 + 6 * pull, tRp=8 + 4 * pull,
                        kL=-26 - 8 * pull, kR=-14 - 6 * pull, aL=8, aR=6,
                        sRp=8 + 26 * pull, eR=12 + 26 * pull,
                        sLp=-4 + 40 * pull, eL=30 + 30 * pull,
                        sLr=12, sRr=-12, wRr=-6, wLr=10, sy=-4 * pull)
        lift = .5 + .5 * c           # scoop, lift, twist away
        return pose(sp=-18 - 6 * lift, cp=-14 - 4 * lift, hd=16,
                    hz=.03, tLp=18, tRp=10, kL=-24, kR=-14, aL=8, aR=6,
                    sRp=10 + 30 * lift, eR=16 + 34 * lift,
                    sLp=-2 + 44 * lift, eL=34 + 30 * lift,
                    sLr=12, sRr=-12, wRr=-8, wLr=12, sy=-7 * s)
    if name == "scan":
        k = ease(min(1.0, t * 2.2))
        return pose(sRp=52 * k, eR=20 + 46 * k, wR=-14 * k, sRr=-10 * k,
                    sp=-3, cp=-2, hd=-4 * k, hz=.004)
    if name == "crouch":
        k = ease(t)
        return pose(hz=.16 * k, tLp=34 * k, tRp=34 * k, kL=-52 * k, kR=-52 * k,
                    aL=16 * k, aR=16 * k, sp=-8 * k, cp=-14 * k, hd=10 * k,
                    sLp=14 * k, sRp=14 * k, eL=20 * k, eR=20 * k)
    if name == "bend":
        k = ease(t)
        return pose(sp=-26 * k, cp=-34 * k, hd=24 * k, hz=.04 * k,
                    tLp=16 * k, tRp=14 * k, kL=-22 * k, kR=-20 * k,
                    sLp=24 * k, sRp=22 * k)
    return pose()
'''
p.write_text(src, encoding="utf8")
print("poses and tool grips updated")
