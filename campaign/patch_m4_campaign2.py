"""Second M4 patch: articulated pose driving from the interaction controller,
per-stroke drain cleaning with flowing-water feedback, a shaped water sheet
instead of a rectangle, and the hidden diagnostic overlay."""
from pathlib import Path

# ------------------------------------------------------------- water model
p = Path(__file__).with_name("gameplay_water.py")
src = p.read_text(encoding="utf8")
src = src.replace('''    def set_drains(self, cleared, total):
        self.drains_cleared = int(cleared)
        self.drains_total = max(0, int(total))''',
'''    def set_drains(self, cleared, total):
        self.drains_cleared = int(cleared)
        self.drains_total = max(0, int(total))

    def set_capacity(self, fraction):
        """Partial blockages still pass some water: capacity is fractional."""
        self.drains_cleared = max(0.0, min(1.0, float(fraction))) * max(1, self.drains_total)''')
p.write_text(src, encoding="utf8")

# ------------------------------------------------------------- campaign_game
p = Path(__file__).with_name("campaign_game.py")
src = p.read_text(encoding="utf8")

# --- per-stroke drain cleaning
src = src.replace('''        # Reusable targets (bin) stay available; one-shot actions consume
        # their interactable. Deposit is repeatable per load of waste.
        if it.action != "deposit_waste":
            it.done = True''',
'''        # Reusable targets stay available; a blocked drain needs several
        # strokes (100 / 75 / 50 / 25 / 0 %). Deposit repeats per load.
        if it.action not in ("deposit_waste", "clear_drain"):
            it.done = True''')

src = src.replace('''        if it.action == "clear_drain":
            self.zone.set_drains(rt.counters.get("drains", 0), 5)
            debris = it.node.getPythonTag("debris") if it.node else None
            if debris is not None:
                debris.removeNode()
            self.app.actors.set_site_activity(0, "work", True)''',
'''        if it.action == "clear_drain":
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
            self.app.actors.set_site_activity(0, "work", True)''')

# --- diagnostic + flow helpers, inserted before the per-frame section
src = src.replace('''    # ---------------------------------------------------------- per-frame''',
'''    # ------------------------------------------------------- diagnostics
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
        return "\\n".join(lines)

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

    # ---------------------------------------------------------- per-frame''')

# --- pose driving in tick
src = src.replace('''        # Live interaction pose + carry mode/speed for the character.
        actors = self.app.actors
        counters = rt.counters if rt else {}
        carry = carry_for(self.controller.state if self.controller.active else "idle",
                          counters.get("carrying", 0), self.current_tool,
                          bool(counters.get("has_pump") and not counters.get("pump_placed") and self.pump_node is None))
        set_carry = getattr(actors, "set_carry_mode", None)
        if set_carry:
            set_carry(carry)
        set_pose = getattr(actors, "set_interaction_pose", None)
        if set_pose:
            set_pose(pose_for(self.controller, walk_phase=getattr(actors, "phase", 0.0), carrying=carry))
        # M3.1: drive authored skeletal clips from the controller state.
        # When no interaction is active, carry clips keep the pose alive
        # while walking (pumpcarry) or stop forcing a clip (handled below).
        set_clip = getattr(actors, "set_pose_clip", None)
        if set_clip:
            clip_name = None
            if self.controller.active:
                kind = self.controller.kind
                state = self.controller.state
                it = self._pending_apply
                if getattr(self, "_thrown_bag", None) is not None or kind == "throw":
                    clip_name = "throw"
                elif kind == "rake_op":
                    clip_name = "rakework"
                elif kind == "shovel_op":
                    clip_name = "shovelwork"
                elif kind in ("place_pump",) or (it is not None and it.action == "place_pump"):
                    clip_name = "pumpplace"
                elif it is not None and it.action == "place_barricade":
                    clip_name = "barricade"
                elif state in ("align", "reach", "grab", "lift"):
                    clip_name = "pickup"
                elif state == "lower":
                    clip_name = "pumpplace" if (it is not None and it.action == "place_pump") else "pickup"
            elif carry == "pump":
                clip_name = "pumpcarry"
            set_clip(clip_name, 1.0 if clip_name else 0.0)''',
'''        # Live carry mode/speed + articulated interaction pose.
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
        self._update_flows(dt)''')

# --- pose selector, inserted before current_target_xy
src = src.replace('''    def current_target_xy(self):''',
'''    def _drive_pose(self, carry):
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
            name, t, legs = "carry_pump", 0.0, False
        elif counters.get("carrying", 0) > 0:
            name, t, legs = "carry_bag", float(getattr(actors, "phase", 0.0)), False
        elif self.current_tool in ("rake", "shovel"):
            name, t, legs = "carry_tool", 0.0, False
        drive(name, t, weight, carry) if name else drive(None)

    def current_target_xy(self):''')

# --- shaped water sheet
src = src.replace('''        for p in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.addData3(p[0], p[1], 0); c.addData4(.20, .34, .34, .82)
        tris.addVertices(0, 1, 2); tris.addVertices(0, 2, 3)''',
'''        # Irregular, terrain-following outline: a radial sheet whose edge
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
                tris.addVertices(base + seg, nxt_base + nxt, base + nxt)''')

p.write_text(src, encoding="utf8")
print("patched gameplay_water.py, campaign_game.py")
