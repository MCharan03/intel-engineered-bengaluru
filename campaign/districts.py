"""M4.1 district geometry: West Residential lanes and the North Underpass.

Each builder returns a profile dict consumed by ``World.set_district``:

    root            NodePath holding all visible geometry (hidden until active)
    district        mesh node used by the minimap rasteriser
    road            asphalt node that receives the wet-road material
    ground_z        callable (x, y) -> ground height
    walkable        callable (x, y) -> bool
    blocks          circle obstacles for camera/step avoidance (few)
    camera_blocks   (x, y, radius, z0, z1) camera occluders
    works / old     transform groups (restored vs original state)
    bounds          (x0, x1, y0, y1) for navigation and the map
    name            display name

All geometry is procedural and batched into one ``Mesh`` per district, so a
whole district costs a handful of draw calls. Nothing here touches the
scientific grid in ``science.py`` or the OpenVINO model.
"""
import math

from panda3d.core import LineSegs

from world import Mesh, rgb, shade

TAU = 2 * math.pi

RES_BOUNDS = (-50.0, 50.0, -60.0, 60.0)
UND_BOUNDS = (-50.0, 50.0, -60.0, 60.0)

# Walkable rectangles: (x0, x1, y0, y1). Kerb strips are included so the
# player can stand at a gate or a drain without leaving the lane.
RES_LANES = (
    (-6.2, 6.2, -58.0, 58.0),        # main lane, north-south
    (-48.0, 48.0, -6.2, 6.2),        # cross lane, east-west
    (-40.2, -27.8, -58.0, 58.0),     # west lane, north-south
    (-48.0, 48.0, 25.0, 37.0),       # north lane, east-west
)

UND_ROAD = (-9.6, 9.6, -58.0, 58.0)
UND_WALK = (9.6, 13.5, -40.0, 40.0)
UND_DIVERT = (26.0, 36.0, -58.0, 58.0)
UND_LINKS = ((9.6, 36.0, 32.0, 40.0), (9.6, 36.0, -40.0, -32.0))


# --------------------------------------------------------------- helpers
def _ground(m, x0, x1, y0, y1, zf, colour, tex, step=2.0, uv=3.0):
    """Textured ground quad grid that follows a height function."""
    nx = max(1, math.ceil((x1 - x0) / step))
    ny = max(1, math.ceil((y1 - y0) / step))
    for i in range(nx):
        a = x0 + (x1 - x0) * i / nx
        b = x0 + (x1 - x0) * (i + 1) / nx
        for j in range(ny):
            d = y0 + (y1 - y0) * j / ny
            e = y0 + (y1 - y0) * (j + 1) / ny
            pts = [(a, d), (b, d), (b, e), (a, e)]
            m.face([(x, y, zf(x, y)) for x, y in pts], colour, tex,
                   [(x / uv, y / uv) for x, y in pts])


def _kerb(m, x0, x1, y0, y1, zf, colour):
    """Raised stone strip with a visible edge along a lane."""
    m.box((x0 + x1) * .5, (y0 + y1) * .5, zf((x0 + x1) * .5, (y0 + y1) * .5) - .02,
          abs(x1 - x0), abs(y1 - y0), .14, colour, "stone")


def _inside(rect, x, y):
    return rect[0] <= x <= rect[1] and rect[2] <= y <= rect[3]


def _tree(m, x, y, z, h, rng, species=0, collide=None):
    """Compact street tree: trunk, branches, two crossed leaf cards."""
    col = rgb("6d5f4c")
    sway = rng.uniform(-.3, .3)
    trunk = (x + sway, y, z + h * .46)
    m.pipe((x, y, z), trunk, h * .030, h * .017, col, 8)
    width = h * rng.uniform(.34, .46)
    for j in range(6):
        a = j * TAU / 6 + rng.uniform(-.25, .25)
        rad = width * rng.uniform(.45, .85)
        cx, cy = x + math.cos(a) * rad, y + math.sin(a) * rad
        cz = z + h * rng.uniform(.60, .86)
        mid = ((cx + x) * .5, (cy + y) * .5, cz - h * .10)
        m.pipe(trunk, mid, h * .014, h * .011, col, 6)
        m.pipe(mid, (cx, cy, cz), h * .011, .04, col, 5)
        for k in range(2):
            ang = a + k * 1.5
            dx, dy = math.cos(ang) * width * .70, math.sin(ang) * width * .70
            dh = h * rng.uniform(.17, .25)
            m.face([(cx - dx, cy - dy, cz - dh), (cx + dx, cy + dy, cz - dh),
                    (cx + dx, cy + dy, cz + dh), (cx - dx, cy - dy, cz + dh)],
                   shade((1, 1, 1), rng.uniform(.86, 1.08)), "leaves%d" % species)
    if collide is not None:
        collide.append((x - .45, x + .45, y - .45, y + .45))


