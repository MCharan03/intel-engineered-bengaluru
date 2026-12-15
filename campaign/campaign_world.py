"""Visible Operation Monsoon props, interactables and tool models.

M3 revision: tool models are authored around their grip point (origin) so
they can attach to the exposed hand joint. The portable pump is a full
model: motor housing, protective frame, carry handle, intake/discharge
connectors, base, suction hose and discharge hose.

Everything here is procedural original geometry built from the shipped
``Mesh`` helpers — no external assets.

Layout (world coordinates kept inside ``World.walkable``):
  m1 Market      — y in [-38, 12]: 5 kerb drains, 6 waste piles, tool rack,
                   collection bin near the market inlet at (6, -3).
  m2 Residential — y in [32, 56] west side: 3 flooded-doorstep inspection
                   points, 2 debris piles, pump spot, service van.
  m3 Underpass   — the y=22 cross street dip: inspection point, 3 barricade
                   slots, heavy blockage, pump spot; road traffic is held
                   at the barricades until the mission completes.
"""
import math
from panda3d.core import LineSegs, Vec3
from gameplay import Mesh

CHALK = "ffe9a8"


def _box(parent, x, y, z, w, d, h, colour):
    m = Mesh()
    m.box(x, y, z, w, d, h, colour)
    return m.attach(parent, "prop")


def make_tool_model(parent, tool):
    """Held-tool model authored around the grip point (origin).

    Handles run along local +Z (up from the hand) so the wrapper node only
    needs a grip rotation to aim the tool. `parent` is the hand joint node
    when available, else the player root.
    """
    root = parent.attachNewNode(tool + " model")
    root.setLightOff()
    m = Mesh()
    if tool == "rake":
        # Grip is at the TOP of the handle; the head hangs below so the top
        # hand holds the shaft end as a real rake is held.
        m.box(0, 0, .02, .05, .05, .10, "6e5638")            # grip cap
        m.box(0, 0, -.52, .045, .045, 1.04, "8a6a45")        # shaft down
        m.box(0, .02, -1.06, .46, .035, .05, "9aa0a4")       # head bar
        for i in range(6):
            x = -.18 + i * .072
            m.box(x, 0, -1.17, .022, .022, .18, "c8ccd0")
    elif tool == "collector":
        # Waste sack hanging below the grip hand.
        m.loft(0, 0, [(.06, .17, .15, 0), (-.10, .20, .19, 0),
                      (-.34, .185, .175, 0), (-.52, .10, .11, 0)], "b7552e", 10)
        m.box(0, 0, .05, .10, .10, .10, "8f4423")           # neck tie
    elif tool == "shovel":
        m.box(0, 0, .04, .17, .05, .06, "6e5638")           # D-handle at grip
        m.box(0, 0, -.50, .04, .04, 1.00, "8a6a45")         # shaft down
        m.box(0, 0, -1.02, .05, .05, .26, "7a7f84")         # socket
        m.box(0, .06, -1.20, .30, .28, .035, "9aa0a4")      # blade
        m.box(0, .19, -1.26, .26, .05, .03, "7a7f84")       # blade lip
    elif tool == "pump":
        # Compact carry-scale pump shown in hand selection (world pump is bigger).
        m.box(0, 0, .12, .46, .34, .30, "c25a2b")
        m.box(0, 0, .32, .26, .20, .08, "37474a")
        m.box(0, 0, .42, .30, .06, .06, "20262a")           # carry handle
    elif tool == "scanner":
        m.box(0, 0, .10, .22, .05, .30, "25404a")
        m.box(0, .032, .16, .16, .012, .18, "7fe6c8")       # screen
        m.box(.06, 0, .32, .03, .03, .16, "25404a")         # antenna
        m.box(.06, 0, .42, .05, .05, .04, "d95f2b")         # tip
    m.attach(root, "tool")
    return root


