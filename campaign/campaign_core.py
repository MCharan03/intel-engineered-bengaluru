"""Operation Monsoon campaign data, state machine and progression.

This module is deliberately free of Panda3D imports so the whole campaign
logic can be unit tested headless. ``campaign_game.py`` binds it to the
visible world. Credits here are fictional scenario units, exactly like the
existing district budget.
"""
from dataclasses import dataclass, field
import json
import math
import os
from pathlib import Path

SAVE = Path(os.environ.get("LOCALAPPDATA", ".")) / "EngineeredBengaluru" / "campaign.json"

LOCKED, AVAILABLE, INTRO, ACTIVE, COMPLETED, RESULTS = (
    "LOCKED", "AVAILABLE", "INTRO", "ACTIVE", "COMPLETED", "RESULTS")

TOOLS = ("rake", "collector", "shovel", "pump", "scanner")
TOOL_LABELS = {
    "rake": "1 Rake", "collector": "2 Waste sack", "shovel": "3 Shovel",
    "pump": "4 Pump", "scanner": "5 NADI scanner",
}
TOOL_USES = {
    "rake": "Clears leaves and garbage from drains.",
    "collector": "Collects waste piles; empty it at a collection bin.",
    "shovel": "Moves heavy wet debris and blockages.",
    "pump": "Deploy a portable pump, then start it.",
    "scanner": "NADI scan: locate damage and read local water depth.",
}


@dataclass(frozen=True)
class MissionDef:
    id: str
    title: str
    district: str
    subtitle: str
    spawn: tuple
    heading: float
    storm: float            # visual wetness target while ACTIVE
    rain_mm: float          # scientific scenario rainfall for this district
    zone: str               # gameplay water zone id
    target_depth: float     # metres; completion threshold
    reward: int             # restoration credits, granted exactly once
    unlocks: tuple          # tool ids granted on completion
    intro_lines: tuple      # (speaker, line, seconds) cinematic beats
    district_key: str = "market"   # which loadable district this mission uses
    bounds: tuple = (-22.0, 36.0, -42.0, 81.0)   # navigation and map extent
    cinema: tuple = ()      # (end_s, cam_from, cam_to, look_at, caption) shots


