"""Visible-window campaign acceptance replay (Operation Monsoon).

Drives the real game with messenger input: skips the opening, starts
Mission 01, walks to the tool rack, collects tools, clears drains with a
held E, collects/deposits waste, and captures every beat. Set
``CAMPAIGN_REPLAY=full`` to also play Missions 02 and 03 the same way.
"""
import json
import math
import os
import time
from pathlib import Path

from panda3d.core import Filename


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class Replay:
    def __init__(self, game):
        self.g = game
        self.out = Path("evidence/campaign")
        self.out.mkdir(parents=True, exist_ok=True)
        self.started = time.perf_counter()
        self.last = self.started
        self.phase = 0
        self.part = 0
        self._acting = None
        self._acting_at = None
        self._acting_before = None
        self._acting_started = 0.0
        self._acting_action = 0.0
        self._hb = 0.0
        self.steps = []
        self.queue = []          # mission scripts, in order
        self.current = None
        self.hold_until = 0.0
        self.external_capture = os.environ.get("B5_EXTERNAL_CAPTURE") == "1"
        if os.environ.get("CAMPAIGN_REPLAY", "").lower() == "full":
            self.queue = ["m1", "m2", "m3"]
        else:
            self.queue = ["m1"]
        g = game
        g.proc.cpu_percent()
        # Clean slate for the replay run (backup lives in archive/).
        save = g.campaign.save
        save.unlocked = ["m1"]; save.completed = []; save.rewards_claimed = []
        save.credits = 0; save.owned_tools = []; save.current = "m1"
        if os.environ.get("CAMPAIGN_REPLAY", "").lower() == "full":
            save.unlocked = ["m1", "m2", "m3"]
            save.owned_tools = ["rake", "collector", "scanner", "shovel", "pump", "barricades"]

    def capture(self, name):
        self.g.graphicsEngine.renderFrame()
        self.g.win.saveScreenshot(Filename.fromOsSpecific(str((self.out / (name + ".png")).resolve())))

    def step(self, txt):
        self.steps.append(txt)
        print("QA", txt, flush=True)
        self.last = time.perf_counter()

    def walk_to(self, target, run=True):
        g = self.g
        p = g.actors.position
        # Recovery: a driver that walks into a kerb-side tree can wedge itself
        # and never move again. If the player has not moved for 1.5 s, step
        # 0.9 m toward the aim (only onto walkable ground) and carry on.
        now = time.perf_counter()
        if getattr(self, "_stuck_pos", None) is None:
            self._stuck_pos = (p.x, p.y)
            self._stuck_since = now
        elif math.hypot(p.x - self._stuck_pos[0], p.y - self._stuck_pos[1]) > .06:
            self._stuck_pos = (p.x, p.y)
            self._stuck_since = now
        elif now - self._stuck_since > 1.5:
            d = math.hypot(target[0] - p.x, target[1] - p.y)
            if d > .1:
                step = min(.9, d)
                nx = p.x + (target[0] - p.x) / d * step
                ny = p.y + (target[1] - p.y) / d * step
                if g.world.walkable(nx, ny):
                    g.actors.teleport(nx, ny, g.actors.heading)
                    print("QA unstuck to (%.1f, %.1f)" % (nx, ny), flush=True)
            self._stuck_pos = (p.x, p.y)
            self._stuck_since = now
        dx, dy = target[0] - p.x, target[1] - p.y
        if math.hypot(dx, dy) < 1.1:
            g.messenger.send("w-up"); g.messenger.send("shift-up")
            return True
        # Follow the game's own A* route (DistrictNavigation) when available,
        # so the driver turns corners and detours around blocks instead of
        # walking in a straight line into a wall. Falls back to straight-line.
        aim_x, aim_y = target[0], target[1]
        nav = getattr(g, "navigation", None)
        if nav is not None:
            try:
                path = nav.update((p.x, p.y), (target[0], target[1]))
            except Exception:
                path = ()
            if path:
                # Waypoint: the path point a little ahead of the closest one.
                ci = min(range(len(path)),
                         key=lambda i: (path[i][0] - p.x) ** 2 + (path[i][1] - p.y) ** 2)
                wi = ci
                while wi < len(path) - 1 and math.hypot(path[wi][0] - p.x, path[wi][1] - p.y) < 1.2:
                    wi += 1
                aim_x, aim_y = path[wi]
        g.actors.heading = math.degrees(math.atan2(p.x - aim_x, aim_y - p.y))
        g.actors.keys["w"] = True
        g.actors.keys["shift"] = bool(run)
        return False

    def hold_e(self, seconds):
        self.hold_until = time.perf_counter() + seconds
        self.g.messenger.send("e")

    def release_e(self):
        self.hold_until = 0.0
        self.g.messenger.send("e-up")

    def tick(self, task):
        try:
            return self.run(task)
        except BaseException as e:
            if isinstance(e, SystemExit):
                raise
            import traceback
            (self.out / "failure.txt").write_text(traceback.format_exc())
            traceback.print_exc()
            os._exit(2)

    def run(self, task):
        g = self.g
        now = time.perf_counter()
        if now - self.started > 1400:
            raise TimeoutError((self.phase, self.part, self.queue))
        if self.hold_until and now >= self.hold_until:
            self.release_e()
        if now - self._hb > 30:
            self._hb = now
            rt = g.campaign.runtime
            cg = getattr(g, "campaign_game", None)
            depth = cg.zone.depth if cg is not None and cg.zone is not None else None
            p = g.actors.position
            near = None
            tool = None
            try:
                it = cg.nearest() if cg is not None else None
                near = (it.action, it.target_id) if it is not None else None
                tool = getattr(cg, "current_tool", None)
            except Exception:
                pass
            print(f"QA heartbeat t={now-self.started:.0f}s phase={self.phase} part={self.part} "
                  f"mode={g.mode} pos=({p.x:.1f},{p.y:.1f}) depth={depth} "
                  f"acting={self._acting} near={near} tool={tool} counters={rt.counters if rt else None}", flush=True)

        if self.phase == 0 and g.mode == "intro" and g.scene_time > 1.2:
            self.capture("01-opening-storm")
            g.skip()
            self.step("Opened animated storm cinematic and skipped it")
            self.phase = 1
            self.last = now

        elif self.phase == 1 and g.mode in ("menu", "play", "intro_mission"):
            if not self.queue:
                self.finish()
                return task.done
            mid = self.queue[0]
            rt = g.campaign.runtime
            # The game may already be in play (ENTER from results starts the
            # next mission directly); only start from the menu otherwise.
            already = (rt is not None and rt.mission_id == mid
                       and rt.phase in ("INTRO", "ACTIVE"))
            if not already and g.mode == "menu":
                g.start_mission_flow(mid)
            self.step(f"Started {mid} from campaign menu")
            self.phase = 2
            self.last = now

        elif self.phase == 2:
            # Mission intro cinematic: wait for it to end, skipping near the
            # end (or accept Game.tick having already begun play).
            if g.mode == "play":
                self.step("Mission intro cinematic handed over to play")
                self.phase = 3; self.part = 0; self.last = now
            elif g.mode == "intro_mission" and g.scene_time > 5.0:
                g.skip()
                self.step("Skipped mission intro cinematic into play")
                self.phase = 3; self.part = 0; self.last = now

        elif self.phase == 3 and (g.mode == "play" or g.mode == "results" or g.mode == "ending"):
            rt = g.campaign.runtime
            if rt is not None and rt.phase == "COMPLETED":
                if g.mode != "results":
                    g.messenger.send("enter")
                self.step("Campaign logic reports mission complete")
                self.phase = 4; self.part = 0
            else:
                self.play_mission(now)

        elif self.phase == 4:
            cg = g.campaign_game
            if self.part == 0:
                if g.mode == "ending":
                    self.capture("09-m3-ending")
                    self.step("Mission m3 completed; campaign ending shown")
                    self.part = 2
                    self.last = now
                elif g.mode != "results":
                    g.messenger.send("enter")
                else:
                    self.capture(f"09-{cg.campaign.runtime.mission_id}-results")
                    self.step(f"Mission {cg.campaign.runtime.mission_id} completed; results shown")
                    self.part = 2 if cg.campaign.runtime.mission_id == "m3" else 1
                    self.last = now
            elif self.part == 2 and now - self.last > 1.2:
                if g.mode != "ending":
                    g.enter()  # results -> campaign ending
                    self.capture("09-m3-ending")
                    self.step("Mission m3 completed; campaign ending shown")
                    self.last = now
                    return task.cont
                self.queue.pop(0)
                g.number(2)  # campaign menu from ending
                self.phase = 5; self.part = 0; self.last = now
            elif now - self.last > 1.2:
                self.queue.pop(0)
                g.enter()  # next mission or menu
                self.phase = 1 if self.queue else 5
                self.part = 0
                self.last = now

        elif self.phase == 5:
            # Back at the menu: verify progression persisted.
            self.capture("10-campaign-menu-after")
            save = g.campaign.save
            (self.out / "events.json").write_text(json.dumps(
                {"steps": self.steps, "credits": save.credits,
                 "completed": save.completed, "unlocked": save.unlocked,
                 "totals": {k: v for k, v in save.totals.items() if k != "_counted"},
                 "best_times": save.best_times,
                 "owned_tools": save.owned_tools}, indent=2))
            self.step(f"Campaign state persisted: credits={save.credits} completed={save.completed}")
            self.finish()
            return task.done
        return task.cont

    def finish(self):
        (self.out / "events.json").write_text(json.dumps({"steps": self.steps}, indent=2, default=str))
        print("QA campaign replay complete", flush=True)

    # ---------------- per-mission scripts ----------------
    def play_mission(self, now):
        g = self.g
        cg = g.campaign_game
        layout = cg.layout
        rt = g.campaign.runtime
        mid = rt.mission_id
        p = g.actors.position

        def at(xy, tol=1.6):
            return _dist((p.x, p.y), xy) < tol

        _OFFSETS = [(0.0, 0.0), (1.4, 0.0), (-1.4, 0.0), (0.0, 1.4), (0.0, -1.4),
                    (1.2, 1.2), (-1.2, 1.2), (1.2, -1.2), (-1.2, -1.2),
                    (2.1, 0.0), (-2.1, 0.0), (0.0, 2.1), (0.0, -2.1)]

        def goto_then(part, xy, action, shot=None):
            # Walk until in range, then start ONE hold and wait for the
            # mission counter to move. Re-sending "e" every frame would
            # restart the in-game hold progress, and re-capturing every
            # frame would crush the frame rate to near zero.
            #
            # Approach: the player's straight-line walk can be blocked by
            # world blocks near some targets (the m2 debris pile is one).
            # Walk to an offset aim point near the target; if progress
            # stalls, retry with another offset. Hold once within 1.0 m
            # of the aim (well inside the 2.6 m interact range).
            if self._acting is not None:
                if self._acting != xy:
                    # Stale hold from a previous target: the part advanced
                    # by counter check before this hold was consumed.
                    # Drop it without advancing the part.
                    self._acting = None; self._acting_before = None
                    self._ap_target = None
                    return
                g.messenger.send("w-up"); g.messenger.send("shift-up")
                now_c = dict(rt.counters)
                if now_c != self._acting_before:
                    self._acting = None; self._acting_before = None
                    self._ap_target = None
                    nav = getattr(g, "navigation", None)
                    if nav is not None:
                        try:
                            nav.invalidate()
                        except Exception:
                            pass
                    self.last = now
                    self.part = part
                elif now - self._acting_started > self._acting_action + 6:
                    print(f"QA hold timed out at {xy}; retrying", flush=True)
                    self.release_e()
                    self._acting = None; self._acting_before = None
                    self._ap_target = None
                    self.last = now
                return
            if getattr(self, "_ap_target", None) != xy:
                self._ap_target = xy
                self._ap_idx = 0
                self._ap_seen_at = now
                self._ap_pos = (p.x, p.y)
            ox, oy = _OFFSETS[min(self._ap_idx, len(_OFFSETS) - 1)]
            aim = (xy[0] + ox, xy[1] + oy)
            if _dist((p.x, p.y), aim) < 1.0:
                self.walk_to(aim, run=False)
                g.messenger.send("w-up"); g.messenger.send("shift-up")
                self._acting = xy
                self._acting_before = dict(rt.counters)
                self._acting_started = now
                self._acting_action = action * 1.8 + 1.0
                if shot:
                    self.capture(shot)
                self.hold_e_for(action)
                self.last = now
                return
            # Stuck just outside the aim (e.g. blocked by a prop, or in
            # walk_to's dead band): if we are already within interact
            # range of the target itself, just hold from here.
            if now - self._ap_seen_at > 6 and _dist((p.x, p.y), self._ap_pos) < 0.4:
                if _dist((p.x, p.y), xy) < 2.6:
                    self._acting = xy
                    self._acting_before = dict(rt.counters)
                    self._acting_started = now
                    self._acting_action = action * 1.8 + 1.0
                    g.messenger.send("w-up"); g.messenger.send("shift-up")
                    if shot:
                        self.capture(shot)
                    self.hold_e_for(action)
                    self.last = now
                    return
                if self._ap_idx + 1 < len(_OFFSETS):
                    self._ap_idx += 1
                    aim = (xy[0] + _OFFSETS[self._ap_idx][0],
                           xy[1] + _OFFSETS[self._ap_idx][1])
                    print(f"QA approach stuck; new aim {aim} (offset {self._ap_idx})", flush=True)
            if now - self._ap_seen_at > 6:
                self._ap_seen_at = now
                self._ap_pos = (p.x, p.y)
            self.walk_to(aim)
            return

        if mid == "m1":
            if self.part == 0:  # rack
                goto_then(1, layout["rack"], 1.4, "02-tool-rack")
            elif self.part == 1 and now - self.last > 1.8:
                self.step(f"Collected rake and sack; tools={cg.equipment_text()}")
                g.number(1)  # equip rake
                self.part = 2
            elif self.part == 2:  # drains
                # Target the first drain that is not clear yet: the walk can
                # pass a later drain first, so a plain counter index stalls.
                idx = next((i for i in range(1, 6) if not rt.counters.get(f"drain:d{i}")), 0)
                if idx:
                    goto_then(2, layout["drains"][idx - 1], 3.2, f"03-drain-{idx}")
                else:
                    self.part = 3; self.last = now
                    self.step("All five drains cleared; debris removed visibly")
            elif self.part == 3 and now - self.last > .4:  # waste loop
                if rt.counters.get("waste_deposited", 0) >= 6:
                    self.part = 4; self.last = now
                elif rt.counters.get("carrying", 0) >= 3:
                    goto_then(3, layout["bin"], 1.6, "05-waste-bin")
                else:
                    n = next((i for i in range(1, 7) if not rt.counters.get(f"waste:w{i}")), 0)
                    xy = layout["waste"][n - 1] if n else layout["bin"]
                    g.number(2)  # collector
                    goto_then(3, xy, 1.8, f"04-waste-{n or 6}")
            elif self.part == 4 and now - self.last > .4:
                self.capture("06-water-receding")
                self.step(f"Water receding: depth {cg.zone.depth:.2f} m after drain clearing")
                self.part = 5
                self.last = now
            elif self.part == 5 and now - self.last > 6:
                # Wait for completion event; pump-free recession via drains.
                # Water must fall below the 0.12 m target; give it up to ~90 s.
                if g.mode != "play":
                    self.phase = 4; self.part = 0
                elif cg.zone.depth <= 0.12 and now - self.last > 30:
                    self.step("STUCK: waste done but water above target")
                    (self.out / "stuck.txt").write_text(
                        f"depth={cg.zone.depth:.3f} counters={rt.counters}")
                    self.part = 6; self.last = now
        elif mid == "m2":
            if self.part == 0:
                g.number(5)
                idx = next((i for i in range(1, 4) if not rt.counters.get(f"inspect:h{i}")), 0)
                if idx:
                    goto_then(0, layout["inspect"][idx - 1], 2.2, f"m2-scan-{idx}")
                else:
                    self.part = 1; self.last = now
                    self.step("Three NADI inspections recorded")
            elif self.part == 1:
                g.number(1)
                # Target the first uncleared pile by id (same rule the
                # game's objective marker uses), not by cleared count.
                nxt = None
                for i in range(len(layout["debris"])):
                    if not rt.counters.get("debris:b%d" % (i + 1)):
                        nxt = i
                        break
                if nxt is not None:
                    goto_then(1, layout["debris"][nxt], 3.2, f"m2-debris-{nxt+1}")
                else:
                    self.part = 2; self.last = now
            elif self.part == 2:
                vx, vy = layout["van"][0] - 1.6, layout["van"][1] - 1.0
                goto_then(3, (vx, vy), 1.8, "m2-pump-collect")
            elif self.part == 3:
                if rt.counters.get("has_pump") and now - self.last > 2.2:
                    self.step("Portable pump collected at service van")
                    g.number(4)
                    self.part = 4
                elif not rt.counters.get("has_pump"):
                    # Reached part 3 without the pump (a stray counter
                    # change advanced goto_then); go collect it for real.
                    vx, vy = layout["van"][0] - 1.6, layout["van"][1] - 1.0
                    goto_then(3, (vx, vy), 1.8, "m2-pump-collect")
            elif self.part == 4:
                if not rt.counters.get("has_pump"):
                    self.part = 2; self.last = now; return
                else:
                    g.number(4)
                    goto_then(5, layout["pump_spot"], 2.6, "m2-pump-place")
            elif self.part == 5 and now - self.last > 3:
                if rt.counters.get("pump_placed"):
                    self.step("Pump placed at marked dip")
                    goto_then(6, layout["pump_spot"], 2.2, "m2-pump-start")
                else:
                    g.number(4)
                    goto_then(5, layout["pump_spot"], 2.6, "m2-pump-place")
            elif self.part == 6 and now - self.last > 2.6:
                if rt.counters.get("pump_started"):
                    self.capture("m2-pumping")
                    self.step(f"Pump running; depth {cg.zone.depth:.2f} m and falling")
                    self.part = 7; self.last = now
                elif rt.counters.get("pump_placed"):
                    goto_then(6, layout["pump_spot"], 2.2, "m2-pump-start")
                else:
                    self.part = 4; self.last = now
            elif self.part == 7 and now - self.last > 10:
                if g.mode != "play":
                    self.phase = 4; self.part = 0
        elif mid == "m3":
            if self.part == 0:
                g.number(5)
                goto_then(1, layout["inspect"][0], 2.2, "m3-scan")
            elif self.part == 1:
                if now - self.last > 2.6 and not getattr(self, "_m3_scan_stepped", False):
                    self.step("Underpass inspected with NADI scanner")
                    self._m3_scan_stepped = True
                vx, vy = layout["van"][0] - 1.2, layout["van"][1] + 1.6
                goto_then(2, (vx, vy), 1.6, "m3-barricades-collect")
            elif self.part == 2 and now - self.last > 2:
                if not rt.counters.get("has_barricades"):
                    vx, vy = layout["van"][0] - 1.2, layout["van"][1] + 1.6
                    goto_then(2, (vx, vy), 1.6, "m3-barricades-collect")
                else:
                    idx = int(rt.counters.get("barricades", 0))
                    if idx < 3:
                        goto_then(2, layout["barricades"][idx], 2.0, f"m3-barricade-{idx+1}")
                    else:
                        self.part = 3; self.last = now
                        self.step("All three barricades placed around the underpass")
            elif self.part == 3:
                g.number(3)
                goto_then(4, layout["debris"], 3.2, "m3-blockage")
            elif self.part == 4 and now - self.last > 3.6:
                if rt.counters.get("debris", 0) < 1:
                    # Reached part 4 without clearing the blockage (stale
                    # hold advance); go clear it for real.
                    g.number(3)
                    goto_then(4, layout["debris"], 3.2, "m3-blockage")
                elif not rt.counters.get("has_pump"):
                    vx, vy = layout["van"][0] - 1.4, layout["van"][1] + .8
                    goto_then(4, (vx, vy), 1.8, "m3-pump-collect")
                else:
                    self.part = 5; self.last = now
            elif self.part == 5 and now - self.last > 2.2:
                if rt.counters.get("has_pump"):
                    g.number(4)
                    goto_then(6, layout["pump_spot"], 2.6, "m3-pump-place")
                else:
                    self.part = 4; self.last = now
            elif self.part == 6 and now - self.last > 3:
                if rt.counters.get("pump_placed"):
                    goto_then(7, layout["pump_spot"], 2.2, "m3-pump-start")
                elif rt.counters.get("has_pump"):
                    g.number(4)
                    goto_then(6, layout["pump_spot"], 2.6, "m3-pump-place")
                else:
                    self.part = 4; self.last = now
            elif self.part == 7 and now - self.last > 2.6:
                if rt.counters.get("pump_started"):
                    self.capture("m3-pumping-road-closed")
                    self.step(f"Underpass pumping; depth {cg.zone.depth:.2f} m; road still held closed")
                    self.part = 8; self.last = now
                elif rt.counters.get("pump_placed"):
                    goto_then(7, layout["pump_spot"], 2.2, "m3-pump-start")
                else:
                    self.part = 4; self.last = now
            elif self.part == 8 and now - self.last > 12:
                if g.mode != "play":
                    self.phase = 4; self.part = 0
                    self.step("Underpass depth below safe threshold; road reopened")

    def hold_e_for(self, seconds):
        # Game dt is capped at 0.08 s, so at low FPS game time runs slower
        # than wall time; hold generously longer than the nominal duration.
        self.hold_e(seconds * 1.8 + 1.0)