def _hose(parent, points, colour="2e3b3f", thick=.075):
    """Chain of short oriented boxes approximating a flexible hose."""
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:]):
        mx, my, mz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        length = math.dist((x0, y0, z0), (x1, y1, z1))
        seg = parent.attachNewNode("hose segment")
        seg.setPos(mx, my, mz)
        yaw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0))) if (x1 - x0) or (y1 - y0) else 0
        horiz = math.hypot(x1 - x0, y1 - y0)
        pitch = -math.degrees(math.atan2(z1 - z0, horiz)) if horiz > 1e-6 else (-90 if z1 > z0 else 90)
        seg.setHpr(yaw, pitch, 0)
        sm = Mesh()
        sm.box(0, 0, 0, thick * 2, thick * 2, length, colour)
        sm.attach(seg, "hose part")


def make_pump(parent, x, y, z, heading=0):
    """Recognizable portable drainage pump: motor, frame, handle, ports,
    hoses, fan and a status lamp (python-tagged for the controller)."""
    root = parent.attachNewNode("portable pump")
    root.setPos(x, y, z)
    root.setH(heading)
    m = Mesh()
    # Base skid.
    m.box(0, 0, .05, 1.02, .66, .09, "37474a")
    for sx in (-.44, .44):
        for sy in (-.27, .27):
            m.box(sx, sy, .05, .07, .07, .10, "20262a")
    # Motor housing (volute casing front, blocky engine rear).
    m.box(-.18, 0, .30, .52, .50, .42, "c25a2b")
    m.loft(.22, 0, [(.13, .20, .20, 0), (.30, .24, .24, 0), (.47, .17, .17, 0)], "d96c33", 10)
    m.box(-.38, 0, .36, .16, .34, .22, "8a3d1d")          # recoil starter housing
    m.box(-.18, .27, .38, .30, .04, .16, "37474a")       # side panel
    # Protective frame: four uprights + top rails.
    for sx in (-.48, .48):
        for sy in (-.30, .30):
            m.box(sx, sy, .48, .055, .055, .86, "20262a")
    for sy in (-.30, .30):
        m.box(0, sy, .92, 1.02, .055, .055, "20262a")
    for sx in (-.48, .48):
        m.box(sx, 0, .92, .055, .66, .055, "20262a")
    # Carry handle across the top.
    m.box(0, 0, .99, .52, .09, .05, "8a3d1d")
    # Intake connector (front, -Y side faces water) and discharge (top rear).
    m.box(.24, -.30, .30, .20, .16, .20, "596066")
    m.box(.05, .12, .62, .20, .20, .18, "37474a")        # discharge elbow block
    m.box(.05, .12, .74, .17, .17, .10, "596066")        # discharge neck ring
    # Fuel cap + exhaust stub.
    m.box(-.18, -.10, .56, .12, .12, .08, "20262a")
    m.box(-.42, .18, .48, .14, .08, .10, "37474a")
    m.attach(root, "pump body")
    # Status lamp (green when running).
    lamp = root.attachNewNode("pump status lamp")
    lamp.setPos(-.30, -.28, .80)
    lm = Mesh()
    lm.box(0, 0, 0, .09, .09, .09, "5a2020")
    lm.attach(lamp, "lamp")
    root.setPythonTag("lamp", lamp)
    # Fan on intake face.
    spinning = root.attachNewNode("pump fan")
    spinning.setPos(.50, 0, .30)
    sm = Mesh()
    for i in range(3):
        a = i * 2 * math.pi / 3
        sm.box(0, math.cos(a) * .11, math.sin(a) * .11, .035, .18, .065, "d8dcdf")
    sm.attach(spinning, "fan blades")
    root.setPythonTag("fan", spinning)
    _hose(root, [(.24, -.38, .30), (.30, -.85, .18), (.38, -1.45, .10), (.45, -2.1, .05)])
    # Discharge hose trailing back to the drain.
    _hose(root, [(.05, .12, .78), (.02, .55, .55), (-.05, 1.15, .30),
                 (-.12, 1.8, .14), (-.18, 2.5, .08)])
    return root


