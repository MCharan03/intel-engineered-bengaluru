"""Interaction animation state machine for Operation Monsoon M3.

Pure logic: no Panda nodes. `gameplay.py` applies the returned pose to the
character root and tool nodes; `campaign_game.py` applies gameplay effects
only when the controller emits the matching event.

States follow the brief: IDLE, APPROACH (not used for stationary holds),
ALIGN, REACH, GRAB, LIFT, CARRY, OPERATE, LOWER, RELEASE, RECOVER.

Each action kind owns a timeline of (state, duration) segments plus named
events fired at segment ends:

  pickup   ALIGN .18 -> REACH .30 -> GRAB .12 (event: grab) -> LIFT .25
           -> RECOVER .25 (event: complete)
  place    ALIGN .18 -> LOWER .38 -> RELEASE .12 (event: release)
           -> RECOVER .32 (event: complete)
  throw    ALIGN .15 -> LIFT .30 -> RELEASE .18 (event: release)
           -> RECOVER .37 (event: complete)
  rake_op  ALIGN .15 -> OPERATE (repeat strokes, event: complete at end)
  shovel_op ALIGN .15 -> OPERATE cycles (event: complete at end)
  scan     ALIGN .20 -> OPERATE .20 (event: complete follows hold)
  start    ALIGN .15 -> REACH .30 -> GRAB .15 (event: grab)
           -> RECOVER .30 (event: complete)

For operate-style actions the hold must be kept for the full duration;
releasing E moves to RECOVER and no gameplay event fires. For one-shot
actions the gameplay event fires at the named moment (grab/release), and
`complete` ends the sequence so duplicate application is impossible: the
controller accepts exactly one completion event per begin().
"""

# state names (strings kept simple for tests and logging)
IDLE = "idle"
ALIGN = "align"
REACH = "reach"
GRAB = "grab"
LIFT = "lift"
CARRY = "carry"
OPERATE = "operate"
LOWER = "lower"
RELEASE = "release"
RECOVER = "recover"
CANCELLED = "cancelled"

# kind -> list of (state, duration_seconds)
TIMELINES = {
    "pickup": [(ALIGN, .18), (REACH, .30), (GRAB, .12), (LIFT, .25), (RECOVER, .25)],
    "pickup_heavy": [(ALIGN, .22), (REACH, .38), (GRAB, .16), (LIFT, .34), (RECOVER, .30)],
    "place": [(ALIGN, .18), (LOWER, .38), (RELEASE, .12), (RECOVER, .32)],
    "place_heavy": [(ALIGN, .22), (LOWER, .46), (RELEASE, .16), (RECOVER, .36)],
    "throw": [(ALIGN, .15), (LIFT, .30), (RELEASE, .18), (RECOVER, .37)],
    "rake_op": [(ALIGN, .15), (OPERATE, 2.25)],
    "shovel_op": [(ALIGN, .15), (OPERATE, 2.25)],
    "scan": [(ALIGN, .20), (OPERATE, 1.40)],
    "start": [(ALIGN, .15), (REACH, .30), (GRAB, .15), (RECOVER, .30)],
}

# kind -> event fired when the named state finishes
STATE_EVENTS = {
    "pickup": {GRAB: "grab"},
    "pickup_heavy": {GRAB: "grab"},
    "place": {RELEASE: "release"},
    "place_heavy": {RELEASE: "release"},
    "throw": {RELEASE: "release"},
    "start": {GRAB: "grab"},
}

# action id (campaign_game) -> animation kind
ACTION_KIND = {
    "collect_tools": "pickup",
    "collect_waste": "pickup",
    "collect_barricades": "pickup",
    "collect_pump": "pickup_heavy",
    "place_pump": "place_heavy",
    "place_barricade": "place",
    "deposit_waste": "throw",
    "clear_drain": "rake_op",
    "clear_debris": "shovel_op",
    "inspect": "scan",
    "start_pump": "start",
}

# Which event completes the gameplay effect for an action. 'grab'/'release'
# fire mid-sequence; 'complete' fires at the end (operate actions).
ACTION_EVENT = {
    "collect_tools": "grab", "collect_waste": "grab",
    "collect_barricades": "grab", "collect_pump": "grab",
    "place_pump": "release", "place_barricade": "release",
    "deposit_waste": "release",
    "start_pump": "grab",
    "clear_drain": "complete", "clear_debris": "complete",
    "inspect": "complete",
}


def kind_for(action):
    return ACTION_KIND.get(action, "pickup")


