"""M4 protagonist: a municipal flood-response engineer built from articulated
segments on a real joint hierarchy.

Why procedural instead of another imported GLB: the M3 character's skin
weights collapsed the shoulders and elbows (diamond-shaped arms) and its
bind pose did not match the game's forward axis, so every interaction pose
bent the body backwards. Here the mesh is split into rigid segments that
rotate about the same joints a hand-animated character uses (hips, spine,
chest, neck, shoulder, elbow, wrist, hip, knee, ankle). Rigid segments
cannot stretch or collapse, the joint faces are covered by ball sections,
and the hand frame is exact, so held tools sit in the fist by construction.

Everything is authored in metres, character-up = +Z, character-forward =
+Y, character-right = +X, feet at z = 0. Total height 1.78 m.

Public API (used by ``gameplay.Gameplay`` and ``campaign_game``):
    Protagonist(root)                  build the rig
    .root                              movement node (position/heading)
    .hand_r / .hand_l                  hand joint NodePaths (tool parents)
    .set_locomotion(pace)              idle/walk/run target
    .set_action(pose_dict, weight)     interaction pose target
    .step(dt)                          smooth + write joint rotations
"""
from math import sin, cos, pi, radians, degrees, exp

from panda3d.core import (Geom, GeomNode, GeomTriangles, GeomVertexData,
                          GeomVertexFormat, GeomVertexWriter, Vec3, Mat4)


def _linear(hexcode):
    def channel(i):
        v = int(hexcode[i:i + 2], 16) / 255.0
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return channel(0), channel(2), channel(4), 1.0


# Palette: municipal field engineer in a hi-vis vest.
VEST = "e2651f"
VEST_DARK = "b74d13"
BAND = "d9dde0"          # retro-reflective banding
TROUSER = "2c3a4e"
TROUSER_DARK = "22303f"
BOOT = "24282b"
BOOT_SOLE = "171a1c"
SKIN = "a97250"
SKIN_DARK = "8d5c40"
HAIR = "1c1a1c"
GLOVE = "d8c44a"
HELMET = "e8c53c"
HELMET_DARK = "b99a24"
SHIRT = "46607a"