MISSIONS = (
    MissionDef(
        id="m1", title="Mission 01 — The Drowning Market", district="Kere Market",
        subtitle="Clear the five blocked market drains and restore pedestrian access.",
        spawn=(6.8, -30.0), heading=0.0, storm=0.82, rain_mm=180.0,
        zone="market", target_depth=0.12, reward=150, unlocks=("shovel",),
        intro_lines=(
            ("NADI", "Emergency notice: sudden monsoon flooding in Kere Market.", 4.0),
            ("NADI", "You are the district engineer on duty. Restore pedestrian access.", 4.0),
        ),
        district_key="market", bounds=(-22.0, 36.0, -42.0, 81.0),
        cinema=(
            (5.0, (4, -36, 2.0), (5, -24, 2.1), (3, -8, 1.2),
             "KERE MARKET  /  the main street is under water"),
            (10.0, (5, -22, 3.4), (12, 4, 4.2), (22, 20, .8),
             "Blocked drains. A side lane behind the shops is cut off."),
            (15.0, (18, 12, 2.4), (8, -18, 1.9), (6, -27, 1.0),
             "NADI  /  Clear five drains and move the waste to the bin."),
        )),
    MissionDef(
        id="m2", title="Mission 02 — Homes Under Water", district="West Residential",
        subtitle="Inspect flooded homes, clear debris and pump standing water away.",
        spawn=(0.0, 50.0), heading=180.0, storm=0.78, rain_mm=220.0,
        zone="residential", target_depth=0.10, reward=200, unlocks=("barricades",),
        intro_lines=(
            ("NADI", "Standing water in the west residential lanes.", 4.0),
            ("NADI", "Inspect first. Then clear, pump, and reopen the doorsteps.", 4.0),
        ),
        district_key="residential", bounds=(-50.0, 50.0, -60.0, 60.0),
        cinema=(
            (5.0, (16, 46, 7.0), (8, 30, 3.4), (0, 8, 1.0),
             "WEST RESIDENTIAL  /  narrow lanes, low doorsteps"),
            (10.0, (8, 16, 2.4), (-4, -8, 2.0), (0, -22, .8),
             "Water is standing in the lanes. The drains are buried."),
            (15.0, (4, -20, 2.2), (2, -30, 1.8), (0, -30, .6),
             "NADI  /  Inspect three homes, clear debris, pump the low pocket."),
        )),
    MissionDef(
        id="m3", title="Mission 03 — The Silent Underpass", district="North Underpass",
        subtitle="Secure, clear and pump the flooded underpass. Reopen the road.",
        spawn=(0.0, 50.0), heading=180.0, storm=0.88, rain_mm=260.0,
        zone="underpass", target_depth=0.15, reward=300, unlocks=(),
        intro_lines=(
            ("NADI", "The north underpass is flooded. Buses and commuters are stopped.", 4.0),
            ("NADI", "Secure it, clear it, pump it dry, then reopen the road.", 4.0),
        ),
        district_key="underpass", bounds=(-50.0, 50.0, -60.0, 60.0),
        cinema=(
            (5.0, (0, 48, 5.4), (0, 30, 2.8), (0, 0, -2.0),
             "NORTH UNDERPASS  /  the road dips under the bridge"),
            (10.0, (18, 18, 2.4), (11, 2, 1.5), (0, 0, -3.4),
             "Deep water. Traffic is stopped. The diversion is open."),
            (15.0, (7, -14, 1.7), (4, 6, 1.2), (0, 0, -3.0),
             "NADI  /  Secure, clear, pump, then reopen the road."),
        )),
    MissionDef(
        id="m4", title="Mission 04 — Save the Lake", district="Lake Restoration Zone",
        subtitle="Planned after the first three missions. Not implemented in this build.",
        spawn=(8.0, 53.0), heading=0.0, storm=0.6, rain_mm=160.0,
        zone="lake", target_depth=0.15, reward=250, unlocks=(),
        intro_lines=(), district_key="market"),
    MissionDef(
        id="m5", title="Mission 05 — A City Reborn", district="City-wide",
        subtitle="Planned final storm. Not implemented in this build.",
        spawn=(7.0, -32.0), heading=0.0, storm=0.9, rain_mm=320.0,
        zone="market", target_depth=0.12, reward=400, unlocks=(),
        intro_lines=()),
)
PLAYABLE = ("m1", "m2", "m3")
BY_ID = {m.id: m for m in MISSIONS}


def mission_index(mission_id):
    return next(i for i, m in enumerate(MISSIONS) if m.id == mission_id)


@dataclass
class CampaignSave:
    unlocked: list = field(default_factory=lambda: ["m1"])
    completed: list = field(default_factory=list)
    rewards_claimed: list = field(default_factory=list)
    credits: int = 0
    owned_tools: list = field(default_factory=list)
    best_times: dict = field(default_factory=dict)
    totals: dict = field(default_factory=dict)  # lifetime campaign totals
    reduced_flash: bool = False
    current: str = "m1"

    def write(self, path=SAVE):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        data = dict(version=1, unlocked=list(self.unlocked), completed=list(self.completed),
                    rewards_claimed=list(self.rewards_claimed), credits=int(self.credits),
                    owned_tools=list(self.owned_tools), best_times=dict(self.best_times),
                    totals=dict(self.totals),
                    reduced_flash=bool(self.reduced_flash), current=str(self.current))
        tmp.write_text(json.dumps(data), encoding="utf8")
        tmp.replace(path)

    @classmethod
    def read(cls, path=SAVE):
        try:
            data = json.loads(path.read_text(encoding="utf8"))
            if data.get("version") != 1:
                return None
            save = cls(unlocked=[m for m in data["unlocked"] if m in BY_ID],
                       completed=[m for m in data["completed"] if m in BY_ID],
                       rewards_claimed=[m for m in data["rewards_claimed"] if m in BY_ID],
                       credits=int(data["credits"]), owned_tools=[t for t in data["owned_tools"] if t in TOOLS or t == "barricades"],
                       best_times={k: float(v) for k, v in data["best_times"].items() if k in BY_ID},
                       totals={k: float(v) for k, v in data.get("totals", {}).items() if isinstance(v, (int, float))},
                       reduced_flash=bool(data.get("reduced_flash", False)),
                       current=data.get("current", "m1") if data.get("current") in BY_ID else "m1")
            if "m1" not in save.unlocked:
                save.unlocked = ["m1"] + save.unlocked
            counted = [m for m in dict(data.get("totals", {})).get("_counted", []) if m in BY_ID]
            if counted:
                save.totals["_counted"] = counted
            return save
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return None


