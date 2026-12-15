"""Operation Monsoon 3D binding: missions staged in the shipped district.

Owns the visible interactables, held tools, hold-E interaction, gameplay
water surface and the m1/m2/m3 layouts. Pure logic lives in
``campaign_core``; ``main.py`` calls ``tick`` every frame in play mode.
"""
import math
import time

from panda3d.core import LineSegs, Vec3, Mat4

from campaign_core import Campaign, CampaignSave, HoldInteraction, TOOLS, TOOL_LABELS, BY_ID
from gameplay_water import Zone
from interaction_anim import InteractionController, carry_for, CARRY_SPEED
from weather_fx import Wetness
import campaign_world as W

INTERACT_RANGE = 2.6
HOLD_TIMES = {
    "collect_tools": 0.8, "collect_pump": 1.2, "collect_barricades": 1.0,
    "clear_drain": 2.4, "clear_debris": 2.4, "collect_waste": 1.1,
    "deposit_waste": 1.0, "inspect": 1.6, "place_barricade": 1.4,
    "place_pump": 2.0, "start_pump": 1.6,
}

# Mission layouts. Each mission runs in its own loadable district, so these
# coordinates are local to that district's walkable mask (see districts.py).
LAYOUTS = {
    "m1": {  # Kere Market: main street plus the new east service lane
        "drains": [(4.61, -14), (4.61, 8), (-4.61, -8), (22.6, -6), (22.6, 16)],
        "waste": [(6.8, -18), (-6.2, -12), (6.5, 2), (-6.5, 6), (5.8, 16), (23.2, 2)],
        "rack": (6.9, -27.5), "bin": (7.6, -20.5),
        "zone_centre": (0.0, -2.0), "zone_radius": 24.0,
    },
    "m2": {  # West Residential: three house gates, two debris piles, low pocket
        "inspect": [(5.4, -22.0), (-5.4, 10.0), (-28.6, 30.0)],
        "debris": [(2.2, 12.0), (-2.2, -18.0)],
        "pump_spot": (0.0, -30.0), "van": (3.4, -44.0, 0),
        "zone_centre": (0.0, -20.0), "zone_radius": 26.0,
    },
    "m3": {  # North Underpass: sunken road under the bridge deck
        "inspect": [(0.0, 0.0)],
        "barricades": [(-6.5, -30.0), (6.5, -30.0), (0.0, 34.0)],
        "debris": (2.6, -2.0),
        "pump_spot": (5.5, 4.0),
        "van": (11.0, -36.0, 0),
        "zone_centre": (0.0, 0.0), "zone_radius": 22.0,
    },
}


class Interactable:
    def __init__(self, action, target_id, x, y, node=None, prompt="", tool=None):
        self.action = action
        self.target_id = str(target_id)
        self.x, self.y = float(x), float(y)
        self.node = node
        self.prompt = prompt
        self.tool = tool
        self.done = False