def _shrub(m, x, y, z, rng):
    foliage = [rgb("4f6a44"), rgb("63794a"), rgb("748552"), rgb("48603f")]
    for i in range(18):
        a = rng.random() * TAU
        d = rng.uniform(.08, .32)
        h = rng.uniform(.20, .58)
        w = rng.uniform(.035, .07)
        xx, yy = x + math.cos(a) * d, y + math.sin(a) * d
        m.face([(xx - w, yy, z + h * .48), (xx, yy, z + h), (xx + w, yy, z + h * .48),
                (x + math.cos(a) * .04, y + math.sin(a) * .04, z + .03)],
               rng.choice(foliage))


def _scooter(m, x, y, z, heading, colour):
    """Parked scooter: two wheels, step-through body, handlebar, mirror."""
    a = math.radians(heading)
    fx, fy = math.sin(a), math.cos(a)
    sx, sy = math.cos(a), -math.sin(a)
    for d in (-.52, .52):
        cx, cy = x + fx * d, y + fy * d
        m.pipe((cx - sx * .05, cy - sy * .05, z + .27), (cx + sx * .05, cy + sy * .05, z + .27),
               .27, .27, rgb("23282a"), 10)
    m.box(x, y, z + .30, .34, 1.02, .30, colour)
    m.box(x + fx * .30, y + fy * .30, z + .58, .30, .34, .26, shade(colour, .88))
    m.box(x - fx * .40, y - fy * .40, z + .52, .30, .40, .22, shade(colour, .8))
    m.box(x + fx * .52, y + fy * .52, z + .72, .52, .07, .06, rgb("3a4144"))
    m.box(x + fx * .52, y + fy * .52, z + .80, .10, .10, .10, rgb("d8d2bd"))


def _car(m, x, y, z, heading, colour):
    """Parked car: body, cabin, glazing, four wheels, plate."""
    a = math.radians(heading)
    fx, fy = math.sin(a), math.cos(a)
    sx, sy = math.cos(a), -math.sin(a)
    m.box(x, y, z + .30, 1.72, 4.10, .62, colour)
    m.box(x - fx * .18, y - fy * .18, z + .92, 1.58, 2.10, .52, shade(colour, .92))
    m.box(x - fx * .18, y - fy * .18, z + 1.02, 1.62, 1.94, .34, rgb("2b3a40"), "glass")
    for d in (-1.32, 1.32):
        for s in (-.80, .80):
            cx, cy = x + fx * d + sx * s, y + fy * d + sy * s
            m.pipe((cx - sx * .06, cy - sy * .06, z + .32), (cx + sx * .06, cy + sy * .06, z + .32),
                   .32, .32, rgb("20262a"), 10)
    m.box(x + fx * 2.02, y + fy * 2.02, z + .42, .44, .06, .16, rgb("e6e2d2"))