def order_after(mission_id):
    index = mission_index(mission_id)
    return MISSIONS[index + 1].id if index + 1 < len(MISSIONS) else None


class HoldInteraction:
    """One hold-to-operate interaction: progress, cancellation, completion."""

    def __init__(self, hold_seconds):
        self.hold_seconds = max(0.05, float(hold_seconds))
        self.progress = 0.0
        self.active = False

    def begin(self):
        self.active = True
        self.progress = 0.0

    def cancel(self):
        self.active = False
        self.progress = 0.0

    def advance(self, dt):
        if not self.active:
            return False
        self.progress += max(0.0, float(dt)) / self.hold_seconds
        if self.progress >= 1.0:
            self.progress = 1.0
            self.active = False
            return True
        return False

    @property
    def fraction(self):
        return max(0.0, min(1.0, self.progress))


@dataclass
class Runtime:
    mission_id: str
    phase: str = ACTIVE
    counters: dict = field(default_factory=dict)
    stats: dict = field(default_factory=lambda: {
        "drains_cleared": 0, "debris_cleared": 0, "waste_collected": 0,
        "waste_deposited": 0, "inspections": 0, "barricades_placed": 0,
        "pumps_placed": 0, "pumps_started": 0, "water_removed_m3": 0.0,
        "elapsed_s": 0.0})
    flags: dict = field(default_factory=dict)
    sustained_s: float = 0.0
    rewarded: bool = False

    def count(self, key, amount=1):
        self.stats[key] = self.stats.get(key, 0) + amount
        return self.stats[key]


