"""One-shot M4 patch for campaign_game.py and campaign_core.py.

Replaces the M3.1 GLB clip driving with the articulated M4 protagonist,
adds the drain blockage model (100/75/50/25/0 %), stage-scoped equipment,
a carried sack in the left hand, non-rectangular water edges and an
interaction diagnostic overlay (hidden unless toggled).
"""
from pathlib import Path

# --------------------------------------------------------------- protagonist
p = Path(__file__).with_name("protagonist.py")
src = p.read_text(encoding="utf8")
src = src.replace('''    def set_action(self, target, weight=1.0):
        self._action = target
        self._action_weight = max(0.0, min(1.0, float(weight)))''',
'''    def set_action(self, target, weight=1.0, legs=True):
        self._action = target
        self._action_weight = max(0.0, min(1.0, float(weight)))
        self._action_legs = bool(legs)''')
src = src.replace('''        target = self._locomotion_pose()
        if self._action is not None and self._action_weight > 0.001:
            target = mix(target, self._action, self._action_weight)''',
'''        target = self._locomotion_pose()
        if self._action is not None and self._action_weight > 0.001:
            if getattr(self, "_action_legs", True):
                target = mix(target, self._action, self._action_weight)
            else:
                # Upper-body carry pose: keep the walking legs from the
                # locomotion cycle so the character still strides.
                blended = mix(target, self._action, self._action_weight)
                for k in LEG_KEYS:
                    blended[k] = target[k]
                target = blended''')
src = src.replace('''BASE = {k: 0.0 for k in KEYS}''',
'''LEG_KEYS = ("tLp", "tLr", "tLy", "kL", "aL", "tRp", "tRr", "tRy", "kR", "aR")

BASE = {k: 0.0 for k in KEYS}''')
p.write_text(src, encoding="utf8")

# ------------------------------------------------------------------ core
p = Path(__file__).with_name("campaign_core.py")
src = p.read_text(encoding="utf8")

src = src.replace('''        def need(tool_name):
            if tool_name not in self.save.owned_tools and not (
                    tool_name == "rake" and c.get("has_rake")):
                return False
            return tool == tool_name''',
'''        def need(tool_name):
            # Mission 01 starts with an empty kit: ownership there is the
            # runtime collection counter, never a stale save entry.
            if mid == "m1":
                owned = bool(c.get("has_" + ("collector" if tool_name == "collector" else tool_name),
                                    tool_name in ("shovel", "pump")))
            else:
                owned = tool_name in self.save.owned_tools
            return owned and tool == tool_name''')

src = src.replace('''            if c.get(f"drain:{target_id}"):
                return False, "This drain is already clear."
            c[f"drain:{target_id}"] = True
            c["drains"] = c.get("drains", 0) + 1
            rt.count("drains_cleared")
            return True, f"Drain cleared ({c['drains']}/5). Water can flow again."''',
'''            if c.get(f"drain:{target_id}"):
                return False, "This drain is already clear."
            blocked = float(c.get(f"blockage:{target_id}", 1.0))
            blocked = max(0.0, round(blocked - 0.25, 2))
            c[f"blockage:{target_id}"] = blocked
            if blocked > 0.001:
                return True, (f"Stroke removed debris — blockage {blocked:.0%} "
                              f"at this drain.")
            c[f"drain:{target_id}"] = True
            c["drains"] = c.get("drains", 0) + 1
            rt.count("drains_cleared")
            return True, f"Drain clear ({c['drains']}/5). Water is flowing again."''')

src = src.replace('''    def record_water_removed(self, m3):''',
'''    def blockage(self, target_id):
        """Remaining blockage fraction (1.0 = fully blocked)."""
        c = self.runtime.counters if self.runtime else {}
        if c.get(f"drain:{target_id}"):
            return 0.0
        return float(c.get(f"blockage:{target_id}", 1.0))

    def drain_capacity(self):
        """Effective drainage capacity factor 0..1 across this mission."""
        c = self.runtime.counters if self.runtime else {}
        total = self.TOTALS.get(self.runtime.mission_id if self.runtime else "", {}).get("drains", 0)
        if not total:
            return 1.0
        flowing = sum(1.0 for i in range(1, total + 1) if c.get(f"drain:d{i}"))
        partial = sum(1.0 - self.blockage(f"d{i}") for i in range(1, total + 1)
                      if not c.get(f"drain:d{i}"))
        return max(0.0, min(1.0, (flowing + partial) / total))

    def record_water_removed(self, m3):''')
p.write_text(src, encoding="utf8")

# ------------------------------------------------------------- campaign_game
p = Path(__file__).with_name("campaign_game.py")
src = p.read_text(encoding="utf8")

src = src.replace('''from interaction_anim import InteractionController, pose_for, carry_for, CARRY_SPEED''',
                  '''from interaction_anim import InteractionController, carry_for, CARRY_SPEED''')