def _compound(m, obstacles, rng, rect, gate, storeys, colour, tank=True):
    """One residential plot: compound wall with a gate, garden, house."""
    x0, x1, y0, y1 = rect
    cx, cy = (x0 + x1) * .5, (y0 + y1) * .5
    z = 0.0
    wall = rgb("cfc4ae")
    trim = shade(colour, .78)
    # Boundary wall with a 2.4 m gate gap on the street side.
    gap = 1.2
    if gate in ("S", "N"):
        gy = y0 if gate == "S" else y1
        m.box(x0 + (cx - gap - x0) * .5, gy, z, (cx - gap) - x0, .22, 1.45, wall, "plaster")
        m.box(cx + gap + (x1 - cx - gap) * .5, gy, z, x1 - (cx + gap), .22, 1.45, wall, "plaster")
        m.box(cx - gap, gy, z, .26, .26, 1.75, rgb("8a3d2d"))
        m.box(cx + gap, gy, z, .26, .26, 1.75, rgb("8a3d2d"))
        for side in (y0, y1):
            m.box(x0, (y0 + y1) * .5, z, .22, y1 - y0, 1.45, wall, "plaster")
            m.box(x1, (y0 + y1) * .5, z, .22, y1 - y0, 1.45, wall, "plaster")
        # Gate leaves (closed) and a name plate.
        m.box(cx, gy, z + .10, gap * 1.9, .07, 1.15, rgb("4a5a5e"), "shutter")
        m.box(cx, gy - .06, z + 1.18, .70, .04, .22, rgb("e8e4d8"))
        garden = (x0 + .4, x1 - .4, y0 + .4, y0 + 3.0) if gate == "S" else (x0 + .4, x1 - .4, y1 - 3.0, y1 - .4)
    else:
        gx = x0 if gate == "W" else x1
        m.box(gx, y0 + (cy - gap - y0) * .5, z, .22, (cy - gap) - y0, 1.45, wall, "plaster")
        m.box(gx, cy + gap + (y1 - cy - gap) * .5, z, .22, y1 - (cy + gap), 1.45, wall, "plaster")
        m.box(gx, cy - gap, z, .26, .26, 1.75, rgb("8a3d2d"))
        m.box(gx, cy + gap, z, .26, .26, 1.75, rgb("8a3d2d"))
        for side in (x0, x1):
            m.box((x0 + x1) * .5, side, z, x1 - x0, .22, 1.45, wall, "plaster")
        m.box(gx, cy, z + .10, .07, gap * 1.9, 1.15, rgb("4a5a5e"), "shutter")
        garden = (x0 + .4, x0 + 3.0, y0 + .4, y1 - .4) if gate == "W" else (x1 - 3.0, x1 - .4, y0 + .4, y1 - .4)
    # Garden strip: soil, shrubs and a tree.
    m.box((garden[0] + garden[1]) * .5, (garden[2] + garden[3]) * .5, z,
          garden[1] - garden[0], garden[3] - garden[2], .10, rgb("5d5a44"), "soil")
    for _ in range(3):
        _shrub(m, rng.uniform(garden[0], garden[1]), rng.uniform(garden[2], garden[3]), z + .10, rng)
    _tree(m, rng.uniform(garden[0] + .6, garden[1] - .6),
          rng.uniform(garden[2] + .6, garden[3] - .6), z + .10,
          rng.uniform(4.6, 6.6), rng, rng.randint(0, 2))
    # House body, inset from the plot edge.
    inset = 3.4 if gate in ("S", "N") else 1.2
    bx0, bx1 = x0 + 1.2, x1 - 1.2
    by0, by1 = y0 + 1.2, y1 - 1.2
    if gate == "S":
        by0 = y0 + inset
    elif gate == "N":
        by1 = y1 - inset
    elif gate == "W":
        bx0 = x0 + inset
    else:
        bx1 = x1 - inset
    bw, bd = bx1 - bx0, by1 - by0
    bcx, bcy = (bx0 + bx1) * .5, (by0 + by1) * .5
    h = storeys * 2.95
    m.box(bcx, bcy, z, bw, bd, h, colour, "plaster")
    m.box(bcx, bcy, z, bw + .18, bd + .18, .55, trim, "plaster")     # plinth
    for level in range(storeys):
        zz = z + .55 + level * 2.95
        m.box(bcx, bcy, zz + 2.72, bw + .22, bd + .22, .16, rgb("e0d4b8"))  # slab band
        # Windows on the street face.
        if gate in ("S", "N"):
            fy = by0 if gate == "S" else by1
            for k in range(3):
                wx = bx0 + bw * (.18 + .32 * k)
                m.box(wx, fy - .06 if gate == "S" else fy + .06, zz + .70, 1.05, .12, 1.30,
                      rgb("e4e1d0"), "glass")
                m.box(wx, fy - .12 if gate == "S" else fy + .12, zz + .66, 1.24, .06, 1.42, trim)
        else:
            fx = bx0 if gate == "W" else bx1
            for k in range(3):
                wy = by0 + bd * (.18 + .32 * k)
                m.box(fx - .06 if gate == "W" else fx + .06, wy, zz + .70, .12, 1.05, 1.30,
                      rgb("e4e1d0"), "glass")
                m.box(fx - .12 if gate == "W" else fx + .12, wy, zz + .66, .06, 1.24, 1.42, trim)
    # Door on the street face at ground level.
    if gate in ("S", "N"):
        fy = by0 if gate == "S" else by1
        m.box(bcx, fy - .10 if gate == "S" else fy + .10, z + .55, 1.05, .10, 2.05, rgb("5a3f2c"))
    else:
        fx = bx0 if gate == "W" else bx1
        m.box(fx - .10 if gate == "W" else fx + .10, bcy, z + .55, .10, 1.05, 2.05, rgb("5a3f2c"))
    # Roof slab, parapet and overhead tank.
    m.box(bcx, bcy, z + h, bw + .40, bd + .40, .22, rgb("e0d4b8"))
    for (px, py, pw, pd) in ((bcx, by0 - .18, bw + .40, .16), (bcx, by1 + .18, bw + .40, .16),
                             (bx0 - .18, bcy, .16, bd + .40), (bx1 + .18, bcy, .16, bd + .40)):
        m.box(px, py, z + h + .22, pw, pd, .52, colour, "plaster")
    if tank:
        tx, ty = bx1 - .9, by1 - .9
        m.pipe((tx, ty, z + h + .22), (tx, ty, z + h + 1.35), .55, .55, rgb("3f4a4b"), 12)
        m.pipe((tx, ty, z + h + 1.35), (tx, ty, z + h + 1.52), .55, .34, rgb("3f4a4b"), 12)
    obstacles.append((x0 - .15, x1 + .15, y0 - .15, y1 + .15))