def make_carry_pump(parent):
    """Mid-size pump shown in both hands while carrying (no hoses)."""
    root = parent.attachNewNode("carried pump")
    m = Mesh()
    m.box(0, 0, .05, .86, .52, .08, "37474a")
    m.box(-.10, 0, .28, .44, .42, .38, "c25a2b")
    m.loft(.20, 0, [(.12, .17, .17, 0), (.28, .20, .20, 0), (.42, .14, .14, 0)], "d96c33", 10)
    for sx in (-.40, .40):
        for sy in (-.24, .24):
            m.box(sx, sy, .40, .05, .05, .72, "20262a")
    for sy in (-.24, .24):
        m.box(0, sy, .78, .86, .05, .05, "20262a")
    m.box(0, 0, .86, .44, .08, .05, "8a3d1d")
    m.box(0, 0, .60, .16, .16, .12, "37474a")
    m.attach(root, "carry pump body")
    return root


def make_barricade(parent, x, y, z, heading):
    root = parent.attachNewNode("barricade")
    root.setPos(x, y, z)
    root.setH(heading)
    m = Mesh()
    # Board with reflective stripe.
    m.box(0, 0, .62, 2.1, .07, .30, "e8e4d8")
    m.box(0, -.045, .62, 2.1, .02, .13, "d95f2b")
    m.box(0, .045, .62, 2.1, .02, .13, "d95f2b")
    # Uprights and splayed feet so it stands on the ground.
    for sx in (-.95, .95):
        m.box(sx, 0, .30, .09, .09, .60, "6e7276")
        m.box(sx, -.22, .05, .34, .48, .07, "6e7276")
        m.box(sx, .22, .05, .34, .48, .07, "6e7276")
    m.attach(root, "barricade body")
    return root


def make_drain(parent, x, y, z, drain_id):
    root = parent.attachNewNode("blocked drain " + drain_id)
    root.setPos(x, y, z)
    m = Mesh()
    m.box(0, 0, .03, .85, 1.25, .06, "2c3432")
    for dx in (-.30, -.15, 0, .15, .30):
        m.box(dx, 0, .075, .035, 1.12, .035, "596058")
    m.attach(root, "grate")
    debris = root.attachNewNode("drain debris")
    dm = Mesh()
    for i, (dx, dy, c) in enumerate(((-.15, -.3, "7d6b3f"), (.14, .12, "5d6638"),
                                     (-.05, .38, "8a5a3b"), (.2, -.42, "6e6e5c"),
                                     (0, -.05, "93a05a"))):
        dm.box(dx, dy, .10, .30, .24, .09, c)
    dm.attach(debris, "leaves and garbage")
    root.setPythonTag("debris", debris)
    return root


def make_waste_pile(parent, x, y, z, pile_id):
    root = parent.attachNewNode("waste pile " + pile_id)
    root.setPos(x, y, z)
    m = Mesh()
    for i, (dx, dy, c) in enumerate(((0, 0, "8a7a5c"), (.22, .12, "6e7a4c"),
                                     (-.20, .16, "9c8a68"), (.06, -.22, "7d6b52"))):
        m.box(dx, dy, .10 + i * .015, .42, .34, .16, c)
    # A tied garbage bag sitting on the pile.
    m.loft(.05, -.02, [(.16, .16, .15, 0), (.26, .19, .18, 0), (.34, .07, .07, 0)], "3d4a42", 9)
    m.attach(root, "scattered waste")
    return root


def make_tool_rack(parent, x, y, z):
    root = parent.attachNewNode("tool rack")
    root.setPos(x, y, z)
    m = Mesh()
    m.box(0, 0, .55, 1.7, .10, .08, "6e5a44")
    for sx in (-.8, .8):
        m.box(sx, 0, .46, .08, .30, .92, "5a4a36")
    m.box(-.45, .14, .85, .05, .05, 1.15, "8a6a45")       # rake leaning
    m.box(-.45, .14, .30, .40, .04, .05, "9aa0a4")        # rake head
    for i in range(5):
        m.box(-.61 + i * .08, .14, .18, .02, .02, .20, "c8ccd0")
    m.loft(-.15, .16, [(.02, .17, .16, 0), (.20, .20, .19, 0), (.34, .18, .17, 0), (.44, .08, .08, 0)], "b7552e", 9)  # waste sack
    m.box(.35, .14, .75, .05, .05, 1.05, "8a6a45")        # shovel leaning
    m.box(.35, .18, .22, .30, .24, .04, "9aa0a4")         # shovel blade
    m.attach(root, "rack with tools")
    return root