class _Smooth:
    """Small smooth-shaded mesh builder (per-vertex normals for lofts)."""

    def __init__(self):
        self.data = GeomVertexData("segment", GeomVertexFormat.getV3n3c4(), Geom.UHStatic)
        self.pos = GeomVertexWriter(self.data, "vertex")
        self.norm = GeomVertexWriter(self.data, "normal")
        self.col = GeomVertexWriter(self.data, "color")
        self.tris = GeomTriangles(Geom.UHStatic)
        self.n = 0

    def _ring(self, z, rx, ry, dy, n, color, axis="z"):
        base = self.n
        c = _linear(color)
        for i in range(n):
            a = 2 * pi * i / n
            u, v = cos(a), sin(a)
            if axis == "z":
                self.pos.addData3(u * rx, dy + v * ry, z)
                self.norm.addData3(u, v, 0)
            else:  # tube lying along X (for the hand / fist)
                self.pos.addData3(z, dy + u * rx, v * ry)
                self.norm.addData3(0, u, v)
            self.col.addData4(*c)
            self.n += 1
        return base

    def tube(self, rings, color, n=12, cap=True):
        """rings: [(z, rx, ry, dy)] authored downward or upward along local Z."""
        bases = [self._ring(z, rx, ry, dy, n, color) for z, rx, ry, dy in rings]
        for a, b in zip(bases, bases[1:]):
            for i in range(n):
                j = (i + 1) % n
                self.tris.addVertices(a + i, a + j, b + j)
                self.tris.addVertices(a + i, b + j, b + i)
        if cap:
            for base, flip in ((bases[0], True), (bases[-1], False)):
                z, rx, ry, dy = rings[0] if flip else rings[-1]
                cz = z - .015 if flip else z + .015
                center = self.n
                c = _linear(color)
                self.pos.addData3(0, dy, cz)
                self.norm.addData3(0, 0, -1 if flip else 1)
                self.col.addData4(*c)
                self.n += 1
                for i in range(n):
                    j = (i + 1) % n
                    if flip:
                        self.tris.addVertices(base + i, base + j, center)
                    else:
                        self.tris.addVertices(base + j, base + i, center)
        return self

    def ball(self, cx, cy, cz, r, color, rings=6, n=12, squash=1.0):
        bands = []
        for k in range(rings + 1):
            t = -1 + 2 * k / rings
            z = cz + t * r * squash
            rr = r * (1 - t * t) ** .5 or .0001
            bands.append((z, rr, rr, cy))
        prev = None
        c = _linear(color)
        for z, rr, _ry, dy in bands:
            base = self._ring(z, rr, rr, dy, n, color)
            if prev is not None:
                for i in range(n):
                    j = (i + 1) % n
                    self.tris.addVertices(prev + i, prev + j, base + j)
                    self.tris.addVertices(prev + i, base + j, base + i)
            prev = base
        return self

    def box(self, x, y, z, w, d, h, color):
        a, b = w / 2, d / 2
        quads = [
            [(x - a, y - b, z - h / 2), (x + a, y - b, z - h / 2), (x + a, y + b, z - h / 2), (x - a, y + b, z - h / 2)],
            [(x - a, y - b, z + h / 2), (x + a, y - b, z + h / 2), (x + a, y + b, z + h / 2), (x - a, y + b, z + h / 2)],
            [(x - a, y - b, z - h / 2), (x - a, y + b, z - h / 2), (x - a, y + b, z + h / 2), (x - a, y - b, z + h / 2)],
            [(x + a, y - b, z - h / 2), (x + a, y + b, z - h / 2), (x + a, y + b, z + h / 2), (x + a, y - b, z + h / 2)],
            [(x - a, y - b, z - h / 2), (x + a, y - b, z - h / 2), (x + a, y - b, z + h / 2), (x - a, y - b, z + h / 2)],
            [(x - a, y + b, z - h / 2), (x + a, y + b, z - h / 2), (x + a, y + b, z + h / 2), (x - a, y + b, z + h / 2)],
        ]
        c = _linear(color)
        for quad in quads:
            p0, p1, p2 = Vec3(*quad[0]), Vec3(*quad[1]), Vec3(*quad[2])
            nrm = (p1 - p0).cross(p2 - p0)
            nrm.normalize()
            base = self.n
            for p in quad:
                self.pos.addData3(*p)
                self.norm.addData3(nrm.x, nrm.y, nrm.z)
                self.col.addData4(*c)
                self.n += 1
            self.tris.addVertices(base, base + 1, base + 2)
            self.tris.addVertices(base, base + 2, base + 3)
        return self

    def attach(self, parent, name):
        geom = Geom(self.data)
        geom.addPrimitive(self.tris)
        node = GeomNode(name)
        node.addGeom(geom)
        return parent.attachNewNode(node)


# --------------------------------------------------------------- pose model
KEYS = ("hz", "hy", "hp", "hr", "hyaw", "sp", "sr", "sy", "cp", "cr", "cy",
        "np", "ny", "hd", "hdr",
        "sLp", "sLr", "sLy", "eL", "wL", "wLr",
        "sRp", "sRr", "sRy", "eR", "wR", "wRr",
        "tLp", "tLr", "tLy", "kL", "aL",
        "tRp", "tRr", "tRy", "kR", "aR")

LEG_KEYS = ("tLp", "tLr", "tLy", "kL", "aL", "tRp", "tRr", "tRy", "kR", "aR")

BASE = {k: 0.0 for k in KEYS}
# Arms hang with a small natural outward roll, shoulders forward a touch.
BASE.update(sLr=4.0, sRr=-4.0, sLp=2.0, sRp=-2.0, eL=6.0, eR=8.0)