class InteractionController:
    """One interaction at a time. Feed set_holding + update(dt)."""

    def __init__(self):
        self.state = IDLE
        self.kind = None
        self.action = None
        self.segments = []
        self.seg_index = 0
        self.seg_time = 0.0
        self.total = 0.0
        self.elapsed = 0.0
        self.holding = False
        self.applied = False          # gameplay event already emitted
        self.fired = []               # events fired this interaction
        self.stroke_phase = 0.0       # operate-cycle phase 0..1 (繰り返し)

    # -------------------------------------------------------------- input
    def set_holding(self, on):
        self.holding = bool(on)

    def begin(self, action):
        """Start an interaction. Returns False if one is already running."""
        if self.state not in (IDLE, CANCELLED):
            return False
        self.action = action
        self.kind = kind_for(action)
        self.segments = list(TIMELINES[self.kind])
        self.total = sum(d for _, d in self.segments)
        self.seg_index = 0
        self.seg_time = 0.0
        self.elapsed = 0.0
        self.applied = False
        self.fired = []
        self.stroke_phase = 0.0
        self.state = self.segments[0][0] if self.segments else IDLE
        return True

    def cancel(self):
        """Abort without firing completion. Safe when idle."""
        if self.state in (IDLE, CANCELLED):
            return
        self.state = CANCELLED
        self.seg_index = len(self.segments)
        self.stroke_phase = 0.0

    @property
    def active(self):
        return self.state not in (IDLE, CANCELLED)

    @property
    def fraction(self):
        if self.total <= 0:
            return 0.0
        return max(0.0, min(1.0, self.elapsed / self.total))

    def current_segment(self):
        if 0 <= self.seg_index < len(self.segments):
            return self.segments[self.seg_index]
        return (self.state, 0.0)

    def segment_fraction(self):
        _, dur = self.current_segment()
        if dur <= 0:
            return 1.0
        return max(0.0, min(1.0, self.seg_time / dur))

    # -------------------------------------------------------------- update
    def update(self, dt):
        """Advance. Returns list of events fired this step
        ('grab', 'release', 'complete', 'cancelled')."""
        events = []
        if not self.active:
            return events
        dt = max(0.0, float(dt))
        if not self.holding:
            # Releasing E aborts cleanly; nothing is applied late.
            if self.state != RECOVER or self._recover_is_tail():
                self.cancel()
                events.append("cancelled")
                self._reset_after_cancel()
                return events
        # Advance through segments, firing state-end events in order.
        remaining = dt
        guard = 0
        while remaining > 0 and self.seg_index < len(self.segments) and guard < 32:
            guard += 1
            state, dur = self.segments[self.seg_index]
            step = min(remaining, dur - self.seg_time)
            self.seg_time += step
            self.elapsed += step
            remaining -= step
            if state == OPERATE:
                # 0.75 s stroke cycle while operating.
                self.stroke_phase = (self.stroke_phase + step / 0.75) % 1.0
            if self.seg_time >= dur - 1e-9:
                ev = STATE_EVENTS.get(self.kind, {}).get(state)
                if ev:
                    events.append(ev)
                    self.fired.append(ev)
                    self._maybe_apply(ev, events)
                self.seg_index += 1
                self.seg_time = 0.0
                if self.seg_index < len(self.segments):
                    self.state = self.segments[self.seg_index][0]
        if self.seg_index >= len(self.segments):
            self.state = IDLE
            if not self.applied:
                # Operate actions apply at completion; one-shot actions
                # already applied at grab/release.
                want = ACTION_EVENT.get(self.action, "complete")
                if want == "complete":
                    events.append("complete")
                    self.fired.append("complete")
                    self.applied = True
            self.kind = None
            self.action = None
        return events

    def _recover_is_tail(self):
        return self.seg_index >= len(self.segments) - 1

    def _reset_after_cancel(self):
        self.kind = None
        self.action = None
        self.state = IDLE

    def _maybe_apply(self, ev, events):
        want = ACTION_EVENT.get(self.action)
        if want == ev and not self.applied:
            self.applied = True
            events.append("apply:" + ev)