# ------------------------------------------------------------ residential
def residential_z(x, y):
    """Gentle north fall plus the low pocket where the pump is placed."""
    base = -0.0022 * (y + 60.0)
    pocket = -0.62 * math.exp(-((x) / 10.0) ** 2 - ((y + 30.0) / 13.0) ** 2)
    return base + pocket


def build_residential(world):
    import random
    rng = random.Random(8121)
    root = world.render.attachNewNode("West Residential district")
    m = Mesh(root)
    obstacles = []
    camera_blocks = []
    zf = residential_z

    # Ground: soil base, then asphalt lanes and stone kerbs.
    _ground(m, -50, 50, -60, 60, lambda x, y: zf(x, y) - .06, rgb("6b6a52"), "soil", 4.0, 5.0)
    for (x0, x1, y0, y1) in RES_LANES:
        _ground(m, x0, x1, y0, y1, zf, (1, 1, 1), "asphalt", 2.0, 3.0)
        # Kerb strips inside the lane edge.
        if x1 - x0 > y1 - y0:
            _kerb(m, x0, x1, y0, y0 + 1.3, zf, rgb("b9b19a"))
            _kerb(m, x0, x1, y1 - 1.3, y1, zf, rgb("b9b19a"))
        else:
            _kerb(m, x0, x0 + 1.3, y0, y1, zf, rgb("b9b19a"))
            _kerb(m, x1 - 1.3, x1, y0, y1, zf, rgb("b9b19a"))
    # Lane centre dashes.
    for y in range(-56, 58, 6):
        if abs(y) < 8 or 24 < y < 38:
            continue
        m.box(0, y, zf(0, y) + .012, .10, 2.4, .012, rgb("d1c4a2"))
    for x in range(-46, 48, 6):
        if abs(x) < 8 or 26 < x < 38:
            continue
        m.box(x, 0, zf(x, 0) + .012, 2.4, .10, .012, rgb("d1c4a2"))

    # Plots along the main lane (east and west frontage).
    palette = [rgb("ccb39b"), rgb("95b8ab"), rgb("e2c6a2"), rgb("ddb393"),
               rgb("b9bdac"), rgb("e3cfa6"), rgb("b6c5c0")]
    east = [-52, -42, -32, -22, -12, 10, 20, 42, 52]
    west = [-47, -37, -27, -17, -7, 12, 22, 44, 54]
    for i, y in enumerate(east):
        _compound(m, obstacles, rng, (6.6, 20.0, y - 4.4, y + 4.4), "W",
                  rng.choice([2, 2, 3]), rng.choice(palette))
    for i, y in enumerate(west):
        _compound(m, obstacles, rng, (-20.0, -6.6, y - 4.4, y + 4.4), "E",
                  rng.choice([2, 2, 3]), rng.choice(palette))
    # Plots along the west lane.
    for y in (-45, -30, -15, 12, 30, 45):
        _compound(m, obstacles, rng, (-27.4, -21.0, y - 4.0, y + 4.0), "W",
                  rng.choice([2, 3]), rng.choice(palette))
        _compound(m, obstacles, rng, (-47.0, -40.6, y - 4.0, y + 4.0), "E",
                  rng.choice([2, 2, 3]), rng.choice(palette))
    # Plots along the cross lane and the north lane.
    for x in (-44, -20, 12, 26, 40):
        _compound(m, obstacles, rng, (x - 4.2, x + 4.2, 6.6, 18.0), "S",
                  rng.choice([2, 3]), rng.choice(palette))
        _compound(m, obstacles, rng, (x - 4.2, x + 4.2, -18.0, -6.6), "N",
                  rng.choice([2, 2, 3]), rng.choice(palette))

    # Street trees on the kerb line, parked scooters and cars.
    for y in (-50, -38, -26, -14, 14, 26, 40, 50):
        for x in (-5.4, 5.4):
            _tree(m, x, y, zf(x, y), rng.uniform(4.8, 6.8), rng, rng.randint(0, 2), obstacles)
    for y in (-44, -24, -8, 16, 34, 48):
        _scooter(m, 5.0, y, zf(5.0, y), 90, rng.choice([rgb("3f5a72"), rgb("7a3f3f"), rgb("4a4a4a")]))
        obstacles.append((4.4, 5.6, y - .7, y + .7))
    for (x, y, h, c) in ((-5.0, -34, 0, rgb("64839a")), (5.0, 30, 180, rgb("b9b3a4")),
                         (-5.0, 20, 0, rgb("8a5a4a"))):
        _car(m, x, y, zf(x, y), h, c)
        obstacles.append((x - 1.0, x + 1.0, y - 2.2, y + 2.2))

    # Debris piles and the low pump pocket.
    for (x, y) in ((2.2, 12), (-2.2, -18)):
        for i, (dx, dy, c) in enumerate(((0, 0, "8a7a5c"), (.4, .2, "6e6248"),
                                         (-.3, .25, "7d7052"), (.1, -.3, "66583e"))):
            m.box(x + dx, y + dy, zf(x + dx, y + dy) + .05 + i * .02, .62, .48, .22, rgb(c))
        m.pipe((x, y, zf(x, y) + .22), (x, y, zf(x, y) + .62), .26, .10, rgb("6e5a44"), 8)
    # Pump pocket: a kerbed sump with a silt apron.
    px, py = 0.0, -30.0
    pz = zf(px, py)
    m.box(px, py, pz - .02, 4.4, 4.4, .06, rgb("8d8a76"), "stone")
    for (dx, dy, w, d) in ((0, -2.2, 4.4, .22), (0, 2.2, 4.4, .22),
                           (-2.2, 0, .22, 4.4), (2.2, 0, .22, 4.4)):
        m.box(px + dx, py + dy, pz, w, d, .22, rgb("a59a80"), "plaster")
    # Signage: Kannada + English lane boards.
    for (x, y, h, sign) in ((-6.9, 8.0, 90, 4), (6.9, -20.0, 270, 5), (-28.6, 20.0, 90, 6)):
        m.pipe((x, y, zf(x, y)), (x, y, zf(x, y) + 2.6), .06, .05, rgb("526365"), 6)
        m.face([(x - .9, y, zf(x, y) + 2.0), (x + .9, y, zf(x, y) + 2.0),
                (x + .9, y, zf(x, y) + 2.7), (x - .9, y, zf(x, y) + 2.7)],
               (1, 1, 1), "sign%d" % sign)
        obstacles.append((x - .3, x + .3, y - .3, y + .3))

    district = m.finish("West Residential")
    road = district.find("**/asphalt")

    def walkable(x, y):
        if not any(_inside(r, x, y) for r in RES_LANES):
            return False
        return not any(_inside(o, x, y) for o in obstacles)

    return dict(root=root, district=district, road=road, ground_z=residential_z,
                walkable=walkable, blocks=[], camera_blocks=camera_blocks,
                works={}, old={}, bounds=RES_BOUNDS, name="West Residential")