def pose(**kw):
    p = dict(BASE)
    for k, v in kw.items():
        if k in p:
            p[k] = float(v)
    return p


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return {k: a[k] + (b[k] - a[k]) * t for k in KEYS}


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ rig body
class Protagonist:
    HEIGHT = 1.78
    HIP_Z = 0.94
    THIGH = 0.44
    SHIN = 0.44
    UPPER = 0.30
    FORE = 0.27

    def __init__(self, parent, name="field engineer"):
        self.root = parent.attachNewNode(name)
        self.body = self.root.attachNewNode("body")
        self._pose = pose()
        self._target = pose()
        self._action = None
        self._action_weight = 0.0
        self._pace = 0.0
        self.phase = 0.0
        self.carry = ""
        self._build()
        self._apply(self._pose)

    # ---------------------------------------------------------- geometry
    def _node(self, parent, name, pos=(0, 0, 0)):
        n = parent.attachNewNode(name)
        n.setPos(*pos)
        return n

    def _build(self):
        # --- hips / pelvis
        self.hips = self._node(self.body, "hips", (0, 0, self.HIP_Z))
        m = _Smooth()
        m.tube([(-.10, .145, .105, 0), (-.03, .155, .115, 0), (.03, .150, .112, 0),
                (.09, .140, .104, 0)], TROUSER, 14)
        # belt
        m.tube([(.075, .152, .113, 0), (.10, .150, .112, 0)], "2f3a33", 14)
        m.attach(self.hips, "pelvis")

        # --- spine / abdomen
        self.spine = self._node(self.hips, "spine", (0, 0, .08))
        m = _Smooth()
        m.tube([(0, .148, .110, 0), (.07, .138, .102, 0), (.14, .132, .098, 0)],
               SHIRT, 14)
        m.attach(self.spine, "abdomen")

        # --- chest with the hi-vis vest
        self.chest = self._node(self.spine, "chest", (0, 0, .12))
        m = _Smooth()
        m.tube([(0, .132, .098, 0), (.06, .142, .104, 0), (.15, .152, .110, 0),
                (.21, .148, .106, 0), (.26, .116, .090, 0)], SHIRT, 14)
        # vest shell (slightly larger, open front seam suggested by colour)
        m.tube([(.045, .146, .108, 0), (.10, .158, .116, 0), (.18, .162, .119, 0),
                (.232, .150, .110, 0), (.252, .122, .096, 0)], VEST, 14)
        # reflective bands around the vest
        for z in (.112, .180):
            m.tube([(z, .160, .1185, 0), (z + .034, .161, .1195, 0)], BAND, 14)
        # vest shoulder straps / collar
        m.tube([(.245, .135, .105, 0), (.275, .112, .088, 0)], VEST_DARK, 14)
        # small tool pocket + radio on the chest
        m.box(.085, .112, .13, .075, .035, .075, "3a4a42")
        m.box(-.10, .108, .20, .05, .03, .09, "2b3033")
        m.attach(self.chest, "chest and vest")

        # --- neck and head
        self.neck = self._node(self.chest, "neck", (0, 0, .275))
        m = _Smooth()
        m.tube([(0, .052, .048, 0), (.07, .049, .046, 0)], SKIN_DARK, 10)
        m.attach(self.neck, "neck")
        self.head = self._node(self.neck, "head", (0, 0, .065))
        m = _Smooth()
        # skull, jaw, brow and ears
        m.tube([(0, .058, .062, .006), (.035, .079, .083, .010),
                (.09, .086, .090, .008), (.135, .080, .086, .004),
                (.168, .050, .058, 0)], SKIN, 14)
        m.box(0, .097, .056, .034, .026, .028, SKIN)           # nose
        m.box(0, .093, .086, .052, .014, .011, "6f4a36")       # brow line
        for sx in (-.083, .083):
            m.box(sx, .006, .072, .016, .030, .040, SKIN)      # ears
        # mouth line and chin shade so the face reads at third-person range
        m.box(0, .092, .030, .040, .012, .008, "7d4a38")
        m.box(0, .080, .010, .036, .020, .014, SKIN_DARK)
        # hair (short, dark)
        m.tube([(.105, .089, .093, .004), (.140, .086, .091, .002),
                (.170, .045, .055, 0)], HAIR, 14)
        m.box(0, -.005, .128, .150, .150, .045, HAIR)
        # eyes (two dark blocks) so the face reads at third-person range
        for sx in (-.032, .032):
            m.box(sx, .094, .074, .020, .014, .012, "1d1613")
        m.attach(self.head, "head")
        # helmet: shell + brim + ridge
        m = _Smooth()
        m.tube([(.118, .100, .103, .002), (.158, .098, .100, .002),
                (.182, .072, .076, .002), (.190, .034, .036, .002)], HELMET, 14)
        m.box(0, .104, .124, .158, .052, .013, HELMET_DARK)     # peak
        m.box(0, 0, .188, .026, .140, .014, HELMET)             # low ridge
        m.attach(self.head, "helmet")

        # --- arms (mirrored)
        self.arms = {}
        for side, sx in (("L", 1), ("R", -1)):
            sh = self._node(self.chest, "shoulder." + side, (sx * .168, 0, .232))
            m = _Smooth()
            m.ball(0, 0, 0, .056, SHIRT, 5, 12)                 # shoulder cap
            m.tube([(.020, .060, .058, 0), (-.11, .053, .051, 0),
                    (-self.UPPER, .046, .045, 0)], SHIRT, 12)
            m.tube([(-.105, .051, .049, 0), (-.118, .053, .051, 0)], VEST, 12)
            m.tube([(-.235, .043, .042, 0), (-.250, .045, .044, 0)], BAND, 10)
            m.attach(sh, "upper arm " + side)
            el = self._node(sh, "elbow." + side, (0, 0, -self.UPPER))
            m = _Smooth()
            m.ball(0, 0, 0, .048, SKIN, 5, 12)
            m.tube([(0, .048, .047, 0), (-.09, .043, .042, 0),
                    (-self.FORE, .034, .033, 0)], SKIN, 12)
            m.attach(el, "forearm " + side)
            hand = self._node(el, "hand." + side, (0, 0, -self.FORE))
            m = _Smooth()
            # fist: glove, fingers, thumb. Tunnel through the fist runs
            # along local X, so a tool handle sits in the grip exactly.
            m.tube([(0, .034, .030, 0), (-.045, .038, .034, 0),
                    (-.085, .034, .030, 0), (-.10, .020, .018, 0)], GLOVE, 10)
            m.box(0, -.030, -.045, .055, .022, .078, GLOVE)     # fingers wrap
            m.box(sx * .028, .020, -.040, .020, .028, .046, GLOVE)  # thumb
            m.attach(hand, "glove " + side)
            self.arms[side] = (sh, el, hand)
        self.hand_l = self.arms["L"][2]
        self.hand_r = self.arms["R"][2]
        self.torso_joint = self.chest

        # --- legs (mirrored)
        self.legs = {}
        for side, sx in (("L", 1), ("R", -1)):
            hip = self._node(self.hips, "hip." + side, (sx * .095, 0, -.045))
            m = _Smooth()
            m.tube([(0, .092, .092, 0), (-.12, .086, .086, 0),
                    (-self.THIGH, .066, .066, 0)], TROUSER, 12)
            m.tube([(-.30, .070, .070, 0), (-.315, .072, .072, 0)], TROUSER_DARK, 12)
            m.attach(hip, "thigh " + side)
            knee = self._node(hip, "knee." + side, (0, 0, -self.THIGH))
            m = _Smooth()
            m.ball(0, 0, 0, .062, TROUSER, 5, 12)
            m.tube([(0, .062, .062, 0), (-.14, .058, .059, 0),
                    (-self.SHIN, .046, .048, 0)], TROUSER, 12)
            m.attach(knee, "shin " + side)
            ankle = self._node(knee, "ankle." + side, (0, 0, -self.SHIN))
            m = _Smooth()
            m.tube([(0, .048, .050, .002), (-.055, .052, .056, .004),
                    (-.085, .050, .054, .004)], BOOT, 12)
            # boot foot: forward along +Y, sole flush with the ground
            m.tube([(-.085, .050, .115, .045), (-.095, .052, .120, .050)],
                   BOOT_SOLE, 12)
            m.box(0, .050, -.090, .098, .190, .030, BOOT)       # toe box
            m.box(0, .045, -.100, .104, .205, .012, BOOT_SOLE)  # sole
            m.box(0, -.075, -.070, .092, .045, .045, BOOT_SOLE) # heel
            m.attach(ankle, "boot " + side)
            self.legs[side] = (hip, knee, ankle)

    # ------------------------------------------------------------- posing
    def set_locomotion(self, pace):
        self._pace = max(0.0, float(pace))

    def set_action(self, target, weight=1.0, legs=True):
        self._action = target
        self._action_weight = max(0.0, min(1.0, float(weight)))
        self._action_legs = bool(legs)

    def clear_action(self):
        self._action = None
        self._action_weight = 0.0

    def _locomotion_pose(self):
        """Idle / walk / run as one continuous pose blend."""
        pace = self._pace
        self.phase += 0.0  # phase advanced in step()
        p = self.phase * 2 * pi
        move = min(1.0, max(0.0, (pace - .18) / 1.05))
        run = min(1.0, max(0.0, (pace - 3.1) / 1.6))
        swing = 30.0 * move + 12.0 * run
        bend = 44.0 * move + 16.0 * run
        bob = 0.022 * move * cos(2 * p) + 0.006
        out = pose()
        # legs: opposite phase, knee bends only on the swing leg
        for side, ph in (("L", p), ("R", p + pi)):
            s = sin(ph)
            knee = -max(0.0, -s) * bend - 4.0 * move
            out["t" + side + "p"] = swing * s
            out["k" + side] = knee
            out["a" + side] = -(swing * s + knee) * .55
        # arms counter-swing, elbows slightly bent
        out["sLp"] = -swing * .72 * sin(p) + 2.0
        out["sRp"] = -swing * .72 * sin(p + pi) - 2.0
        out["eL"] = 8.0 + 12.0 * move + 6.0 * run
        out["eR"] = 10.0 + 14.0 * move + 6.0 * run
        out["sLr"] = 4.0
        out["sRr"] = -4.0
        # torso lean follows speed (forward = negative pitch on this rig)
        out["sp"] = -3.0 * move - 9.0 * run + 1.4 * sin(2 * p) * move
        out["cp"] = -2.0 * move - 5.0 * run
        out["hp"] = 0.9 * sin(2 * p) * move
        out["hz"] = -bob
        out["hyaw"] = 3.2 * move * sin(p)
        out["sy"] = -2.4 * move * sin(p)
        out["ny"] = 1.2 * move * sin(p)
        return out

    def step(self, dt):
        dt = max(0.0, min(float(dt), .1))
        self.phase = (self.phase + dt * (0.9 + self._pace * .62)) % 1.0
        target = self._locomotion_pose()
        if self._action is not None and self._action_weight > 0.001:
            if getattr(self, "_action_legs", True):
                target = mix(target, self._action, self._action_weight)
            else:
                # Upper-body carry pose: keep the walking legs from the
                # locomotion cycle so the character still strides.
                blended = mix(target, self._action, self._action_weight)
                for k in LEG_KEYS:
                    blended[k] = target[k]
                target = blended
        # smooth toward the target so state changes never snap
        rate = 1 - exp(-13.0 * dt)
        for k in KEYS:
            self._pose[k] += (target[k] - self._pose[k]) * rate
        self._apply(self._pose)

    def _apply(self, p):
        self.body.setZ(-p["hz"] if p["hz"] else 0.0)
        self.body.setY(p["hy"])
        self.hips.setHpr(p["hyaw"], p["hp"], p["hr"])
        self.spine.setHpr(p["sy"], p["sp"], p["sr"])
        self.chest.setHpr(p["cy"], p["cp"], p["cr"])
        self.neck.setHpr(p["ny"], p["np"], 0)
        self.head.setHpr(0, p["hd"], p["hdr"])
        for side in ("L", "R"):
            sh, el, hand = self.arms[side]
            sh.setHpr(p["s" + side + "y"], p["s" + side + "p"], p["s" + side + "r"])
            el.setP(p["e" + side])
            hand.setP(p["w" + side])
            hand.setR(p["w" + side + "r"])
            hip, knee, ankle = self.legs[side]
            hip.setHpr(p["t" + side + "y"], p["t" + side + "p"], p["t" + side + "r"])
            knee.setP(p["k" + side])
            ankle.setP(p["a" + side])

    # --------------------------------------------------------- inspection
    def joint_world(self, side="R", which="hand"):
        if which == "hand":
            return self.arms[side][2].getPos(self.root.getParent())
        if which == "elbow":
            return self.arms[side][1].getPos(self.root.getParent())
        return self.legs[side][2].getPos(self.root.getParent())

    def height(self):
        return self.HEIGHT

    def destroy(self):
        if not self.root.isEmpty():
            self.root.removeNode()