def pose_for(controller, walk_phase=0.0, carrying=""):
    """Pose dict for the current controller state.

    Returns curves in degrees/metres the renderer side applies:
      pitch        torso forward lean (deg, + = bend forward)
      crouch       root lowering (m, + = down)
      arm_pitch    shoulder swing (deg, - = reach forward/down)
      arm2_pitch   second arm (deg)
      tool_pitch   held-tool pitch offset (deg)
      tool_roll    held-tool roll offset (deg)
      bob          carry sway offset (m) added by walk phase
    Values ease with segment fraction so transitions stay smooth.
    """
    state = controller.state if controller else IDLE
    kind = controller.kind if controller else None
    f = controller.segment_fraction() if controller else 0.0
    pose = dict(pitch=0.0, crouch=0.0, arm_pitch=0.0, arm2_pitch=0.0,
                tool_pitch=0.0, tool_roll=0.0, bob=0.0)
    if state == ALIGN:
        pose["pitch"] = 8.0 * f
    elif state == REACH:
        pose["pitch"] = 8.0 + 26.0 * f
        pose["crouch"] = .22 * f
        pose["arm_pitch"] = -55.0 * f
        pose["arm2_pitch"] = -35.0 * f
    elif state == GRAB:
        pose["pitch"] = 34.0
        pose["crouch"] = .22
        pose["arm_pitch"] = -55.0
        pose["arm2_pitch"] = -35.0
    elif state == LIFT:
        k = 1.0 - f
        pose["pitch"] = 34.0 * k + 4.0
        pose["crouch"] = .22 * k
        pose["arm_pitch"] = -55.0 * k - 8.0
        pose["arm2_pitch"] = -35.0 * k - 5.0
    elif state == LOWER:
        pose["pitch"] = 8.0 + 30.0 * f
        pose["crouch"] = .26 * f
        pose["arm_pitch"] = -20.0 - 35.0 * f
        pose["arm2_pitch"] = -15.0 - 25.0 * f
    elif state == RELEASE:
        pose["pitch"] = 38.0
        pose["crouch"] = .26
        pose["arm_pitch"] = -55.0
        pose["arm2_pitch"] = -40.0
    elif state == OPERATE:
        ph = controller.stroke_phase if controller else 0.0
        import math
        s = math.sin(ph * 2 * math.pi)          # pull stroke
        c = math.cos(ph * 2 * math.pi)
        if kind == "rake_op":
            pose["pitch"] = 22.0 + 7.0 * s
            pose["crouch"] = .10
            pose["arm_pitch"] = -48.0 + 14.0 * s
            pose["arm2_pitch"] = -38.0 + 10.0 * s
            pose["tool_pitch"] = 16.0 * s
        elif kind == "shovel_op":
            pose["pitch"] = 26.0 + 9.0 * c
            pose["crouch"] = .14
            pose["arm_pitch"] = -52.0 + 18.0 * c
            pose["arm2_pitch"] = -30.0 - 12.0 * c
            pose["tool_pitch"] = -22.0 * c
            pose["tool_roll"] = 18.0 * max(0.0, -c)
        elif kind == "scan":
            pose["pitch"] = 6.0
            pose["arm_pitch"] = -72.0
            pose["arm2_pitch"] = -10.0
            pose["tool_pitch"] = -6.0
        else:
            pose["pitch"] = 18.0
            pose["arm_pitch"] = -40.0
    elif state == RECOVER:
        k = 1.0 - f
        base_pitch = 30.0 if kind in ("place", "place_heavy", "pickup", "pickup_heavy", "start") else 12.0
        pose["pitch"] = base_pitch * k
        pose["crouch"] = .22 * k
        pose["arm_pitch"] = -40.0 * k
        pose["arm2_pitch"] = -28.0 * k
    # Carry sway while walking (state idle/carry handled by renderer too).
    if carrying:
        import math
        sway = math.sin(walk_phase * 2 * math.pi)
        if carrying == "pump":
            pose["pitch"] += 8.0
            pose["arm_pitch"] += -38.0
            pose["arm2_pitch"] += -38.0
            pose["bob"] = .015 * abs(math.sin(walk_phase * 2 * math.pi))
        elif carrying == "bag":
            pose["arm_pitch"] += -12.0
            pose["tool_roll"] = 12.0 * sway
            pose["bob"] = .03 * sway
        elif carrying in ("rake", "shovel"):
            pose["arm_pitch"] += -30.0
            pose["arm2_pitch"] += -18.0
            pose["tool_pitch"] += 8.0
        elif carrying == "scanner":
            pose["arm_pitch"] += -55.0
            pose["arm2_pitch"] += -8.0
    return pose


# Carry speed factors: heavy = pump in hands; light tools barely slow.
CARRY_SPEED = {"pump": .62, "bag": .82, "rake": .95, "shovel": .95, "scanner": 1.0}


def carry_for(ctrl_state, carrying_count, current_tool, has_pump_carried):
    """Decide the visible carry mode name for pose/speed logic."""
    if ctrl_state not in (IDLE, CARRY):
        return ""
    if has_pump_carried:
        return "pump"
    if carrying_count and carrying_count > 0:
        return "bag"
    return current_tool or ""