def make_collection_bin(parent, x, y, z):
    root = parent.attachNewNode("collection bin")
    root.setPos(x, y, z)
    m = Mesh()
    m.box(0, 0, .55, 1.15, .85, 1.10, "3f7d5c")
    m.box(0, 0, 1.14, 1.25, .95, .08, "2e5f45")
    m.box(0, -.46, .80, .70, .04, .30, "e8e4d8")
    for sx in (-.45, .45):
        m.box(sx, -.30, 1.22, .08, .08, .16, "2e5f45")     # rim posts
    # Two bag silhouettes already inside rim (contents read at distance).
    m.loft(-.2, .1, [(1.12, .15, .14, 0), (1.24, .17, .16, 0)], "55604e", 8)
    m.attach(root, "waste collection bin")
    return root


def make_debris_pile(parent, x, y, z, pile_id):
    root = parent.attachNewNode("debris " + pile_id)
    root.setPos(x, y, z)
    m = Mesh()
    for i, (dx, dy, c) in enumerate(((0, 0, "8a7a5c"), (.35, .2, "6e6248"),
                                     (-.3, .25, "7d7052"), (.12, -.3, "66583e"))):
        m.box(dx, dy, .13 + i * .02, .62, .48, .22, c)
    # Branches and a silt mound on top.
    m.loft(0, 0, [(.22, .28, .22, 0), (.34, .20, .17, 0), (.44, .06, .06, 0)], "6e5a44", 8)
    m.attach(root, "wet debris")
    return root


def make_inspection_marker(parent, x, y, z, label):
    root = parent.attachNewNode("inspection " + label)
    root.setPos(x, y, z)
    m = Mesh()
    m.box(0, 0, .02, .7, .7, .04, "37474a")
    m.attach(root, "scan pad")
    return root


def make_van(parent, x, y, z, heading):
    root = parent.attachNewNode("service van")
    root.setPos(x, y, z)
    root.setH(heading)
    m = Mesh()
    m.box(0, 0, .95, 1.9, 4.4, 1.5, "dfe3dd")      # cargo body
    m.box(0, 2.55, .72, 1.85, 1.5, 1.05, "dfe3dd")  # cab
    m.box(0, 3.05, 1.02, 1.7, .5, .55, "33424c")    # windscreen
    m.box(0, 0, 1.72, 1.94, 4.45, .06, "b9c4bd")
    m.box(0, -.4, 1.35, 1.95, 1.1, .22, "c25a2b")   # livery stripe
    for wx in (-.92, .92):
        for wy in (-1.5, 1.7):
            m.box(wx, wy, .32, .18, .62, .62, "20262a")
    m.attach(root, "van body")
    return root


def make_marker(parent):
    """Floating objective marker (reuses the survey-ring language)."""
    ls = LineSegs()
    ls.setThickness(2.4)
    ls.setColor(1, .83, .50, 1)
    for i in range(33):
        a = i * math.pi / 16
        p = (math.cos(a) * .7, math.sin(a) * .7, .15)
        (ls.moveTo if i == 0 else ls.drawTo)(*p)
    ls.moveTo(0, 0, 2.1); ls.drawTo(.22, 0, 2.45); ls.drawTo(0, 0, 2.8)
    ls.drawTo(-.22, 0, 2.45); ls.drawTo(0, 0, 2.1)
    node = parent.attachNewNode(ls.create())
    node.setLightOff(); node.setShaderOff()
    return node


def highlight_ring(parent, radius=1.0):
    ls = LineSegs()
    ls.setThickness(2.0)
    ls.setColor(.52, .93, .78, 1)
    for i in range(33):
        a = i * math.pi / 16
        p = (math.cos(a) * radius, math.sin(a) * radius, .05)
        (ls.moveTo if i == 0 else ls.drawTo)(*p)
    node = parent.attachNewNode(ls.create())
    node.setLightOff(); node.setShaderOff()
    node.hide()
    return node