# -------------------------------------------------------------- underpass
UND_DIP = 4.4
UND_HALF = 30.0


def underpass_z(x, y):
    """Road profile: grade at |y| >= 30, deepest at the bridge centre."""
    ay = abs(y)
    dip = 0.0 if ay >= UND_HALF else -UND_DIP * .5 * (1 + math.cos(math.pi * ay / UND_HALF))
    if abs(x) <= 9.6:
        return dip
    if 9.6 < x <= 13.5 and ay <= 40.0:
        return dip + .18
    return 0.0


def build_underpass(world):
    import random
    rng = random.Random(4471)
    root = world.render.attachNewNode("North Underpass district")
    m = Mesh(root)
    obstacles = []
    zf = underpass_z
    concrete = rgb("8d918c")
    dark = rgb("6f746f")

    # Ground: embankments either side of the cut, then the sunken roadway.
    _ground(m, -50, 50, -60, 60, lambda x, y: -.02, rgb("6b6a52"), "soil", 4.0, 5.0)
    _ground(m, -9.6, 9.6, -58, 58, zf, (1, 1, 1), "asphalt", 2.0, 3.0)
    _ground(m, 9.6, 13.5, -40, 40, zf, rgb("b9b19a"), "stone", 2.0, 3.0)
    _ground(m, 26.0, 36.0, -58, 58, lambda x, y: 0.0, (1, 1, 1), "asphalt", 2.0, 3.0)
    for (x0, x1, y0, y1) in UND_LINKS:
        _ground(m, x0, x1, y0, y1, lambda x, y: 0.0, (1, 1, 1), "asphalt", 2.0, 3.0)
    # Lane markings and a hatched central island in the basin.
    for y in range(-56, 58, 6):
        if abs(y) < 16:
            continue
        m.box(0, y, zf(0, y) + .012, .10, 2.6, .012, rgb("d1c4a2"))
    for x in (-4.6, 4.6):
        for y in range(-14, 15, 3):
            m.box(x, y, zf(x, y) + .012, .12, 1.6, .012, rgb("c8bca3"))

    # Retaining walls: stepped segments that follow the dip, capped at grade.
    for side in (-1, 1):
        for y in range(-34, 34, 4):
            y0, y1 = y, y + 4
            z0 = zf(side * 9.6, (y0 + y1) * .5)
            m.box(side * 9.75, (y0 + y1) * .5, z0 - .35, .55, 4.02, (0.55 - z0) + .35,
                  concrete, "plaster")
            m.box(side * 9.75, (y0 + y1) * .5, .55, .72, 4.02, .16, rgb("a9ada6"))
            obstacles.append((side * 9.75 - .45, side * 9.75 + .45, y0, y1))
    # Bridge deck across the cut, with parapets, soffit beams and piers.
    m.box(0, 0, 0.0, 100.0, 14.0, .95, concrete, "plaster")
    m.box(0, 0, .95, 100.0, 14.4, .18, rgb("a9ada6"))
    for py in (-6.9, 6.9):
        m.box(0, py, 1.13, 100.0, .40, .95, rgb("9aa0a2"))
        m.box(0, py, 2.08, 100.0, .46, .10, rgb("b6bab2"))
    for bx in range(-46, 48, 8):
        m.box(bx, 0, -.55, .55, 13.6, .55, dark)
    for px in (-40, -26, -12, 12, 26, 40):
        for py in (-5.2, 5.2):
            m.box(px, py, zf(px, py), 1.5, 1.5, -zf(px, py), concrete, "plaster")
            m.box(px, py, zf(px, py), 1.9, 1.9, .35, rgb("7d8380"))
            obstacles.append((px - 1.0, px + 1.0, py - 1.0, py + 1.0))
    # Soffit shadow strip so the underside reads as a real bridge.
    m.box(0, 0, -.06, 99.0, 13.2, .06, rgb("4a4f4c"))

    # Embankment face behind the walkway, so the cut never opens into a gap.
    for y in range(-40, 40, 4):
        z0 = zf(13.5, y + 2)
        m.box(13.7, y + 2, z0 - .35, .55, 4.02, (0.0 - z0) + .35, concrete, "plaster")
        m.box(13.7, y + 2, 0.0, .72, 4.02, .16, rgb("a9ada6"))
    # Pedestrian walkway: raised kerb, railing and steps at both ends.
    for y in range(-38, 40, 2):
        m.box(13.55, y, zf(13.5, y) + .18, .14, 2.02, 1.05, rgb("5f6a6b"))
        m.box(13.55, y, zf(13.5, y) + 1.23, .10, 2.02, .07, rgb("7f8a8a"))
    for y in (-40, 40):
        for k in range(4):
            m.box(11.5, y + (2.0 if y > 0 else -2.0) * (k / 4.0), zf(11.5, y) + .18 - k * .10,
                  3.4, .55, .12, rgb("a9ada6"), "stone")

    # Approach gantry: a real overhead sign frame across the carriageway.
    for gy in (40.0, -40.0):
        for gx in (-9.9, 9.9):
            m.box(gx, gy, zf(gx, gy), .34, .34, 6.4, rgb("5f6a6b"))
            obstacles.append((gx - .3, gx + .3, gy - .3, gy + .3))
        m.box(0, gy, zf(0, gy) + 6.0, 20.2, .30, .34, rgb("5f6a6b"))
        # Sign face reads correctly from the approach (u runs with -X here).
        m.face([(-4.6, gy - .18, zf(0, gy) + 4.4), (4.6, gy - .18, zf(0, gy) + 4.4),
                (4.6, gy - .18, zf(0, gy) + 5.9), (-4.6, gy - .18, zf(0, gy) + 5.9)],
               (1, 1, 1), "sign1", [(1, 0), (0, 0), (0, 1), (1, 1)])
    # Delineator posts down both edges of the cut.
    for y in range(-28, 29, 6):
        for x in (-9.2, 9.2):
            m.box(x, y, zf(x, y), .12, .12, .95, rgb("d8d2bd"))
            m.box(x, y, zf(x, y) + .62, .13, .13, .16, rgb("c0392b"))

    # Diversion route: cones, arrow boards and a lit sign.
    for y in range(-54, 58, 7):
        m.pipe((31.0, y, 0), (31.0, y, .62), .19, .035, rgb("df763b"), 8)
    for y in (-36, 36):
        m.pipe((24.4, y, 0), (24.4, y, 2.5), .07, .06, rgb("526365"), 6)
        m.face([(23.5, y, 1.9), (25.3, y, 1.9), (25.3, y, 2.6), (23.5, y, 2.6)], (1, 1, 1), "sign7")
        obstacles.append((24.1, 24.7, y - .3, y + .3))

    # Silt and standing debris in the basin.
    for i in range(26):
        x = rng.uniform(-8.6, 8.6)
        y = rng.uniform(-13, 13)
        m.face([(x - .9, y - .5, zf(x, y) + .02), (x + .9, y - .5, zf(x, y) + .02),
                (x + .7, y + .6, zf(x, y) + .03), (x - .8, y + .6, zf(x, y) + .03)],
               rgb("6b6552"))
    # Blockage: a fallen hoarding and silt mound under the bridge.
    for i, (dx, dy, c) in enumerate(((0, 0, "8a7a5c"), (.5, .3, "6e6248"),
                                     (-.4, .35, "7d7052"), (.15, -.4, "66583e"))):
        m.box(2.6 + dx, -2.0 + dy, zf(2.6 + dx, -2.0 + dy) + .06 + i * .02, .8, .6, .26, rgb(c))
    m.box(2.6, -2.0, zf(2.6, -2.0) + .55, 2.6, .10, 1.1, rgb("9a7a52"))
    m.face([(1.3, -2.05, zf(2.6, -2.0) + 1.65), (3.9, -2.05, zf(2.6, -2.0) + 1.65),
            (3.9, -2.05, zf(2.6, -2.0) + .55), (1.3, -2.05, zf(2.6, -2.0) + .55)],
           (1, 1, 1), "sign3")

    # Pump sump at the low point.
    px, py = 5.5, 4.0
    pz = zf(px, py)
    m.box(px, py, pz - .02, 3.6, 3.6, .06, rgb("8d8a76"), "stone")
    for (dx, dy, w, d) in ((0, -1.8, 3.6, .20), (0, 1.8, 3.6, .20),
                           (-1.8, 0, .20, 3.6), (1.8, 0, .20, 3.6)):
        m.box(px + dx, py + dy, pz, w, d, .20, rgb("a59a80"), "plaster")

    # Street furniture on the deck and approaches.
    for x in (-30, -14, 14, 30):
        m.pipe((x, 8.6, .95), (x, 8.6, 6.4), .09, .05, rgb("526365"), 8)
        m.box(x, 8.6, 6.4, .70, .30, .10, rgb("526365"))
        m.box(x, 8.6, 6.38, .58, .24, .03, rgb("f5dd98"))
        obstacles.append((x - .3, x + .3, 8.3, 8.9))
    for x in (-22, 22):
        _tree(m, x, 9.4, .0, rng.uniform(5.0, 6.4), rng, rng.randint(0, 2), obstacles)

    district = m.finish("North Underpass")
    road = district.find("**/asphalt")

    # Road state: closed (original) vs reopened (works).
    old = Mesh(root)
    works = Mesh(root)
    for y, heading in ((-32.0, 0.0), (32.0, 180.0)):
        # Closed: barricade boards across the approach, red lamp, closed sign.
        old.box(0, y, zf(0, y) + .05, 17.0, .30, .10, rgb("3a3f3c"))
        for bx in (-6.0, 0.0, 6.0):
            old.box(bx, y, zf(bx, y), 3.4, .10, .95, rgb("e8e4d8"))
            old.box(bx, y - .06, zf(bx, y) + .42, 3.4, .03, .30, rgb("d95f2b"))
            for sx in (-1.5, 1.5):
                old.box(bx + sx, y, zf(bx, y), .10, .10, .95, rgb("6e7276"))
        old.pipe((-8.0, y, zf(-8, y)), (-8.0, y, zf(-8, y) + 2.4), .07, .06, rgb("526365"), 6)
        old.face([(-9.2, y, zf(-8, y) + 1.7), (-6.8, y, zf(-8, y) + 1.7),
                  (-6.8, y, zf(-8, y) + 2.5), (-9.2, y, zf(-8, y) + 2.5)], (1, 1, 1), "sign9")
        old.box(-8.0, y, zf(-8, y) + 2.5, .22, .22, .22, rgb("c0392b"))
        # Reopened: boards stacked aside, green lamp, road-open sign.
        works.box(-8.6, y + 1.4, zf(-8.6, y), 3.2, .10, .95, rgb("e8e4d8"))
        works.box(-8.6, y + 1.34, zf(-8.6, y) + .42, 3.2, .03, .30, rgb("d95f2b"))
        works.pipe((8.0, y, zf(8, y)), (8.0, y, zf(8, y) + 2.4), .07, .06, rgb("526365"), 6)
        works.face([(6.8, y, zf(8, y) + 1.7), (9.2, y, zf(8, y) + 1.7),
                    (9.2, y, zf(8, y) + 2.5), (6.8, y, zf(8, y) + 2.5)], (1, 1, 1), "sign8")
        works.box(8.0, y, zf(8, y) + 2.5, .22, .22, .22, rgb("51e08a"))
    old_root = old.finish("underpass closed")
    works_root = works.finish("underpass reopened")
    works_root.hide()

    def walkable(x, y):
        if _inside(UND_ROAD, x, y) or _inside(UND_WALK, x, y) or _inside(UND_DIVERT, x, y):
            pass
        elif not any(_inside(r, x, y) for r in UND_LINKS):
            return False
        return not any(_inside(o, x, y) for o in obstacles)

    return dict(root=root, district=district, road=road, ground_z=underpass_z,
                walkable=walkable, blocks=[], camera_blocks=[],
                works={"road": works_root}, old={"road": old_root},
                bounds=UND_BOUNDS, name="North Underpass")