class CampaignGame:
    def __init__(self, app):
        self.app = app
        self.world = app.world
        self.campaign = Campaign(CampaignSave.read() or CampaignSave())
        self.reduced_flash = bool(self.campaign.save.reduced_flash)
        self.root = app.render.attachNewNode("operation monsoon")
        self.zone = None
        self.layout = None
        self.interactables = []
        self.nodes = {}
        self.hold = HoldInteraction(1.0)
        self.hold_target = None
        self.current_tool = "rake"
        self.tool_models = {}
        self.pump_node = None
        self.pump_fan = None
        self.pump_started_at = None
        self.water_surface = None
        self.marker = W.make_marker(self.root)
        self.highlight = W.highlight_ring(self.root)
        self.controller = InteractionController()
        self._pending_apply = None   # interactable awaiting its apply event
        self._thrown_bag = None      # (node, t, from_pos, to_pos)
        self._carry_pump_node = None
        self._pump_lamp = None
        self._discharge = None
        self._discharge_t = 0.0
        self._build_tool_models()
        self._last_removed = 0.0
        self.mission_started = False
        # M4 weather dressing: puddles, rain ripples and footstep splashes.
        self.wet = Wetness(self.root, self.world)

    # Grip rotation in the fist frame: the hand node's -Z runs down the
    # forearm, its local X is the fist tunnel, so a handle authored along +Z
    # is rolled onto X. Verified in evidence/campaign_m4/character/.
    GRIPS = {
        "rake": (0, 0, 90),
        "collector": (0, 0, 0),
        "shovel": (0, 0, 90),
        "pump": (0, 0, 90),
        "scanner": (0, 90, 0),
    }
    TWO_HANDED = ("rake", "shovel")

    # ---------------------------------------------------------- lifecycle
    def _build_tool_models(self):
        # M4: equipment is parented to the articulated hand joints only. If
        # the hand joint is missing the tool is not created at all, so no
        # root-attached model can ever float beside the character.
        actors = self.app.actors
        hand = getattr(actors, "hand_r", None)
        self._hand_ok = hand is not None and not hand.isEmpty()
        if not self._hand_ok:
            print("M4 ERROR: right-hand joint unavailable; equipment hidden", flush=True)
            self.tool_models = {}
        else:
            self.tool_models = {}
            for tool in TOOLS:
                model = W.make_tool_model(hand, tool)
                model.setHpr(*self.GRIPS.get(tool, (0, 0, 0)))
                model.hide()
                self.tool_models[tool] = model
        # Waste sack shown in the left hand while carrying, separate from
        # the equipped collector so equipping is not implied.
        lhand = getattr(actors, "hand_l", None)
        self._carry_bag_node = None
        if lhand is not None and not lhand.isEmpty():
            self._carry_bag_node = W.make_tool_model(lhand, "collector")
            self._carry_bag_node.setPos(0, 0, .06)
            self._carry_bag_node.hide()
        # Two-handed pump carry model. Parented to the right hand and
        # re-aligned between both fists every frame, never to the root.
        if self._hand_ok:
            self._carry_pump_node = W.make_carry_pump(hand)
            self._carry_pump_node.hide()
        else:
            self._carry_pump_node = None

    def save(self):
        try:
            self.campaign.save.write()
        except OSError:
            pass

    def start_mission(self, mission_id, replay=False):
        mission = self.campaign.start(mission_id, replay=replay)
        layout = LAYOUTS[mission_id]
        self.layout = layout
        self.zone = Zone(mission.zone)
        self.zone.set_rain(True)
        # M4.1: load this mission's own district before anything is staged, so
        # ground height, collision, navigation and the map all match.
        setter = getattr(self.app, "set_district", None)
        if setter is not None:
            setter(getattr(mission, "district_key", "market"))
        self._rebuild_wetness()
        if mission_id == "m3":
            self.world.transform("road", False)
        totals = self.campaign.TOTALS[mission_id]
        if mission_id == "m1":
            self.zone.set_drains(0, totals["drains"])
        self._clear_stage()
        self._stage_mission(mission_id, layout)
        self.reduced_flash = bool(self.campaign.save.reduced_flash)
        self.mission_started = True
        # Stay in INTRO until the cinematic is skipped or ends; play() flips
        # the runtime to ACTIVE via begin_play_from_intro().
        _owned = self._available_tools()
        self.current_tool = _owned[0] if _owned else None
        self._refresh_tool_model()
        self.app.actors.teleport(mission.spawn[0], mission.spawn[1], mission.heading)
        self.app.storm = mission.storm
        self.app.request_science_for(mission.rain_mm)
        return mission

    def _rebuild_wetness(self):
        """Puddles are sampled from the active district, so rebuild on switch."""
        old = getattr(self, "wet", None)
        if old is not None:
            try:
                old.destroy()
            except Exception:
                pass
        self.wet = Wetness(self.root, self.world)

    def _clear_stage(self):
        for node in getattr(self, "_stage_nodes", []):
            if node is not None and not node.isEmpty():
                node.removeNode()
        self._stage_nodes = []
        for iid in list(self.nodes):
            node = self.nodes.pop(iid)
            if node is not None and not node.isEmpty():
                node.removeNode()
        self.interactables = []
        if self.water_surface is not None and not self.water_surface.isEmpty():
            self.water_surface.removeNode()
        self.water_surface = None
        self.pump_node = None
        self.pump_fan = None
        self.hold.cancel()
        self.hold_target = None

    def _stage_mission(self, mission_id, layout):
        gz = self.world.ground_z
        self._stage_nodes = []
        _before = set(self.root.getChildren())
        if mission_id == "m1":
            for i, (x, y) in enumerate(layout["drains"], 1):
                node = W.make_drain(self.root, x, y, gz(x, y), f"d{i}")
                self.interactables.append(Interactable("clear_drain", f"d{i}", x, y, node,
                                                       "Hold E — rake the drain clear", "rake"))
            for i, (x, y) in enumerate(layout["waste"], 1):
                node = W.make_waste_pile(self.root, x, y, gz(x, y), f"w{i}")
                self.interactables.append(Interactable("collect_waste", f"w{i}", x, y, node,
                                                       "Hold E — collect waste", "collector"))
            x, y = layout["rack"]
            node = W.make_tool_rack(self.root, x, y, gz(x, y))
            self.interactables.append(Interactable("collect_tools", "rack", x, y, node,
                                                   "Hold E — collect rake and waste sack"))
            x, y = layout["bin"]
            node = W.make_collection_bin(self.root, x, y, gz(x, y))
            self.interactables.append(Interactable("deposit_waste", "bin", x, y, node,
                                                   "Hold E — deposit waste", "collector"))
        elif mission_id == "m2":
            for i, (x, y) in enumerate(layout["inspect"], 1):
                node = W.make_inspection_marker(self.root, x, y, gz(x, y), f"home{i}")
                self.interactables.append(Interactable("inspect", f"h{i}", x, y, node,
                                                       "Hold E — NADI scan this home", "scanner"))
            for i, (x, y) in enumerate(layout["debris"], 1):
                node = W.make_debris_pile(self.root, x, y, gz(x, y), f"debris{i}")
                self.interactables.append(Interactable("clear_debris", f"b{i}", x, y, node,
                                                       "Hold E — clear debris with rake or shovel"))
            x, y, h = layout["van"]
            node = W.make_van(self.root, x, y, gz(x, y), h)
            self.interactables.append(Interactable("collect_pump", "van", x - 1.6, y - 1.0, node,
                                                   "Hold E — collect the portable pump"))
            x, y = layout["pump_spot"]
            self.interactables.append(Interactable("place_pump", "spot", x, y, None,
                                                   "Marked pump position — hold E to place pump (tool 4)", "pump"))
            self._chalk(x, y)
        elif mission_id == "m3":
            x, y = layout["inspect"][0]
            node = W.make_inspection_marker(self.root, x, y, gz(x, y), "underpass")
            self.interactables.append(Interactable("inspect", "u1", x, y, node,
                                                   "Hold E — NADI scan the underpass", "scanner"))
            for i, (x, y) in enumerate(layout["barricades"], 1):
                self.interactables.append(Interactable("place_barricade", f"b{i}", x, y, None,
                                                       "Hold E — place barricade"))
                self._chalk(x, y)
            # Barricade pickup point at the response van (Mission 03 step 2).
            vx, vy, _vh = layout["van"]
            self.interactables.append(Interactable("collect_barricades", "van", vx - 1.2, vy + 1.6, None,
                                                   "Hold E — collect barricades (after scan)"))
            x, y = layout["debris"]
            node = W.make_debris_pile(self.root, x, y, gz(x, y), "blockage")
            self.interactables.append(Interactable("clear_debris", "block", x, y, node,
                                                   "Hold E — shovel the blockage clear", "shovel"))
            x, y, h = layout["van"]
            node = W.make_van(self.root, x, y, gz(x, y), h)
            self.interactables.append(Interactable("collect_pump", "van", x - 1.4, y + 0.8, node,
                                                   "Hold E — collect the portable pump"))
            x, y = layout["pump_spot"]
            self.interactables.append(Interactable("place_pump", "spot", x, y, None,
                                                   "Marked pump position — hold E to place pump (tool 4)", "pump"))
            self._chalk(x, y)
            self.app.actors.road_closed = True
        # District dressing: compact, mission-specific set dressing on the
        # shipped street geometry (no scientific grid stretch).
        if mission_id == "m1":
            self._stage_market(layout)
        elif mission_id == "m2":
            self._stage_residential(layout)
        elif mission_id == "m3":
            self._stage_underpass(layout)
        self._build_water_surface()
        self._stage_nodes = [c for c in self.root.getChildren() if c not in _before
                             and c is not self.water_surface and c is not self.marker
                             and c is not self.highlight]

    # ------------------------------------------------------ district dressing
    def _prop_box(self, x, y, z, w, d, h, colour, heading=0, name="district prop"):
        from gameplay import Mesh
        node = self.root.attachNewNode(name)
        node.setPos(x, y, z)
        node.setH(heading)
        m = Mesh()
        m.box(0, 0, h / 2, w, d, h, colour)
        m.attach(node, name)
        return node

    def _stage_market(self, layout):
        gz = self.world.ground_z
        # M4.1 side street: a waste yard and stalls behind the east frontage.
        for i, (x, y) in enumerate(((21.2, -8), (25.2, -2), (21.2, 10), (25.2, 24))):
            z = gz(x, y)
            self._prop_box(x, y, z, 1.5, 2.2, .92, "9a7a52", 0, "side stall %d" % i)
            self._prop_box(x, y, z + .92, 1.8, 2.5, .08, "c2542e" if i % 2 else "3f7d8c", 0, "stall canopy")
            for dx in (-.55, .55):
                for dy in (-.95, .95):
                    self._prop_box(x + dx, y + dy, z, .07, .07, 1.95, "6e5a44", 0, "canopy post")
        for (x, y) in ((23.2, -14), (23.2, 30)):
            z = gz(x, y)
            self._prop_box(x, y, z, 1.2, 1.2, .95, "3f7d5c", 0, "waste skip")
            self._prop_box(x, y, z + .95, 1.3, 1.3, .10, "2e5f45", 0, "skip lid")
        # Vendor stall canopies and crates along the east kerb (x~7.2).
        for i, y in enumerate((-16, -8, 2, 9, -24)):
            x = 7.3 if i % 2 == 0 else -7.3
            z = gz(x, y)
            self._prop_box(x, y, z, 1.6, 2.4, .95, "9a7a52", 0, "market stall %d" % i)
            self._prop_box(x, y, z + .95, 1.9, 2.7, .08, "c2542e" if i % 2 else "3f7d8c", 0, "stall canopy")
            for dx in (-.6, .6):
                for dy in (-1.0, 1.0):
                    self._prop_box(x + dx, y + dy, z, .07, .07, 2.05, "6e5a44", 0, "canopy post")
        # Crates and barrels near drains / waste area.
        for (x, y) in ((5.6, -12), (5.4, 6), (-5.6, -6), (-5.5, 12), (6.4, -21)):
            z = gz(x, y)
            self._prop_box(x, y, z, .55, .55, .5, "8a6a45", 15, "crate")
            self._prop_box(x, y, z + .5, .5, .5, .45, "7a5f3d", 40, "crate")
        for (x, y) in ((6.2, -5), (-6.0, 4), (5.9, 11)):
            z = gz(x, y)
            self._prop_box(x, y, z, .5, .5, .85, "4c6a8a", 0, "barrel")

    def _stage_residential(self, layout):
        gz = self.world.ground_z
        # The district already builds the houses, walls and gates. This adds
        # only the mission kit: sandbags at the pocket, a pump board and the
        # flooded doorstep markers the scanner reads.
        px, py = layout["pump_spot"]
        z = gz(px, py)
        for i in range(6):
            self._prop_box(px - 2.6 + i * .52, py + 2.6, z, .50, .34, .22, "b3a88c", 0, "sandbag")
        self._prop_box(px + 2.8, py - 2.4, z, .10, .10, 1.9, "526365", 0, "pump board post")
        self._prop_box(px + 2.8, py - 2.4, z + 1.9, 1.5, .06, .55, "e8e4d8", 0, "pump board")
        for (hx, hy) in layout["inspect"]:
            zz = gz(hx, hy)
            self._prop_box(hx, hy, zz, .9, .9, .05, "9aa08e", 0, "flooded doorstep")

    def _stage_underpass(self, layout):
        gz = self.world.ground_z
        # The district builds the cut, deck, walls and diversion. This adds
        # the stopped traffic queue and the response kit on the approach.
        for (x, y, w, d, h, c, name) in (
                (-4.8, 38.0, 2.4, 6.4, 2.6, "26747b", "stopped bus"),
                (4.6, 40.0, 1.5, 3.0, 1.5, "e5b23c", "stopped auto"),
                (-4.6, 45.0, 1.7, 4.0, 1.4, "64839a", "stopped car")):
            z = gz(x, y)
            self._prop_box(x, y, z + .30, w, d, h, c, 0, name)
            self._prop_box(x, y, z + h + .30, w * .92, d * .62, .55, "2b3a40", 0, name + " cabin")
            self._prop_box(x, y, z + h * .62, w + .04, d * .70, h * .26, "2b3a40", 0, name + " windows")
            for wx in (-w * .46, w * .46):
                for wy in (-d * .32, d * .32):
                    self._prop_box(x + wx, y + wy, z, .22, .70, .62, "20262a", 0, name + " wheel")
        for i in range(5):
            self._prop_box(-8.6 + i * 4.3, 30.0, gz(-8.6 + i * 4.3, 30.0), .34, .34, .62, "df763b", 0, "diversion cone")
        vx, vy, _vh = layout["van"]
        self._prop_box(vx + 1.6, vy - 2.4, gz(vx + 1.6, vy - 2.4), .9, .9, .55, "c25a2b", 0, "hose reel")

    def _chalk(self, x, y):
        node = self.root.attachNewNode("chalk mark")
        node.setPos(x, y, self.world.ground_z(x, y) + .04)
        ls = LineSegs()
        ls.setThickness(2.2)
        ls.setColor(1, .91, .66, 1)
        for i in range(33):
            a = i * math.pi / 16
            p = (math.cos(a) * .8, math.sin(a) * .8, 0)
            (ls.moveTo if i == 0 else ls.drawTo)(*p)
        node.attachNewNode(ls.create())
        node.setLightOff()
        return node

    def _build_water_surface(self):
        """Local flat sheet over the mission zone; height follows zone depth."""
        from panda3d.core import Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat, GeomVertexWriter
        data = GeomVertexData("gameplay water", GeomVertexFormat.getV3c4(), Geom.UHStatic)
        v = GeomVertexWriter(data, "vertex"); c = GeomVertexWriter(data, "color")
        tris = GeomTriangles(Geom.UHStatic)
        # Irregular, terrain-following outline: a radial sheet whose edge
        # radius is modulated so floodwater never ends on a straight line.
        rings, segments = 13, 48
        v.addData3(0, 0, 0); c.addData4(.21, .35, .35, .90)
        for ring in range(1, rings + 1):
            u = ring / rings
            for seg in range(segments):
                a = 2 * math.pi * seg / segments
                edge = 1.0 + .10 * math.sin(3 * a + 1.1) + .06 * math.sin(5 * a + .4)
                r = u * edge
                v.addData3(math.cos(a) * r, math.sin(a) * r, 0)
                alpha = .90 * (1.0 - .55 * u * u)
                c.addData4(.21, .35, .35, alpha)
        for seg in range(segments):
            nxt = (seg + 1) % segments
            tris.addVertices(0, 1 + seg, 1 + nxt)
        for ring in range(1, rings):
            base = 1 + (ring - 1) * segments
            nxt_base = base + segments
            for seg in range(segments):
                nxt = (seg + 1) % segments
                tris.addVertices(base + seg, nxt_base + seg, nxt_base + nxt)
                tris.addVertices(base + seg, nxt_base + nxt, base + nxt)
        geom = Geom(data); geom.addPrimitive(tris)
        node = GeomNode("gameplay flood sheet"); node.addGeom(geom)
        sheet = self.root.attachNewNode(node)
        sheet.setTransparency(True); sheet.setTwoSided(True)
        centre = self.layout["zone_centre"]; radius = self.layout["zone_radius"]
        sheet.setPos(centre[0], centre[1], self.world.ground_z(centre[0], centre[1]))
        sheet.setScale(radius, radius, 1)
        sheet.setColorScale(1, 1, 1, .85)
        self.water_surface = sheet

    # ---------------------------------------------------------- tools
    def _available_tools(self):
        """Tools owned during THIS mission.

        Mission 01 always starts empty: the rack supplies the kit, so a stale
        save (or a replay) can never show a rake the player has not collected.
        Later missions carry the kit the campaign has already awarded.
        """
        rt = self.campaign.runtime
        own = set()
        if rt is not None:
            c = rt.counters
            for key, tool in (("has_rake", "rake"), ("has_collector", "collector"),
                              ("has_pump", "pump")):
                if c.get(key):
                    own.add(tool)
            if rt.mission_id == "m1":
                return [t for t in TOOLS if t in own]
        own |= {t for t in self.campaign.save.owned_tools if t in TOOLS}
        return [t for t in TOOLS if t in own]

    def select_tool(self, index):
        tools = self._available_tools()
        if 0 <= index < len(TOOLS):
            tool = TOOLS[index]
            if tool in tools:
                self.current_tool = tool
                self._refresh_tool_model()
                return True, TOOL_LABELS[tool]
        return False, "Tool not collected yet."

    def _refresh_tool_model(self):
        rt = self.campaign.runtime
        # No equipment is shown outside live play (cinematics, menus).
        in_play = getattr(self.app, "mode", "play") == "play"
        owned = self._available_tools()
        pump_carried = bool(rt and rt.counters.get("has_pump") and not rt.counters.get("pump_placed") and self.pump_node is None)
        if self.current_tool not in owned:
            self.current_tool = owned[0] if owned else None
        for tool, model in self.tool_models.items():
            show = (in_play and tool == self.current_tool and tool in owned
                    and not (tool == "pump" and pump_carried))
            model.show() if show else model.hide()
        bag = getattr(self, "_carry_bag_node", None)
        if bag is not None and not bag.isEmpty():
            carrying = bool(rt and rt.counters.get("carrying", 0) > 0)
            bag.show() if (in_play and carrying) else bag.hide()
        self._refresh_carry_pump()

    def _refresh_carry_pump(self):
        node = getattr(self, "_carry_pump_node", None)
        if node is None or node.isEmpty():
            return
        rt = self.campaign.runtime
        carrying = bool(rt and rt.counters.get("has_pump") and not rt.counters.get("pump_placed") and self.pump_node is None)
        if carrying:
            node.show()
        else:
            node.hide()
    


    def align_held_tools(self):
        """Keep a two-handed handle in BOTH fists: the shaft direction is the
        line between the animated right and left hand joints, so the left
        hand grips the handle instead of hovering beside it."""
        models = getattr(self, "tool_models", {})
        tool = self.current_tool
        if tool not in self.TWO_HANDED or tool not in models:
            return
        model = models[tool]
        if model.isEmpty() or model.isHidden():
            return
        actors = self.app.actors
        left = getattr(actors, "hand_l", None)
        right = getattr(actors, "hand_r", None)
        if left is None or right is None or left.isEmpty() or right.isEmpty():
            return
        ref = self.root
        r = right.getPos(ref)
        l = left.getPos(ref)
        gripping = bool(self.controller.active
                        and self.controller.kind in ("rake_op", "shovel_op"))
        if gripping:
            axis = r - l        # model +Z = head -> grip, i.e. up the shaft
            if axis.length() < .10:
                return
            axis.normalize()
        else:
            # Carrying: the shaft is held upright beside the leg, not aimed
            # at the free hand. +Z (grip to head is -Z) tilts slightly back.
            axis = Vec3(0, -.70, .71)
            axis.normalize()
        ref_up = Vec3(0, 0, 1)
        if abs(axis.dot(ref_up)) > .95:
            ref_up = Vec3(0, 1, 0)
        x_axis = ref_up.cross(axis)
        x_axis.normalize()
        y_axis = axis.cross(x_axis)
        # Panda3D uses row vectors, so translation lives in the last row.
        mat = Mat4(x_axis.x, x_axis.y, x_axis.z, 0,
                   y_axis.x, y_axis.y, y_axis.z, 0,
                   axis.x, axis.y, axis.z, 0,
                   r.x, r.y, r.z, 1)
        parent_inv = Mat4(right.getMat(ref))
        parent_inv.invertInPlace()
        # Panda composes row-vector style: world = local * parent.
        model.setMat(mat * parent_inv)

    def align_carry_pump(self):
        """Seat the carried pump between both fists."""
        node = getattr(self, "_carry_pump_node", None)
        if node is None or node.isEmpty() or node.isHidden():
            return
        actors = self.app.actors
        left = getattr(actors, "hand_l", None)
        right = getattr(actors, "hand_r", None)
        if left is None or right is None:
            return
        ref = self.root
        r = right.getPos(ref)
        l = left.getPos(ref)
        mid = (r + l) * .5
        heading = actors.player.root.getH(ref)
        a = math.radians(heading)
        # body-forward basis: +Y is the character's facing
        fwd = Vec3(-math.sin(a), math.cos(a), 0)
        side = Vec3(math.cos(a), math.sin(a), 0)
        origin = mid - Vec3(0, 0, .46) + fwd * .10
        mat = Mat4(side.x, side.y, side.z, 0,
                   fwd.x, fwd.y, fwd.z, 0,
                   0, 0, 1, 0,
                   origin.x, origin.y, origin.z, 1)
        parent_inv = Mat4(right.getMat(ref))
        parent_inv.invertInPlace()
        node.setMat(mat * parent_inv)

    def equipment_text(self):
        owned = set(self._available_tools())
        parts = []
        for i, tool in enumerate(TOOLS, 1):
            label = TOOL_LABELS[tool].split(" ", 1)[-1]
            if tool not in owned:
                label += " (locked)"
            elif tool == self.current_tool:
                label += " *"
            parts.append(f"{i} {label}")
        return "   ".join(parts)

    # ---------------------------------------------------------- interaction
    def nearest(self):
        p = self.app.actors.position
        best, best_d = None, INTERACT_RANGE
        best_tool_ok = False
        for it in self.interactables:
            if it.done:
                continue
            # You cannot place a pump you are not carrying; do not offer
            # the placement spot before collection.
            if it.action == "place_pump":
                rt = self.campaign.runtime
                if not (rt and rt.counters.get("has_pump") and not rt.counters.get("pump_placed")):
                    continue
            d = math.hypot(it.x - p.x, it.y - p.y)
            if d >= INTERACT_RANGE:
                continue
            tool_ok = it.tool is None or it.tool == self.current_tool or (
                it.action == "clear_debris" and self.current_tool in ("rake", "shovel"))
            if best is None or (tool_ok and not best_tool_ok) or (tool_ok == best_tool_ok and d < best_d):
                best, best_d, best_tool_ok = it, d, tool_ok
        return best

    def prompt_for(self, it):
        if it is None:
            return ""
        return it.prompt

    def hold_started(self, it):
        if not self.controller.begin(it.action):
            return
        self.hold_target = it
        self._pending_apply = it
        self.controller.set_holding(True)
        # ALIGN: turn the character to face the target.
        p = self.app.actors.position
        heading = math.degrees(math.atan2(-(it.x - p.x), it.y - p.y))
        actors = self.app.actors
        try:
            actors._player_heading = heading
        except Exception:
            pass
        try:
            actors.player.root.setH(heading)
        except Exception:
            pass
        working = getattr(actors, "set_working", None)
        if working:
            working(True)

    def hold_cancelled(self):
        self.controller.cancel()
        self.controller.set_holding(False)
        self.hold_target = None
        self._pending_apply = None
        actors = self.app.actors
        working = getattr(actors, "set_working", None)
        if working:
            working(False)
        pose = getattr(actors, "set_interaction_pose", None)
        if pose:
            pose(None)

    def _controller_event(self, ev):
        """Route one controller event. Gameplay applies exactly once, at
        the event named for the action (grab / release / complete)."""
        it = self._pending_apply
        actors = self.app.actors
        if ev.startswith("apply:"):
            if it is not None:
                if it.action == "deposit_waste":
                    # Counter updates when the thrown bag lands in the bin
                    # (handled in tick); the release event already launched it.
                    return
                self._apply_interactable(it)
                self._pending_apply = None
                self.hold_target = None
                working = getattr(actors, "set_working", None)
                if working:
                    working(False)
            return
        if ev == "complete" and it is not None:
            # Operate actions (rake/shovel/scan) apply at completion; the
            # controller guarantees this event fires exactly once.
            self._apply_interactable(it)
            self._pending_apply = None
            self.hold_target = None
            working = getattr(actors, "set_working", None)
            if working:
                working(False)
            return
        if ev == "grab" and it is not None:
            # Visual attach happens at the grab frame; the pump carry model
            # appears now and the world node is consumed by _apply.
            if it.action == "collect_pump":
                self._refresh_carry_pump()
            return
        if ev == "release" and it is not None:
            if it.action == "deposit_waste":
                self._launch_bag(it)
            elif it.action in ("place_pump", "place_barricade"):
                if self._carry_pump_node is not None and not self._carry_pump_node.isEmpty():
                    self._carry_pump_node.hide()
            return
        if ev == "cancelled":
            self._pending_apply = None
            self.hold_target = None
            working = getattr(actors, "set_working", None)
            if working:
                working(False)
            return

    def _launch_bag(self, it):
        """Short ballistic flight from the hands into the collection bin.
        The deposit counter updates when the bag reaches the bin."""
        actors = self.app.actors
        p = actors.position
        from panda3d.core import Vec3
        start = Vec3(p.x, p.y, p.z + 1.15)
        bx, by = it.x, it.y
        target = Vec3(bx, by, self.world.ground_z(bx, by) + 1.05)
        bag = W.make_tool_model(self.root, "collector")
        bag.setPos(start)
        self._thrown_bag = (bag, 0.0, start, target, it)
        self._pending_deposit = it

    def _apply_interactable(self, it):
        ok, message = self.campaign.apply(it.action, it.target_id, tool=self.current_tool)
        if message:
            self.app.show_message(message)
        if not ok:
            return False
        # Reusable targets stay available; a blocked drain needs several
        # strokes (100 / 75 / 50 / 25 / 0 %). Deposit repeats per load.
        if it.action not in ("deposit_waste", "clear_drain"):
            it.done = True
        rt = self.campaign.runtime
        if it.action == "clear_drain":
            blocked = self.campaign.blockage(it.target_id)
            self.zone.set_capacity(self.campaign.drain_capacity())
            debris = it.node.getPythonTag("debris") if it.node else None
            if blocked > 0.001:
                # One stroke removes a quarter of the litter; what is left
                # stays visible on the grate.
                if debris is not None:
                    debris.setScale(max(.25, blocked))
            else:
                if debris is not None:
                    debris.removeNode()
                it.done = True
                self._start_drain_flow(it)
            self.app.actors.set_site_activity(0, "work", True)
        elif it.action == "collect_waste":
            if it.node is not None:
                it.node.removeNode()
        elif it.action == "clear_debris":
            if it.node is not None:
                it.node.removeNode()
        elif it.action == "inspect":
            pass
        elif it.action == "place_pump":
            self.place_pump_node()
        elif it.action == "start_pump":
            self.zone.set_pump(True)
            self.pump_started_at = time.monotonic()
            if self._pump_lamp is not None and not self._pump_lamp.isEmpty():
                self._pump_lamp.show()
        elif it.action == "place_barricade":
            idx = int(it.target_id[1:]) - 1
            bx, by = self.layout["barricades"][idx]
            cy = self.layout["zone_centre"][1]
            heading = 90 if abs(bx) > abs(by - cy) else 0
            W.make_barricade(self.root, bx, by, self.world.ground_z(bx, by), heading)
            # Radius kept below the player's own sampling margin so a player
            # who just placed this barricade can always step away from it.
            self.world.blocks.append((bx, by, .6))
        self._refresh_carry_pump()
        self._refresh_tool_model()
        self.save()
        return True

    def _update_discharge(self, dt):
        """Pump discharge stream: droplets cycle along the discharge hose
        exit; their speed follows the simulated zone removal rate."""
        if self.pump_node is None or self.pump_node.isEmpty():
            return
        if self._discharge is None or self._discharge.isEmpty():
            from gameplay import Mesh
            self._discharge = self.pump_node.attachNewNode("discharge stream")
            m = Mesh()
            for i in range(6):
                m.box(0, 0, 0, .07, .07, .07, "7fc6d8")
            # Grouped under one node; per-droplet motion below moves parts
            # via separate holder nodes on first use.
            self._droplets = []
            for i in range(6):
                holder = self._discharge.attachNewNode("droplet %d" % i)
                dm = Mesh()
                dm.box(0, 0, 0, .07, .07, .07, "7fc6d8")
                dm.attach(holder, "drop")
                self._droplets.append(holder)
        rate = max(.2, min(2.2, self.zone.removed_m3 / max(1.0, getattr(self, "_mission_elapsed", 1.0))))
        self._discharge_t = (self._discharge_t + dt * .6 * rate) % 1.0
        # Path: discharge neck (.05,.12,.78) -> hose tail (-.18,2.5,.08) -> fall
        path = [(.05, .12, .82), (.02, .55, .58), (-.05, 1.15, .32),
                (-.12, 1.8, .16), (-.18, 2.5, .10), (-.20, 2.75, .06)]
        for i, holder in enumerate(self._droplets):
            u = (self._discharge_t + i / 6.0) % 1.0
            seg = min(len(path) - 2, int(u * (len(path) - 1)))
            local = u * (len(path) - 1) - seg
            x = path[seg][0] + (path[seg + 1][0] - path[seg][0]) * local
            y = path[seg][1] + (path[seg + 1][1] - path[seg][1]) * local
            z = path[seg][2] + (path[seg + 1][2] - path[seg][2]) * local
            holder.setPos(x, y, z)

    def place_pump_node(self):
        x, y = self.layout["pump_spot"]
        self.pump_node = W.make_pump(self.root, x, y, self.world.ground_z(x, y))
        self.pump_fan = self.pump_node.getPythonTag("fan")
        # Green running lamp, hidden until the pump starts.
        self._pump_lamp = self.pump_node.attachNewNode("pump running lamp")
        self._pump_lamp.setPos(-.30, -.28, .80)
        from gameplay import Mesh as _Mesh
        lm = _Mesh()
        lm.box(0, 0, 0, .10, .10, .10, "51e08a")
        lm.attach(self._pump_lamp, "green lamp")
        self._pump_lamp.hide()
        start = Interactable("start_pump", "pump", x, y, self.pump_node,
                             "Hold E — start the pump")
        self.interactables.append(start)

    # ------------------------------------------------------- diagnostics
    def diagnostics_text(self):
        """Interaction diagnostic readout (F3). Hidden in normal play."""
        rt = self.campaign.runtime
        near = self.nearest()
        c = rt.counters if rt else {}
        block = self.campaign.blockage(near.target_id) if near and near.action == "clear_drain" else None
        depth = self.zone.depth if self.zone else 0.0
        ctrl = self.controller
        lines = ["INTERACTION DIAGNOSTIC (F3)",
                 f"mode {self.app.mode}  mission {rt.mission_id if rt else '-'}",
                 f"target id   {near.target_id if near else '-'}  "
                 f"action {(near.action if near else '-')}",
                 f"distance    {(math.hypot(near.x - self.app.actors.position.x, near.y - self.app.actors.position.y) if near else 0):.2f} m",
                 f"tool        {self.current_tool or '-'}  "
                 f"owned {','.join(self._available_tools()) or '-'}",
                 "blockage    " + (f"{block:.0%}" if block is not None else "-"),
                 f"capacity    {self.campaign.drain_capacity():.0%}",
                 f"depth       {depth:.3f} m   target {self.campaign.mission().target_depth:.2f} m",
                 f"action state {ctrl.state}  kind {ctrl.kind}  "
                 f"frac {ctrl.fraction:.2f}  applied {ctrl.applied}"]
        return "\n".join(lines)

    def _start_drain_flow(self, it):
        """Visible suction at a cleared grate: a small animated swirl."""
        if it.node is None or it.node.isEmpty():
            return
        from panda3d.core import LineSegs
        flow = it.node.attachNewNode("drain flow")
        flow.setPos(0, 0, .06)
        ls = LineSegs()
        ls.setThickness(2.0)
        ls.setColor(.62, .86, .92, 1)
        for ring in range(3):
            r = .12 + ring * .10
            for i in range(25):
                a = i * 2 * math.pi / 24
                p = (math.cos(a) * r, math.sin(a) * r, -.01 * ring)
                (ls.moveTo if i == 0 else ls.drawTo)(*p)
        flow.attachNewNode(ls.create())
        flow.setLightOff()
        self._flows = getattr(self, "_flows", [])
        self._flows.append([flow, 0.0])

    def _update_flows(self, dt):
        for entry in getattr(self, "_flows", []):
            node, t = entry
            if node.isEmpty():
                continue
            t += dt
            entry[1] = t
            node.setScale(1.0 + .12 * math.sin(t * 3.4))
            node.setR((t * 130) % 360)

    # ---------------------------------------------------------- per-frame
    def tick(self, dt, holding_e):
        rt = self.campaign.runtime
        if rt is None or rt.phase != "ACTIVE":
            return None
        # Water simulation (gameplay approximation; see gameplay_water docstring).
        self.zone.step(dt)
        depth = self.zone.depth
        # Track all outflow (drains + pump) as simulated water removed.
        self.campaign.record_water_removed(self.zone.removed_m3 - getattr(self, "_last_removed", 0.0))
        self._last_removed = self.zone.removed_m3
        if self.water_surface is not None and not self.water_surface.isEmpty():
            centre = self.layout["zone_centre"]
            base = self.world.ground_z(centre[0], centre[1])
            self.water_surface.setZ(base + max(0.02, depth * .92))
            self.water_surface.show() if depth > .03 else self.water_surface.hide()
        # Marker + highlight above the nearest objective target.
        target = self.current_target_xy()
        if target is not None:
            self.marker.setPos(target[0], target[1], self.world.ground_z(target[0], target[1]))
            self.marker.show()
        else:
            self.marker.hide()
        near = self.nearest()
        if near is not None:
            self.highlight.setPos(near.x, near.y, self.world.ground_z(near.x, near.y))
            self.highlight.show()
        else:
            self.highlight.hide()
        # Hold-E interaction via the M3 animation controller. Gameplay is
        # applied at the grab/release/complete event, never before.
        # A started hold stays bound to its target even if another
        # interactable becomes nearer mid-hold (the player is stationary).
        if holding_e and self.hold_target is None and not self.controller.active:
            if near is not None:
                self.hold_started(near)
        self.controller.set_holding(bool(holding_e) and self.hold_target is not None)
        for ev in self.controller.update(dt):
            self._controller_event(ev)
        if not self.controller.active:
            self.hold_target = None
        # Thrown waste bag: short ballistic arc into the bin; the deposit
        # counter is applied when the bag lands, not at release.
        if getattr(self, "_thrown_bag", None) is not None:
            bag, t, start, target, it = self._thrown_bag
            t += dt / .45
            if t >= 1.0:
                if it is not None:
                    self._apply_interactable(it)
                bag.removeNode()
                self._thrown_bag = None
            else:
                x = start.x + (target.x - start.x) * t
                y = start.y + (target.y - start.y) * t
                z = start.z + (target.z - start.z) * t + .28 * 4 * t * (1 - t)
                bag.setPos(x, y, z)
                bag.setHpr(t * 160, t * 220, 0)
                self._thrown_bag = (bag, t, start, target, it)
        # Live carry mode/speed + articulated interaction pose.
        actors = self.app.actors
        counters = rt.counters if rt else {}
        pumping = bool(counters.get("has_pump") and not counters.get("pump_placed")
                       and self.pump_node is None)
        carry = carry_for(self.controller.state if self.controller.active else "idle",
                          counters.get("carrying", 0), self.current_tool, pumping)
        set_carry = getattr(actors, "set_carry_mode", None)
        if set_carry:
            set_carry(carry)
        self._drive_pose(carry)
        align = getattr(self, "align_held_tools", None)
        if align:
            align()
        self.align_carry_pump()
        self._update_flows(dt)
        moving = getattr(actors, "velocity", None) is not None and actors.velocity.length() > .6
        self.wet.update(dt, getattr(self.app, "storm", 0.0), actors.position, moving)
        # Progressive debris shrink while raking/shovelling (the tagged
        # debris child only, never the grate/fixture).
        if self.controller.active and self.controller.kind in ("rake_op", "shovel_op") and self._pending_apply is not None and self._pending_apply.node is not None:
            node = self._pending_apply.node.getPythonTag("debris") or self._pending_apply.node
            s = 1.0 - .55 * self.controller.fraction
            node.setScale(max(.35, s))
        self._mission_elapsed = getattr(self, "_mission_elapsed", 0.0) + dt
        # Pump operation feedback: fan spin, vibration, status lamp and a
        # discharge stream whose pace follows the simulated removal rate.
        if self.pump_fan is not None and self.zone.pump_on:
            self.pump_fan.setR(self.pump_fan.getR() + dt * 540)
            if self.pump_node is not None and hasattr(self, "_vibe_t"):
                self._vibe_t += dt
                if self.pump_node is not None:
                    z = self.world.ground_z(self.layout["pump_spot"][0], self.layout["pump_spot"][1])
                    self.pump_node.setZ(z + .004 * ((self._vibe_t * 47) % 2))
            self._update_discharge(dt)
        event = self.campaign.update(dt, depth)
        if event == "completed":
            self.app.campaign_completed()
        return event

    def _drive_pose(self, carry):
        """Map controller state -> articulated pose name + phase.

        The skeleton does the bending: the root is never rotated to fake it.
        """
        actors = self.app.actors
        drive = getattr(actors, "set_action_pose", None)
        if drive is None:
            return
        c = self.controller
        rt = self.campaign.runtime
        counters = rt.counters if rt else {}
        it = self._pending_apply
        name, t, weight, legs = None, 0.0, 0.0, True
        if c.active:
            weight = 1.0
            if c.kind == "rake_op":
                name, t = "rakework", c.stroke_phase
            elif c.kind == "shovel_op":
                name, t = "shovelwork", c.stroke_phase
            elif it is not None and it.action == "deposit_waste":
                name, t = "throw", c.fraction
            elif it is not None and it.action == "place_pump":
                name, t = "put_down_pump", c.fraction
            elif it is not None and it.action == "place_barricade":
                name, t = "barricade", c.fraction
            elif it is not None and it.action == "inspect":
                name, t = "scan", c.fraction
            else:
                name, t = "pickup", c.fraction
        elif carry == "pump":
            name, t, legs, weight = "carry_pump", 0.0, False, 1.0
        elif counters.get("carrying", 0) > 0:
            name, t, legs, weight = "carry_bag", float(getattr(actors, "phase", 0.0)), False, 1.0
        elif self.current_tool in ("rake", "shovel"):
            name, t, legs, weight = "carry_tool", 0.0, False, 1.0
        drive(name, t, weight, carry) if name else drive(None)

    def current_target_xy(self):
        rt = self.campaign.runtime
        if rt is None:
            return None
        c = rt.counters
        mid = rt.mission_id
        layout = self.layout
        if mid == "m1":
            if not c.get("has_rake"):
                return layout["rack"]
            if c.get("drains", 0) < 5:
                for i, xy in enumerate(layout["drains"], 1):
                    if not c.get(f"drain:d{i}"):
                        return xy
            if c.get("waste_deposited", 0) < 6:
                if c.get("carrying", 0) > 0:
                    return layout["bin"]
                for i, xy in enumerate(layout["waste"], 1):
                    if not c.get(f"waste:w{i}"):
                        return xy
            if c.get("carrying", 0) > 0:
                return layout["bin"]
            return layout["bin"]
        if mid == "m2":
            if c.get("inspect", 0) < 3:
                for i, xy in enumerate(layout["inspect"], 1):
                    if not c.get(f"inspect:h{i}"):
                        return xy
            if c.get("debris", 0) < 2:
                for i, xy in enumerate(layout["debris"], 1):
                    if not c.get(f"debris:b{i}"):
                        return xy
            if not c.get("has_pump"):
                return (layout["van"][0] - 1.6, layout["van"][1] - 1.0)
            if not c.get("pump_placed"):
                return layout["pump_spot"]
            return layout["pump_spot"]
        if mid == "m3":
            if c.get("inspect", 0) < 1:
                return layout["inspect"][0]
            if c.get("barricades", 0) < 3:
                for i, xy in enumerate(layout["barricades"], 1):
                    if not c.get(f"barricade:b{i}"):
                        return xy
            if c.get("debris", 0) < 1:
                return layout["debris"]
            if not c.get("has_pump"):
                return (layout["van"][0] - 1.4, layout["van"][1] + .8)
            return layout["pump_spot"]
        return None

    def results(self):
        return self.campaign.results_text()

    def restart(self):
        rt = self.campaign.runtime
        if rt is None:
            return None
        return self.start_mission(rt.mission_id, replay=True)