class Campaign:
    """Mission state machine and objective counters (no rendering)."""

    # Required totals per mission.
    TOTALS = {
        "m1": {"drains": 5, "waste": 6},
        "m2": {"inspect": 3, "debris": 2},
        "m3": {"inspect": 1, "barricades": 3, "debris": 1},
    }

    def __init__(self, save=None):
        self.save = save or CampaignSave()
        self.runtime = None
        self.state = LOCKED

    # -- state helpers -------------------------------------------------
    def status(self, mission_id):
        if self.runtime and self.runtime.mission_id == mission_id and self.runtime.phase == COMPLETED:
            return RESULTS
        if mission_id in self.save.completed:
            return COMPLETED
        if mission_id in self.save.unlocked:
            return AVAILABLE
        return LOCKED

    def is_playable(self, mission_id):
        return mission_id in PLAYABLE and self.status(mission_id) != LOCKED

    def start(self, mission_id, replay=False):
        mission = BY_ID[mission_id]
        if mission_id not in PLAYABLE:
            raise ValueError(f"{mission_id} is not implemented in this build")
        if mission_id not in self.save.unlocked and not replay:
            raise ValueError(f"{mission_id} is locked")
        self.runtime = Runtime(mission_id=mission_id, phase=INTRO)
        self.state = INTRO
        self.save.current = mission_id
        return mission

    def begin_play(self):
        if self.runtime and self.runtime.phase == INTRO:
            self.runtime.phase = ACTIVE
            self.state = ACTIVE

    def restart(self):
        if not self.runtime:
            return None
        return self.start(self.runtime.mission_id, replay=True)

    def mission(self):
        return BY_ID[self.runtime.mission_id] if self.runtime else BY_ID[self.save.current]

    # -- objectives ----------------------------------------------------
    def objective_text(self):
        rt = self.runtime
        if rt is None:
            return "Select a mission"
        if rt.phase == INTRO:
            return "Listen to NADI… (SPACE to skip)"
        if rt.phase == COMPLETED:
            return "Mission complete — press ENTER for results"
        c = rt.counters
        mid = rt.mission_id
        if mid == "m1":
            if not c.get("has_rake"):
                return "Collect the rake and waste sack at the tool rack"
            if c.get("drains", 0) < 5:
                return f"Clear blocked drains with the rake  {c.get('drains',0)}/5  (hold E)"
            if c.get("waste_deposited", 0) < 6:
                carried = c.get("carrying", 0)
                return (f"Deposit waste at the collection bin  {c.get('waste_deposited',0)}/6"
                        + (f"  (carrying {carried})" if carried else "  (collect waste piles)"))
            return "Watch the market water recede"
        if mid == "m2":
            if c.get("inspect", 0) < 3:
                return f"Inspect flooded homes with NADI scanner  {c.get('inspect',0)}/3  (tool 5, hold E)"
            if c.get("debris", 0) < 2:
                return f"Clear drainage debris (rake/shovel)  {c.get('debris',0)}/2"
            if not c.get("has_pump"):
                return "Collect the portable pump at the service van"
            if not c.get("pump_placed"):
                return "Place the pump at the marked dip (equip pump, hold E)"
            if not c.get("pump_started"):
                return "Start the pump (hold E at the pump)"
            return "Pump is running — homes are draining"
        if mid == "m3":
            if c.get("inspect", 0) < 1:
                return "Inspect the flooded underpass with NADI scanner (tool 5, hold E)"
            if c.get("barricades", 0) < 3:
                return f"Secure the area: place barricades  {c.get('barricades',0)}/3"
            if c.get("debris", 0) < 1:
                return "Clear the underpass blockage with the shovel"
            if not c.get("has_pump"):
                return "Collect the portable pump at the response van"
            if not c.get("pump_placed"):
                return "Place the pump at the marked low point (equip pump, hold E)"
            if not c.get("pump_started"):
                return "Start the pump (hold E at the pump)"
            return "Pump is running — wait for safe access depth"
        return "Explore the district"

    def current_target_hint(self):
        """Short hint used by the GPS/marker layer; game layer supplies XY."""
        return self.objective_text()

    # -- actions (called by the interaction layer with real player input) --
    def apply(self, action, target_id="", tool=None):
        """Apply one completed interaction. Returns (ok, message)."""
        rt = self.runtime
        if rt is None or rt.phase != ACTIVE:
            return False, ""
        c = rt.counters
        mid = rt.mission_id

        def need(tool_name):
            # Mission 01 starts with an empty kit: ownership there is the
            # runtime collection counter, never a stale save entry.
            if mid == "m1":
                owned = bool(c.get("has_" + ("collector" if tool_name == "collector" else tool_name),
                                    tool_name in ("shovel", "pump")))
            else:
                owned = tool_name in self.save.owned_tools
            return owned and tool == tool_name

        if action == "collect_tools":
            c["has_rake"] = True
            c["has_collector"] = True
            for t in ("rake", "collector", "scanner"):
                if t not in self.save.owned_tools:
                    self.save.owned_tools.append(t)
            return True, "Rake and waste sack collected."
        if action == "clear_drain":
            if not need("rake"):
                return False, "Equip the rake (key 1)."
            if c.get(f"drain:{target_id}"):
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
            return True, f"Drain clear ({c['drains']}/5). Water is flowing again."
        if action == "collect_waste":
            if not need("collector"):
                return False, "Equip the waste sack (key 2)."
            if c.get(f"waste:{target_id}"):
                return False, "Already collected."
            if c.get("carrying", 0) >= 3:
                return False, "Sack full — empty it at the collection bin."
            c[f"waste:{target_id}"] = True
            c["carrying"] = c.get("carrying", 0) + 1
            rt.count("waste_collected")
            return True, "Waste collected."
        if action == "deposit_waste":
            carried = c.get("carrying", 0)
            if carried <= 0:
                return False, "Your sack is empty."
            n = min(carried, self.TOTALS["m1"]["waste"] - c.get("waste_deposited", 0))
            c["carrying"] -= n
            c["waste_deposited"] = c.get("waste_deposited", 0) + n
            rt.count("waste_deposited", n)
            return True, f"Waste deposited ({c['waste_deposited']}/6)."
        if action == "inspect":
            if tool != "scanner":
                return False, "Equip the NADI scanner (key 5)."
            if c.get(f"inspect:{target_id}"):
                return False, "Already inspected."
            c[f"inspect:{target_id}"] = True
            c["inspect"] = c.get("inspect", 0) + 1
            rt.count("inspections")
            return True, "NADI scan recorded."
        if action == "clear_debris":
            if tool not in ("rake", "shovel"):
                return False, "Equip the rake (1) or shovel (3)."
            if c.get(f"debris:{target_id}"):
                return False, "Debris already cleared."
            c[f"debris:{target_id}"] = True
            c["debris"] = c.get("debris", 0) + 1
            rt.count("debris_cleared")
            return True, "Debris cleared."
        if action == "collect_pump":
            if c.get("has_pump") or c.get("pump_placed"):
                return False, "Pump already collected."
            c["has_pump"] = True
            if "pump" not in self.save.owned_tools:
                self.save.owned_tools.append("pump")
            return True, "Portable pump collected."
        if action == "collect_barricades":
            if c.get("has_barricades"):
                return False, "Barricades already collected."
            c["has_barricades"] = True
            return True, "Barricades collected. Place them at the marked points."
        if action == "place_barricade":
            if not c.get("has_barricades"):
                return False, "Collect barricades first."
            if c.get(f"barricade:{target_id}"):
                return False, "Barricade already placed here."
            c[f"barricade:{target_id}"] = True
            c["barricades"] = c.get("barricades", 0) + 1
            rt.count("barricades_placed")
            return True, f"Barricade placed ({c['barricades']}/3)."
        if action == "place_pump":
            if not c.get("has_pump"):
                return False, "Collect the portable pump first."
            if tool != "pump":
                return False, "Equip the pump (key 4)."
            if c.get("pump_placed"):
                return False, "Pump already placed."
            c["pump_placed"] = True
            rt.count("pumps_placed")
            return True, "Pump placed. Connect the discharge hose, then start it."
        if action == "start_pump":
            if not c.get("pump_placed"):
                return False, "Place the pump first."
            if c.get("pump_started"):
                return False, "Pump is already running."
            c["pump_started"] = True
            rt.count("pumps_started")
            return True, "Pump running. Water is being discharged."
        return False, "Nothing happens."

    # -- per-frame update ------------------------------------------------
    def update(self, dt, depth):
        """Advance timers; returns an event string or None."""
        rt = self.runtime
        if rt is None or rt.phase != ACTIVE:
            return None
        rt.stats["elapsed_s"] += max(0.0, float(dt))
        mission = BY_ID[rt.mission_id]
        if self._objectives_done() and depth <= mission.target_depth:
            rt.sustained_s += max(0.0, float(dt))
            if rt.sustained_s >= 2.0:
                self._complete()
                return "completed"
        else:
            rt.sustained_s = 0.0
        return None

    def _objectives_done(self):
        c = self.runtime.counters
        mid = self.runtime.mission_id
        if mid == "m1":
            return c.get("drains", 0) >= 5 and c.get("waste_deposited", 0) >= 6
        if mid == "m2":
            return (c.get("inspect", 0) >= 3 and c.get("debris", 0) >= 2
                    and c.get("pump_started", False))
        if mid == "m3":
            return (c.get("inspect", 0) >= 1 and c.get("barricades", 0) >= 3
                    and c.get("debris", 0) >= 1 and c.get("pump_started", False))
        return False

    def _complete(self):
        rt = self.runtime
        mission = BY_ID[rt.mission_id]
        rt.phase = COMPLETED
        self.state = COMPLETED
        if rt.mission_id not in self.save.completed:
            self.save.completed.append(rt.mission_id)
        if rt.mission_id not in self.save.rewards_claimed:
            self.save.rewards_claimed.append(rt.mission_id)
            self.save.credits += mission.reward
            rt.rewarded = True
            for tool in mission.unlocks:
                if tool not in self.save.owned_tools:
                    self.save.owned_tools.append(tool)
            nxt = order_after(rt.mission_id)
            if nxt and nxt not in self.save.unlocked:
                self.save.unlocked.append(nxt)
            self.save.current = nxt or rt.mission_id
        # Lifetime totals accumulate once per completion, even on replay.
        # Track counted missions so a repeat results call cannot double count.
        counted = self.save.totals.setdefault("_counted", [])
        if rt.mission_id not in counted:
            counted.append(rt.mission_id)
            self.save.totals["_counted"] = counted
            for key in ("drains_cleared", "debris_cleared", "waste_deposited", "inspections", "barricades_placed", "pumps_started"):
                self.save.totals[key] = self.save.totals.get(key, 0) + rt.stats.get(key, 0)
            self.save.totals["water_removed_m3"] = self.save.totals.get("water_removed_m3", 0.0) + rt.stats.get("water_removed_m3", 0.0)

    def blockage(self, target_id):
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

    def record_water_removed(self, m3):
        if self.runtime:
            self.runtime.stats["water_removed_m3"] += max(0.0, float(m3))

    def finish_time(self):
        if self.runtime:
            t = round(float(self.runtime.stats["elapsed_s"]), 1)
            old = self.save.best_times.get(self.runtime.mission_id)
            if old is None or t < old:
                self.save.best_times[self.runtime.mission_id] = t
            return t
        return 0.0

    def campaign_ending_text(self):
        t = self.save.totals
        lines = ["Campaign complete — three districts restored.", "",
                 f"Districts restored       {len(self.save.completed)} / 3",
                 f"Total drains cleared     {int(t.get('drains_cleared', 0)):.0f}",
                 f"Total waste collected    {int(t.get('waste_deposited', 0)):.0f}",
                 f"Total debris cleared     {int(t.get('debris_cleared', 0)):.0f}",
                 f"Pumps deployed           {int(t.get('pumps_started', 0)):.0f}",
                 f"Simulated water discharged  {t.get('water_removed_m3', 0.0):.0f} m3 (gameplay model)",
                 f"Total restoration credits   {self.save.credits} CR",
                 "", "Before: flooded market, dark homes, a closed underpass.",
                 "After: drains flow, doorsteps are dry, traffic moves again.",
                 "", "Missions 04 and 05 are future expansion content, not in this build."]
        return "\n".join(lines)

    def results_text(self):
        rt = self.runtime
        mission = self.mission()
        s = rt.stats if rt else {}
        lines = [mission.title, ""]
        if rt and rt.mission_id == "m1":
            lines.append(f"Drains cleared      {s.get('drains_cleared',0)} / 5")
            lines.append(f"Waste deposited     {s.get('waste_deposited',0)} / 6")
        elif rt and rt.mission_id == "m2":
            lines.append(f"Inspections         {s.get('inspections',0)} / 3")
            lines.append(f"Debris cleared      {s.get('debris_cleared',0)} / 2")
            lines.append(f"Pump deployed       {s.get('pumps_started',0)}")
        elif rt and rt.mission_id == "m3":
            lines.append(f"Barricades placed   {s.get('barricades_placed',0)} / 3")
            lines.append(f"Debris cleared      {s.get('debris_cleared',0)} / 1")
            lines.append(f"Pump deployed       {s.get('pumps_started',0)}")
        lines.append(f"Simulated water removed   {s.get('water_removed_m3',0.0):.0f} m3 (gameplay model)")
        lines.append(f"Mission time         {s.get('elapsed_s',0.0):.0f} s")
        if rt and rt.rewarded:
            lines.append(f"Reward               +{mission.reward} restoration credits (once)")
        elif rt:
            lines.append("Reward already claimed on first completion.")
        nxt = order_after(self.runtime.mission_id) if self.runtime else None
        if nxt and BY_ID[nxt].id in PLAYABLE:
            lines.append(f"Unlocked             {BY_ID[nxt].title}")
        return "\n".join(lines)
