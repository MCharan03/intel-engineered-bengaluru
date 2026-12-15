"""M4 weather dressing: puddles, rain ripples and footstep splashes.

The scientific water model is untouched: this module only draws the surface
response the environment needs so heavy rain never falls on dry-looking
ground. Everything is flat, cheap geometry (a few hundred triangles) and is
faded in with the mission's wetness value.
"""
import math

from panda3d.core import (Geom, GeomNode, GeomTriangles, GeomVertexData,
                          GeomVertexFormat, GeomVertexWriter, LineSegs)


class _Disc:
    """Irregular flat water patch with soft edges (one draw call each)."""

    @staticmethod
    def build(parent, x, y, z, radius, colour=(.28, .40, .44), alpha=.55,
              segments=20, wobble=.22, seed=0.0):
        data = GeomVertexData("puddle", GeomVertexFormat.getV3c4(), Geom.UHStatic)
        v = GeomVertexWriter(data, "vertex")
        c = GeomVertexWriter(data, "color")
        tris = GeomTriangles(Geom.UHStatic)
        v.addData3(0, 0, 0)
        c.addData4(colour[0], colour[1], colour[2], alpha)
        for i in range(segments):
            a = 2 * math.pi * i / segments
            r = radius * (1.0 + wobble * math.sin(3 * a + seed)
                          + wobble * .6 * math.sin(5 * a + seed * 2.1))
            v.addData3(math.cos(a) * r, math.sin(a) * r, 0)
            edge = 1.0 - .55 * (.5 + .5 * math.sin(4 * a + seed))
            c.addData4(colour[0], colour[1], colour[2], alpha * edge)
        for i in range(segments):
            nxt = (i + 1) % segments
            tris.addVertices(0, 1 + i, 1 + nxt)
        geom = Geom(data)
        geom.addPrimitive(tris)
        node = GeomNode("puddle patch")
        node.addGeom(geom)
        patch = parent.attachNewNode(node)
        patch.setPos(x, y, z + .012)
        patch.setTransparency(True)
        patch.setLightOff()
        patch.setTwoSided(True)
        patch.setDepthWrite(False)
        return patch


class Wetness:
    """Puddles + ripples + splashes driven by the storm value."""

    def __init__(self, parent, world, seed_random=None):
        self.parent = parent
        self.world = world
        self.root = parent.attachNewNode("weather dressing")
        self.puddles = []
        self.ripples = []
        self.splashes = []
        self._clock = 0.0
        self._next_splash = 0.0
        self._build()

    def _build(self):
        gz = self.world.ground_z
        walkable = self.world.walkable
        import random
        rng = random.Random(90210)
        # Sample roadside dips across the ACTIVE district, so the residential
        # lanes and the underpass get their own puddles after a switch.
        b = getattr(self.world, "bounds", (-22.0, 36.0, -42.0, 81.0))
        candidates = []
        for _ in range(900):
            x = rng.uniform(b[0] + 1.0, b[1] - 1.0)
            y = rng.uniform(b[2] + 1.0, b[3] - 1.0)
            if not walkable(x, y):
                continue
            candidates.append((x, y))
        rng.shuffle(candidates)
        placed = 0
        for x, y in candidates:
            if placed >= 40:
                break
            if any((x - px) ** 2 + (y - py) ** 2 < 3.6 for px, py, *_ in self.puddles):
                continue
            radius = rng.uniform(.55, 1.45)
            patch = _Disc.build(self.root, x, y, gz(x, y), radius,
                                colour=(.24, .36, .40), alpha=.62,
                                seed=rng.uniform(0, 6.2))
            self.puddles.append((x, y, radius, patch))
            placed += 1
        # Three animated ripple rings per puddle, reused (no allocation).
        for (x, y, radius, patch) in self.puddles[:14]:
            for k in range(2):
                ring = self._ring(patch, radius * (.35 + .3 * k))
                self.ripples.append([ring, rng.uniform(0, 1.0), .55 + .2 * k])
        for _ in range(8):
            ring = self._ring(self.root, .5)
            ring.hide()
            self.splashes.append([ring, 0.0, False])

    @staticmethod
    def _ring(parent, radius):
        ls = LineSegs()
        ls.setThickness(1.6)
        ls.setColor(.72, .88, .92, .55)
        segments = 18
        for i in range(segments + 1):
            a = 2 * math.pi * i / segments
            p = (math.cos(a), math.sin(a), 0)
            (ls.moveTo if i == 0 else ls.drawTo)(p[0] * radius, p[1] * radius, 0)
        node = parent.attachNewNode(ls.create())
        node.setLightOff()
        node.setTransparency(True)
        node.setR(0)
        return node

    def update(self, dt, storm, position=None, moving=False):
        dt = max(0.0, min(float(dt), .1))
        self._clock += dt
        wet = max(0.0, min(1.0, float(storm)))
        # Puddles fade in above a light shower and stay through the storm.
        show = wet > .12
        for _x, _y, radius, patch in self.puddles:
            if patch.isEmpty():
                continue
            if show:
                if patch.isHidden():
                    patch.show()
                patch.setColorScale(1, 1, 1, min(1.0, (wet - .12) / .55))
            else:
                patch.hide()
        if not show:
            for ring, _t, _r in self.ripples:
                ring.hide()
            for entry in self.splashes:
                entry[0].hide()
            return
        # Rain ripples: rings expand and fade on a short cycle.
        for ring, t, speed in self.ripples:
            if ring.isEmpty() or ring.isHidden():
                continue
            t = (t + dt * speed) % 1.0
            scale = .35 + 1.5 * t
            ring.setScale(scale)
            ring.setColorScale(1, 1, 1, (1.0 - t) * .75 * wet)
            ring.setR((self._clock * 40) % 360)
            for store in self.ripples:
                if store[0] is ring:
                    store[1] = t
                    break
        # Footstep splashes at the player's feet while moving through water.
        if position is not None and moving and wet > .25:
            self._next_splash -= dt
            if self._next_splash <= 0:
                self._next_splash = .34
                for entry in self.splashes:
                    ring, t, used = entry
                    if not used:
                        entry[0].show()
                        entry[0].setPos(position.x, position.y,
                                        self.world.ground_z(position.x, position.y) + .02)
                        entry[0].setScale(.35)
                        entry[1] = 0.0
                        entry[2] = True
                        break
        for entry in self.splashes:
            ring, t, used = entry
            if not used or ring.isEmpty():
                continue
            t += dt / .45
            if t >= 1.0:
                entry[2] = False
                ring.hide()
            else:
                entry[1] = t
                ring.setScale(.35 + 1.3 * t)
                ring.setColorScale(1, 1, 1, (1 - t) * .7 * wet)

    def destroy(self):
        """Remove every node this dressing owns (used when a district unloads)."""
        self.puddles = []
        self.ripples = []
        self.splashes = []
        if self.root is not None and not self.root.isEmpty():
            self.root.removeNode()
        self.root = None