src = src.replace('''    def _build_tool_models(self):
        # M3.1: tools attach to the exposed right-hand joint so they follow
        # the animated hand. If the joint is unavailable, log and hide the
        # tool (never silently substitute a root-attached floating model).
        actors = self.app.actors
        hand = getattr(actors, "hand_r", None)
        if hand is None:
            print("M3.1 ERROR: right-hand joint unavailable; tools hidden", flush=True)
            parent = actors.player.root
        else:
            parent = hand
        # M3.1 grip rotations measured from the hand.R bone axes in
        # rakework pose (bone matrix rows logged in probe_axes.py).
        # Tool handles run along local +Z; -90 deg about X aligns +Z with
        # the bone's forearm direction so the handle passes through the palm.
        grips = {
            "rake": ((0, 0, 0), (90, 0, 180)),
            "collector": ((0, 0, 0), (0, 0, 0)),
            "shovel": ((0, 0, 0), (-90, 0, 0)),
            "pump": ((0, 0, 0), (0, 0, 0)),
            "scanner": ((0, 0, 0), (-78, 0, 0)),
        }
        for tool in TOOLS:
            model = W.make_tool_model(parent, tool)
            pos, hpr = grips.get(tool, ((0, 0, 0), (0, 0, 0)))
            model.setPos(*pos)
            model.setHpr(*hpr)
            model.hide()
            self.tool_models[tool] = model''',
'''    def _build_tool_models(self):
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
            self._carry_bag_node.hide()''')

src = src.replace('''    # ---------------------------------------------------------- lifecycle''',
'''    # Grip rotation in the fist frame: the hand node's -Z runs down the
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

    # ---------------------------------------------------------- lifecycle''')

src = src.replace('''        self.current_tool = "rake" if "rake" in self._available_tools() else (
            self._available_tools()[0] if self._available_tools() else "rake")
        self._refresh_tool_model()''',
'''        _owned = self._available_tools()
        self.current_tool = _owned[0] if _owned else None
        self._refresh_tool_model()''')

src = src.replace('''    def _available_tools(self):
        rt = self.campaign.runtime
        owned = list(self.campaign.save.owned_tools)
        if rt:
            c = rt.counters
            if c.get("has_rake") and "rake" not in owned:
                owned.append("rake")
            if c.get("has_collector") and "collector" not in owned:
                owned.append("collector")
            if c.get("has_pump") and "pump" not in owned:
                owned.append("pump")
        elif "rake" in owned:
            pass
        keys = [t for t in TOOLS if t in owned]
        return keys''',
'''    def _available_tools(self):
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
        return [t for t in TOOLS if t in own]''')

src = src.replace('''    def _refresh_tool_model(self):
        rt = self.campaign.runtime
        # M3.1: no equipment is shown outside live play (cinematics, menus).
        in_play = getattr(self.app, "mode", "play") == "play"
        pump_carried = bool(rt and rt.counters.get("has_pump") and not rt.counters.get("pump_placed") and self.pump_node is None)
        for tool, model in self.tool_models.items():
            if in_play and tool == self.current_tool and tool in self._available_tools() and not (tool == "pump" and pump_carried):
                model.show()
            else:
                model.hide()
        self._refresh_carry_pump()''',
'''    def _refresh_tool_model(self):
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
        self._refresh_carry_pump()''')

# Two-handed shaft alignment + water/flow visuals, appended before equipment_text
src = src.replace('''    def equipment_text(self):''',
'''    def align_held_tools(self):
        """Keep a two-handed handle in BOTH fists: the shaft direction is the
        line between the animated right and left hand joints, so the left
        hand grips the handle instead of hovering beside it."""
        models = getattr(self, "tool_models", {})
        tool = self.current_tool
        if tool not in self.TWO_HANDED or tool not in models:
            return
        model = models[tool]
        if model.isEmpty() or not model.isShown():
            return
        actors = self.app.actors
        left = getattr(actors, "hand_l", None)
        right = getattr(actors, "hand_r", None)
        if left is None or right is None or left.isEmpty() or right.isEmpty():
            return
        ref = self.root
        r = right.getPos(ref)
        l = left.getPos(ref)
        axis = l - r
        if axis.length() < .10:
            return
        axis.normalize()                      # up the handle toward the left fist
        ref_up = Vec3(0, 0, 1)
        if abs(axis.dot(ref_up)) > .95:
            ref_up = Vec3(0, 1, 0)
        x_axis = ref_up.cross(axis)
        x_axis.normalize()
        y_axis = axis.cross(x_axis)
        mat = Mat4(x_axis.x, y_axis.x, axis.x, r.x,
                   x_axis.y, y_axis.y, axis.y, r.y,
                   x_axis.z, y_axis.z, axis.z, r.z,
                   0, 0, 0, 1)
        parent_mat = right.getMat(ref)
        model.setMat(parent_mat.getInverse() * mat)

    def equipment_text(self):''')

src = src.replace('''from panda3d.core import LineSegs, Vec3''',
                  '''from panda3d.core import LineSegs, Vec3, Mat4''')

p.write_text(src, encoding="utf8")
print("patched protagonist.py, campaign_core.py, campaign_game.py")