# ------------------------------------------------------------------- actions
def action_pose(name, t=0.0, carry=""):
    """Return the target pose for an interaction.

    ``t`` is progress through a staged action (0..1) or the stroke phase of a
    work cycle. Every bend is forward: negative pitch on spine/chest folds
    the body toward the ground; the root is never rotated.
    """
    t = max(0.0, min(1.0, float(t)))
    if name == "pickup":
        # Squat-and-reach: knees do the work, the spine folds forward, both
        # hands come down IN FRONT of the boots, then the load comes up.
        if t < .30:                       # lower: knees and hips first
            k = ease(t / .30)
            return pose(hz=.19 * k, tLp=38 * k, tRp=36 * k, kL=-50 * k, kR=-48 * k,
                        aL=16 * k, aR=16 * k, sp=-11 * k, cp=-20 * k, hd=16 * k,
                        sLp=26 * k, sRp=24 * k, eL=10, eR=12)
        if t < .58:                       # reach and grip at the object
            k = ease((t - .30) / .28)
            return pose(hz=.36, tLp=70, tRp=66, kL=-88, kR=-84, aL=-38, aR=-36,
                        sp=-20, cp=-40, hd=30,
                        sLp=56 + 6 * k, sRp=54 + 6 * k, eL=12, eR=14,
                        sLr=6, sRr=-6, wLr=8, wRr=-8)
        if t < .82:                       # stand up with the load at the waist
            k = ease((t - .58) / .24)
            return pose(hz=.36 - .27 * k, tLp=70 - 44 * k, tRp=66 - 42 * k,
                        kL=-88 + 56 * k, kR=-84 + 54 * k,
                        aL=-38 + 24 * k, aR=-36 + 22 * k,
                        sp=-20 + 10 * k, cp=-40 + 24 * k, hd=30 - 18 * k,
                        sLp=62 - 26 * k, sRp=60 - 24 * k,
                        eL=12 + 46 * k, eR=14 + 46 * k,
                        sLr=6, sRr=-6, wLr=8, wRr=-8)
        k = ease((t - .82) / .18)         # settle, holding the load
        return pose(hz=.09 * (1 - k), tLp=26 * (1 - k), tRp=24 * (1 - k),
                    kL=-38 * (1 - k), kR=-36 * (1 - k),
                    aL=14 * (1 - k), aR=14 * (1 - k),
                    sp=-10 * (1 - k), cp=-16 * (1 - k), hd=12 * (1 - k),
                    sLp=36 + 6 * k, sRp=36 + 6 * k, eL=58 - 10 * k, eR=60 - 10 * k)
    if name == "carry_bag":
        s = sin(t * 2 * pi)
        # bag hangs from the left fist; the right arm swings a little
        return pose(sLp=4, eL=10, wLr=6, sLr=4,
                    sRp=2 + 12 * s, eR=14 + 6 * s, sp=-3, cp=-2,
                    hz=.006, hy=.01)
    if name == "carry_tool":
        # rake/shovel carried in the right hand, shaft angled back, head clear
        # carry the shaft upright: fist raised to waist/chest height
        return pose(sRp=16, sRr=-12, eR=54, wR=-14, wRr=10,
                    sLp=2, eL=12, sp=-5, cp=-3, hz=.008)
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
                        sRp=4 + 16 * pull, eR=92 - 6 * pull,
                        sLp=34 + 12 * pull, eL=6 + 10 * pull,
                        sLr=12, sRr=-12, wRr=-6, wLr=10, sy=-4 * pull)
        lift = .5 + .5 * c           # scoop, lift, twist away
        return pose(sp=-18 - 6 * lift, cp=-14 - 4 * lift, hd=16,
                    hz=.03, tLp=18, tRp=10, kL=-24, kR=-14, aL=8, aR=6,
                    sRp=6 + 20 * lift, eR=90 - 8 * lift,
                    sLp=34 + 14 * lift, eL=8 + 12 * lift,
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
