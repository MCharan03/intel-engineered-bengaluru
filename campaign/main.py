"""INTEL Engineered BENGALURU — Operation Monsoon campaign entry point.

The validated original story/science stack (``story.py`` backend,
``science.py`` solver + OpenVINO model, Generation-4 district in
``world.py``) stays in place; this entry point adds the campaign layer on
top: animated storm opening, data-driven missions with physical tools,
hold-E interaction and a gameplay water controller (see
``gameplay_water.py`` — a labelled approximation, not the scientific solver).
"""
import argparse
import gc
import json
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from pathlib import Path

import numpy as np
import psutil
import gltf  # noqa: F401 - registers the Panda3D glTF/GLB model loader
from panda3d.core import (LineSegs, TextNode, TransparencyAttrib, WindowProperties,
                          loadPrcFileData, getModelPath, Filename)
from direct.gui.OnscreenImage import OnscreenImage
from direct.showbase.ShowBase import ShowBase

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cinema
import campaign_cinema
from campaign_core import Campaign, CampaignSave, MISSIONS, PLAYABLE, BY_ID, TOOL_LABELS
from campaign_game import CampaignGame
from interface import Interface, MINT, GOLD, WHITE
from story import SAVE, SITES
from terrain_field import terrain_z

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
getModelPath().prependDirectory(Filename.fromOsSpecific(str(ROOT)))
SETTINGS = SAVE.with_name("settings.json")
SIZES = [(1280, 720), (1600, 900), (1920, 1080)]
PRESETS = ["Intel Performance", "Intel Balanced", "Intel Cinematic"]
QUALITY_SHADOWS = (1024, 1536, 2048)
QUALITY_RAIN_COUNTS = (600, 1350, 2100)
QUALITY_FAR_CLIPS = (310, 330, 355)


def settings():
    try:
        d = json.loads(SETTINGS.read_text())
        return max(0, min(2, int(d["quality"]))), max(0, min(1, float(d["volume"])))
    except (OSError, ValueError, KeyError, TypeError):
        return 0, .65


class Game(ShowBase):
    def __init__(self, args):
        self.quality, self.volume = settings()
        if args.verify:
            self.quality = 0
        w, h = SIZES[self.quality]
        loadPrcFileData("", f"window-title INTEL Engineered BENGALURU\nwin-size {w} {h}\nsync-video true\n"
                             "framebuffer-srgb true\ntextures-power-2 none\n"
                             "audio-library-name p3openal_audio\nnotify-level warning")
        super().__init__()
        self.disableMouse()
        self.adapter = self.win.getGsg().getDriverRenderer()
        if "intel" not in self.adapter.lower():
            raise RuntimeError(f"Intel graphics required. Active adapter: {self.adapter}. "
                               "Select Power saving for runtime/python.exe in Windows Graphics Settings.")
        from world import World
        from gameplay import Gameplay
        self.world = World(self.render)
        self.sun_path = getattr(self.world, "sun_path", None) or self.world.render.find("**/eastern sun")
        from panda3d.core import RenderState, DepthOffsetAttrib, CullFaceAttrib
        self.world.sun.setShadowCaster(True, 1536, 1536)
        self.world.sun.setInitialState(RenderState.make(
            DepthOffsetAttrib.make(-4), CullFaceAttrib.make(CullFaceAttrib.MCullCounterClockwise), 100))
        self.world.sun.getLens().setFilmSize(58, 58)
        self.world.sun.getLens().setNearFar(1, 155)
        self.render.setShaderAuto()
        self.world.sky.setShaderOff()
        self.shadow_anchor = None
        from audio import Mixer
        self.mixer = Mixer(master=self.volume, source_cap=12)
        self.radio = {f.stem: self.loader.loadSfx(str(f.relative_to(ROOT)).replace(os.sep, "/"))
                      for f in (ROOT / "assets/radio").glob("*.wav")}
        for name, sound in self.radio.items():
            self.mixer.add("voice:" + name, sound, "Dialogue")
        self.fx = {n: self.loader.loadSfx("assets/street_audio/" + n + ".wav")
                   for n in ("thunder", "works", "runoff")}
        for name, cat, loop in (("vehicle_engine", "Environment", True), ("vehicle_horn", "SFX", False),
                                ("scanner", "SFX", False), ("ui_tick", "SFX", False),
                                ("mission_complete", "SFX", False)):
            p = ROOT / "assets/street_audio" / (name + ".wav")
            if p.exists():
                self.mixer.add(name, self.loader.loadSfx(str(p.relative_to(ROOT)).replace(os.sep, "/")),
                               cat, loop=loop, max_distance=55)
        self.mixer.set_volumes(master=self.volume, music=self.volume * .6, environment=self.volume,
                               sfx=self.volume, dialogue=self.volume)
        self.actors = Gameplay(self, self.world)
        self.actors.water_depth_provider = self._water_depth_at
        self.actors.sensitivity(.155)
        self.actors.set_volume(environment=self.volume, music=self.volume * .6, dialogue=self.volume)
        self.camLens.setNearFar(.12, 340)
        self.camLens.setFov(69)
        self.ui = Interface(self)
        self.fx["runoff"].setLoop(True); self.fx["runoff"].setVolume(0); self.fx["runoff"].play()
        from navigation import DistrictNavigation
        from minimap import DistrictMap, MinimapOverlay
        self.navigation = DistrictNavigation(self.world, bounds=self.world.district_bounds, cell_size=.75)
        self.district_map = DistrictMap(self.world, self.navigation, size=256,
                                        bounds=self.world.district_bounds)
        self._district_key = "market"
        self._district_maps = {"market": self.district_map}
        self.minimap = MinimapOverlay(self.aspect2d, self.district_map, heading_up=True)
        self.minimap.hide()
        self._map_clock = 0.0
        self.full_map_image = None; self.map_controller = None
        self.last_voice = None
        from winreg import OpenKey, QueryValueEx, HKEY_LOCAL_MACHINE
        with OpenKey(HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as cpu:
            self.cpu = QueryValueEx(cpu, "ProcessorNameString")[0].strip()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.scene_time = 0; self.frames = deque(maxlen=600); self.proc = psutil.Process()
        self.mode = ""; self.vision = False; self.original = False; self.future_view = False
        self.message = ""; self.water = None; self.result = None; self.candidate = None
        self.job = None; self.error = ""; self.tech_centre = None
        self.device = "CPU"; self.rain_mm = 180; self.req = 0; self.timer = 0
        self.storm = 0; self.epoch = -1; self.storm_clock = 0; self.scan_age = 0
        self.verify = args.verify; self.boot = time.perf_counter()
        self.shot = -1
        self.state = None  # legacy Story object kept for science requests
        self.from_menu = False
        self.from_intro = True
        self.hold_e = False
        self._msg_until = 0.0
        self.diagnostics = False
        self.campaign_game = CampaignGame(self)
        self.campaign = self.campaign_game.campaign
        self.reduced_flash = bool(self.campaign.save.reduced_flash)
        self.ring = cinema.survey_ring(self)
        self.marker = self.make_marker()
        self.scan_root = self.render.attachNewNode("engineering vision")
        self.scan_text = TextNode("probe reading"); self.scan_text.setAlign(TextNode.ACenter)
        self.scan_text.setTextColor(.70, 1, .87, 1); self.scan_text.setCardColor(.025, .09, .10, .94)
        self.scan_text.setCardAsMargin(.4, .4, .2, .24)
        self.probe = self.scan_root.attachNewNode(self.scan_text)
        self.probe.setScale(.31); self.probe.setBillboardPointEye(); self.probe.setLightOff()
        self.apply_quality()
        self.opening()
        bindings = [("enter", self.enter), ("space", self.skip),
                    ("e", lambda: self.e_press(True)), ("e-up", lambda: self.e_press(False)),
                    ("v", self.scan), ("tab", self.tech), ("m", self.map_view),
                    ("escape", self.escape), ("f5", self.save),
                    ("1", lambda: self.number(1)), ("2", lambda: self.number(2)),
                    ("3", lambda: self.number(3)), ("4", lambda: self.number(4)),
                    ("5", lambda: self.number(5)), ("b", self.compare),
                    ("r", self.restart_mission),
                    ("f3", self.toggle_diagnostics), ("n", self.new_campaign)]
        for key, func in bindings:
            self.accept(key, func)
        self.accept("wheel_up", self.map_zoom, [1.2])
        self.accept("wheel_down", self.map_zoom, [.83])
        for key, delta in (("arrow_left", (-5, 0)), ("arrow_right", (5, 0)),
                           ("arrow_up", (0, 5)), ("arrow_down", (0, -5))):
            self.accept(key, self.map_pan, [*delta])
        self.taskMgr.add(self.tick, "district runtime", sort=20)
        if args.verify:
            from verify_game import Replay
            self.replay = Replay(self)
            self.taskMgr.add(self.replay.tick, "record traversal", sort=55)
        gc.freeze()

    # ---------------- districts ----------------
    def set_district(self, key):
        """Load one district: geometry, collision, navigation, map and dressing.

        The market, the residential lanes and the underpass are separate
        loadable roots. Only one is visible, and every query (ground height,
        walkable mask, navigation grid, minimap raster) follows it.
        """
        from navigation import DistrictNavigation
        from minimap import DistrictMap
        if key == getattr(self, "_district_key", None):
            return self.world.profiles.get(key)
        profile = self.world.set_district(key)
        self._district_key = key
        self.actors.set_district_visible(key == "market")
        self.navigation = DistrictNavigation(self.world, bounds=profile["bounds"], cell_size=.75)
        maps = getattr(self, "_district_maps", None)
        if maps is None:
            maps = self._district_maps = {}
        if key not in maps:
            maps[key] = DistrictMap(self.world, self.navigation, size=256,
                                    bounds=profile["bounds"])
        self.district_map = maps[key]
        self.minimap.map = self.district_map
        self.minimap._projection_key = None
        self.minimap._route_key = None
        for node in getattr(self.minimap, "_marker_nodes", []):
            node.destroy()
        self.minimap._marker_nodes = []
        self.minimap._markers = []
        if self.minimap.heading_up and self.minimap._oriented_texture is not None:
            self.minimap.image.setTexture(self.minimap._oriented_texture, 1)
        else:
            self.minimap.image.setTexture(self.district_map.texture, 1)
        self.shadow_anchor = None
        self.ring.hide()
        print("M4.1 district loaded:", profile["name"], profile["bounds"], flush=True)
        return profile

    # ---------------- helpers ----------------
    def _water_depth_at(self, x, y):
        cg = getattr(self, "campaign_game", None)
        if cg is not None and cg.zone is not None and self.mode in ("play", "intro_mission"):
            layout = cg.layout
            if layout:
                return cg.zone.depth_at(x, y, layout["zone_centre"], layout["zone_radius"])
        result = getattr(self, "result", None)
        if not result:
            return 0.0
        key = "baseline" if getattr(self, "original", False) else "improved"
        field = result.get(key, {}).get("depth")
        if not field:
            return 0.0
        try:
            from terrain_field import X0, Y0, DX, DY
            fx = (float(x) - X0) / DX - .5; fy = (float(y) - Y0) / DY - .5
            fx = max(0.0, min(len(field[0]) - 1, fx)); fy = max(0.0, min(len(field) - 1, fy))
            x0 = int(fx); y0 = int(fy); x1 = min(len(field[0]) - 1, x0 + 1); y1 = min(len(field) - 1, y0 + 1)
            tx = fx - x0; ty = fy - y0
            top = field[y0][x0] * (1 - tx) + field[y0][x1] * tx
            bottom = field[y1][x0] * (1 - tx) + field[y1][x1] * tx
            return max(0.0, float(top * (1 - ty) + bottom * ty))
        except Exception:
            return 0.0

    def voice(self, name):
        if self.last_voice:
            self.mixer.stop("voice:" + self.last_voice)
        self.last_voice = name if name in self.radio else None
        if self.last_voice:
            self.mixer.play("voice:" + self.last_voice)

    def set_audio_volume(self):
        self.mixer.set_volumes(master=self.volume, music=self.volume * .6,
                               environment=self.volume, sfx=self.volume, dialogue=self.volume)
        self.actors.set_volume(environment=self.volume, music=self.volume * .6, dialogue=self.volume)

    def make_marker(self):
        ls = LineSegs(); ls.setThickness(2); ls.setColor(.55, 1, .81, 1)
        for i in range(33):
            a = i * math.pi / 16; p = (math.cos(a) * .7, math.sin(a) * .7, .15)
            (ls.moveTo if i == 0 else ls.drawTo)(*p)
        ls.moveTo(0, 0, 2.1); ls.drawTo(.22, 0, 2.45); ls.drawTo(0, 0, 2.8)
        ls.drawTo(-.22, 0, 2.45); ls.drawTo(0, 0, 2.1)
        node = self.render.attachNewNode(ls.create()); node.setLightOff(); return node

    def apply_quality(self):
        size = QUALITY_SHADOWS[self.quality]
        self.world.sun.setShadowCaster(True, size, size)
        if hasattr(self, "rain"):
            self.rain.removeNode()
        self.rain = self.make_rain()
        self.camLens.setFar(QUALITY_FAR_CLIPS[self.quality])

    def make_rain(self):
        rng = np.random.default_rng(31); ls = LineSegs()
        ls.setColor(.31, .42, .47, .68); ls.setThickness(1.35)
        for x, y, z in rng.uniform([-11, -9, 0], [11, 16, 13], (QUALITY_RAIN_COUNTS[self.quality], 3)):
            length = rng.uniform(.30, .68); wind = rng.uniform(.07, .18)
            ls.moveTo(x, y, z); ls.drawTo(x - wind, y - .03, z - length)
        node = self.render.attachNewNode(ls.create())
        node.setLightOff(); node.setTransparency(True); return node

    def request_science_for(self, rain_mm):
        from science import compare
        self.rain_mm = rain_mm
        self.req += 1
        if self.water:
            self.water.removeNode(); self.water = None
        if self.job:
            self.job.cancel()
        def run():
            return compare((), rain_mm, self.device)
        self.job = self.pool.submit(run); self.candidate = None; self.result = None; self.error = ""

    def poll(self):
        if not self.job or not self.job.done():
            return
        try:
            self.result = self.job.result(); self.candidate = None
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
            print(self.error, flush=True)
            if self.device != "CPU":
                self.device = "CPU"; self.request_science_for(self.rain_mm)
                self.show_message("NADI  /  GPU unavailable. Retrying on Intel CPU.")
                return
        self.job = None; self.epoch = -1; self.storm_clock = 0
        if self.mode == "tech" and self.tech_centre and getattr(self.tech_centre, "open", False):
            self.tech_centre.draw()

    # legacy compat: original Replay / technology centre reference state
    def save(self):
        if self.verify or self.mode in ("menu", "intro"):
            return
        self.campaign_game.save()

    def show_message(self, text):
        self.message = text
        self.timer = 8
        if " / " in text:
            speaker, line = text.split(" / ", 1)
        else:
            speaker, line = "NADI", text
        cinema.temporary_subtitle(self, speaker.strip(), line.strip())

    # ---------------- screens ----------------
    def opening(self):
        self.mode = "intro"; self.scene_time = 0; self.shot = -1; self.ui.reset()
        self.ui.panel(-2, 1, 4, .11); self.ui.panel(-2, -.74, 4, .27, (.015, .032, .041, .82))
        self.ui.label("title", "", -1.56, -.846, .075, bold=True)
        self.ui.label("tag", "", -1.55, -.927, .045, MINT)
        self.ui.label("skip", "SPACE   Skip", 1.15, -.91, .037)
        self.ui.label("radio", "", -1.55, .923, .045)
        self.ui.label("brand", "OPERATION MONSOON", 1.15, .923, .037, MINT, True)
        self.transitions.fadeIn(1.6)

    def menu(self):
        """Campaign menu: missions with lock/completion status."""
        self.set_district("market")
        self.mode = "menu"; self.ui.reset(); u = self.ui
        self.camera.setPos(-3, -24, 3.1); self.camera.lookAt(5, -3, 2.6)
        u.panel(-1.78, 1, 1.70, 2, (.012, .042, .048, .87)); u.panel(-1.54, .81, .18, .012, MINT)
        u.label("brand", "OPERATION MONSOON   /   CAMPAIGN", -1.54, .69, .042, MINT, True)
        u.label("city", "Bengaluru", -1.56, .38, .17, bold=True)
        u.label("name", "INTEL Engineered BENGALURU", -1.54, .22, .059)
        u.label("tag", "Restore the district. Physically.", -1.54, .10, .047)
        c = self.campaign
        lines = []
        for i, m in enumerate(MISSIONS[:3], 1):
            status = c.status(m.id)
            mark = "done" if status in ("COMPLETED", "RESULTS") else ("open" if status != "LOCKED" else "locked")
            lines.append(f"{i}     {m.title}   [{mark}]")
        u.label("missions", "\n".join(lines), -1.54, -.05, .044, wrap=34)
        u.label("prog", f"Restoration credits   {c.save.credits} CR", -1.54, -.42, .044, GOLD, True)
        u.label("hint", "WASD move  ·  Mouse camera  ·  Hold E use tool\n1-5 tools  ·  M map  ·  TAB NADI centre", -1.54, -.55, .036, wrap=34)
        u.label("settings", "6     Settings          N   New campaign", -1.54, -.72, .048)
        u.label("exit", "7     Exit", -1.54, -.85, .048)

    def start_mission_flow(self, mission_id, replay=False):
        try:
            mission = self.campaign_game.start_mission(mission_id, replay=replay)
        except ValueError as e:
            self.show_message(str(e))
            return
        self.campaign_game.save()
        self.mode = "intro_mission"; self.scene_time = 0; self.shot = -1
        self.ui.reset()
        self.ui.panel(-2, 1, 4, .11); self.ui.panel(-2, -.74, 4, .27, (.015, .032, .041, .82))
        self.ui.label("title", mission.title, -1.56, -.846, .06, bold=True)
        self.ui.label("tag", mission.district, -1.55, -.927, .045, MINT)
        self.ui.label("skip", "SPACE   Skip intro", 1.15, -.91, .037)
        self.ui.label("radio", "", -1.55, .923, .045)

    def play_intro_line(self, speaker, line):
        cinema.temporary_subtitle(self, speaker, line)

    def begin_play_from_intro(self):
        self.campaign.begin_play()
        self.play("",)

    def play(self, msg=""):
        self.mode = "play"; self.message = msg; self.timer = 9; u = self.ui; u.reset()
        self.minimap.show()
        u.panel(-1.74, .94, 1.30, .22, (.016, .041, .05, .8)); u.panel(-1.74, .94, .012, .22, MINT)
        u.label("chapter", "", -1.68, .865, .041, MINT, True)
        u.label("obj", "", -1.68, .765, .052, bold=True, wrap=42)
        u.panel(.93, .95, .85, .135)
        u.label("status", "", 1.00, .865, .037, GOLD, True)
        u.label("prompt", "", .20, -.90, .034, GOLD, True, wrap=46)
        # Compact 5-slot equipment hotbar (bottom centre): small panels
        # with key number + short name; selection highlighted by redraw.
        self._hotbar_x0 = -.42
        self._hotbar_slot_w = .175
        for i in range(5):
            x = self._hotbar_x0 + i * (self._hotbar_slot_w + .012)
            u.panel(x, -.845, self._hotbar_slot_w, .085, (.016, .041, .05, .72))
            u.label("slot%d" % i, "", x + .016, -.872, .030, WHITE, True)
        u.label("health", "", .20, -.955, .032, MINT, True)
        # Thin interaction progress bar under the hotbar.
        self._progress_panel = u.panel(-.30, -.905, .60, .022, (.016, .041, .05, .8))
        self._progress_fill_panel = u.panel(-.30, -.905, .60, .022, MINT)
        self._progress_fill_panel.hide()
        self.vision_card = u.panel(-1.74, .60, 1.28, .88, (.018, .058, .069, 1))
        self.vision_card.hide()
        u.label("vision_title", "", -1.68, .50, .046, MINT, True).hide()
        u.label("vision_body", "", -1.68, .38, .038, wrap=34).hide()
        cinema.clear_subtitle(self)
        if msg:
            if " / " in msg:
                speaker, line = msg.split(" / ", 1)
            else:
                speaker, line = "NADI", msg
            cinema.temporary_subtitle(self, speaker.strip(), line.strip())
        self.hud()

    def hud(self):
        cg = self.campaign_game
        rt = self.campaign.runtime
        mission = self.campaign.mission()
        self.ui.change("chapter", mission.title.upper())
        objective = self.campaign.objective_text()
        if rt and rt.phase == "ACTIVE" and cg.zone is not None:
            objective += f"   ·   water {cg.zone.depth*100:.0f} cm"
        self.ui.change("obj", objective)
        elapsed = 0.0
        if rt:
            elapsed = rt.stats.get("elapsed_s", 0.0)
        mm = int(elapsed // 60); ss = int(elapsed % 60)
        weather = {0: "DRY", 1: "RAIN", 2: "HEAVY RAIN", 3: "STORM"}.get(min(3, int(self.storm * 4)), "RAIN")
        self.ui.change("status", f"{self.campaign.save.credits} CR  /  {mm:02d}:{ss:02d}  /  {weather}")
        # Compact hotbar: "1 Rake", locked slots dimmed, selected gold.
        owned = set(cg._available_tools())
        sel = cg.current_tool
        using = bool(cg.controller.active
                     or getattr(cg, "_thrown_bag", None) is not None)
        from campaign_core import TOOLS as _TOOLS, TOOL_LABELS as _TL
        for i, tool in enumerate(_TOOLS):
            short = _TL[tool].split(" ", 1)[-1] if " " in _TL[tool] else _TL[tool]
            if tool not in owned:
                text = "%d  —" % (i + 1)                 # unavailable
            elif tool == sel and using:
                text = "%d  %s  ·" % (i + 1, short)      # in use
            elif tool == sel:
                text = "%d  %s  *" % (i + 1, short)      # equipped
            else:
                text = "%d  %s" % (i + 1, short)         # collected
            self.ui.change("slot%d" % i, text)
        # prompt / progress
        prompt = ""
        near = cg.nearest()
        frac = 0.0
        if near is not None:
            prompt = near.prompt
            if cg.controller.active:
                frac = cg.controller.fraction
        self.ui.change("prompt", prompt)
        fill = getattr(self, "_progress_fill_panel", None)
        if fill is not None:
            if frac > 0.0:
                fill.show()
                keep = fill.getScale()
                fill.setSx(max(.02, frac))
                if frac < 1.0:
                    fill.setColor(MINT)
            else:
                fill.hide()
        if getattr(self, "diagnostics", False):
            diag = self.ui.labels.get("diag")
            if diag is None:
                diag = self.ui.label("diag", "", -1.70, -.55, .030, wrap=46)
            diag.show()
            self.ui.change("diag", cg.diagnostics_text())
        else:
            diag = self.ui.labels.get("diag")
            if diag is not None:
                diag.hide()
        self.show_vision_info()
        self._map_clock += globalClock.getDt()
        if self._map_clock >= .12:
            self._map_clock = 0.0
            route = ()
            target = cg.current_target_xy()
            if target is not None:
                route = self.navigation.update((self.actors.position.x, self.actors.position.y), target)
            markers = []
            if target is not None:
                markers = [(target[0], target[1], "!")]
            self.minimap.update((self.actors.position.x, self.actors.position.y),
                                heading=self.actors.heading, route=route, markers=markers)

    def show_vision_info(self):
        card = getattr(self, "vision_card", None)
        if card is None:
            return
        on = self.mode == "play" and self.vision and bool(self.result)
        title = self.ui.labels.get("vision_title"); body = self.ui.labels.get("vision_body")
        if title is None or body is None:
            return
        if not on:
            card.hide(); title.hide(); body.hide(); return
        cg = self.campaign_game
        depth_now = cg.zone.depth if cg.zone else 0.0
        mission = self.campaign.mission()
        rem = cg.zone.removed_m3 if cg.zone else 0.0
        card.show(); title.show()
        title.setText(f"NADI  /  {mission.district}")
        sim = self.result["improved"]["depth"]
        try:
            from science import cell_at
            r, k = cell_at(self.actors.position.x, self.actors.position.y)
            solver_cm = 100 * sim[r][k]
        except Exception:
            solver_cm = 0.0
        body.show(); body.setText(
            f"Local flood depth (gameplay model) {100*depth_now:.0f} cm\n"
            f"Safe-access target {100*mission.target_depth:.0f} cm\n"
            f"Water removed so far {rem:.0f} m3\n\n"
            f"Scientific solver here  {solver_cm:.1f} cm\n"
            f"{self.rain_mm} mm scenario storm\n\n"
            "Gameplay depth is a zone approximation.\n"
            "The solver/OpenVINO pair stays on the 44x124 m grid.\n"
            "Synthetic estimate. Not a field reading.")

    def visibility(self):
        from interface import hud_policy
        box = getattr(self, "subtitle_box", None)
        allowed = hud_policy(self.mode if self.mode != "intro_mission" else "intro", self.vision, bool(box and box.visible))
        actors = getattr(self, "actors", None)
        if actors is not None:
            if self.mode != "play" or not (box and box.visible):
                actors.dialogue_focus = None
        self.minimap.setVisible(allowed["minimap"])
        prompt = self.ui.labels.get("prompt")
        if prompt is not None:
            prompt.show() if allowed["prompt"] else prompt.hide()
        # M3.1: hide the equipment hotbar and progress bar outside live
        # play (cinematics, menus, results) so no tool UI floats over film.
        in_play = self.mode == "play"
        for _i in range(5):
            _slot = self.ui.labels.get("slot%d" % _i)
            if _slot is not None:
                _slot.show() if in_play else _slot.hide()
        for _attr in ("_progress_panel", "_progress_fill_panel"):
            _p = getattr(self, _attr, None)
            if _p is not None:
                _p.show() if in_play else _p.hide()
        _health = self.ui.labels.get("health")
        if _health is not None:
            _health.show() if in_play else _health.hide()
        if not allowed["subtitle"] and box:
            box.clear()

    # ---------------- gameplay verbs ----------------
    def e_press(self, on):
        self.hold_e = bool(on)
        if not on:
            self.campaign_game.hold_cancelled()
        if on and self.mode == "play":
            near = self.campaign_game.nearest()
            if near is not None:
                self.mixer.play("ui_tick", position=self.actors.position)

    def scan(self):
        if self.mode != "play":
            return
        self.mixer.play("scanner", position=self.actors.position)
        self.vision = not self.vision
        self.epoch = -1
        if self.vision:
            cinema.clear_subtitle(self)
            cg = self.campaign_game
            if cg.zone is not None:
                txt = (f"NADI  /  Local depth {100*cg.zone.depth:.0f} cm. "
                       f"Target {100*self.campaign.mission().target_depth:.0f} cm. "
                       "Scanner estimates only — operate the tools to change it.")
                self.show_message(txt)
        self.hud()

    def near(self):
        return self.campaign_game.nearest() is not None

    def use(self):
        self.e_press(True)

    def compare(self):
        if self.mode == "tech" and self.tech_centre:
            self.lab("b"); return
        if self.mode == "play" and self.result:
            self.original = not self.original
            self.future_view = True; self.vision = False; self.epoch = -1
            key = "baseline" if self.original else "improved"
            r = self.result[key]
            self.show_message(f"{'ORIGINAL' if self.original else 'YOUR DISTRICT'}  /  "
                              f"same {self.rain_mm} mm storm   •   peak {100*r['peak_m']:.1f} cm   •   "
                              f"area ≥15 cm {r['affected_area_m2']:.0f} m2   •   B to switch")

    def centre(self):
        if self.tech_centre is None:
            from technology import TechnologyCentre
            self.tech_centre = TechnologyCentre(self)
        return self.tech_centre

    def tech(self):
        if self.mode == "play":
            self.centre().scene()
        elif self.mode == "tech":
            self.centre().leave()

    def lab(self, key):
        if self.mode == "tech" and self.tech_centre:
            self.tech_centre.key(key)

    def sheet(self, mode, kicker, title, body, footer):
        self.mode = mode; u = self.ui; u.reset(); u.panel(-1.78, 1, 2.90, 2)
        u.label("k", kicker, -1.55, .77, .048, MINT, True)
        u.label("t", title, -1.56, .53, .094, bold=True)
        u.label("body", body, -1.54, .32, .052, wrap=48)
        u.label("actions", footer, -1.54, -.84, .045, GOLD, True, wrap=55)

    def opts(self):
        self.sheet("settings", "SYSTEM    /    PREFERENCES", "Settings",
            f"{PRESETS[self.quality]}   /   {SIZES[self.quality][0]} × {SIZES[self.quality][1]}\n\n"
            f"Environment volume   {self.volume:.0%}\nMouse sensitivity   {self.actors.camera_sensitivity:.2f}\n"
            f"Reduced flash   {'ON' if self.reduced_flash else 'OFF'}\n"
            "Wheel zoom   /   Q shoulder switch\nAll important field dialogue is subtitled.",
            "1   Resolution     2   Volume     3   Sensitivity     4   Reduced flash     ESC   Back")

    def campaign_completed(self):
        self.campaign.finish_time()
        self.campaign_game.save()
        rt = self.campaign.runtime
        if rt and rt.mission_id == "m3":
            self.actors.road_closed = False
            self.world.transform("road", True)
        self.mixer.play("mission_complete", position=self.actors.position)
        self.mode = "results"; self.scene_time = 0
        self.ui.reset()
        self.ui.panel(-1.73, .86, 1.61, 1.71, (.018, .058, .069, 1.0))
        self.ui.panel(-1.73, .86, .014, 1.71, MINT)
        self.ui.label("k", "OPERATION MONSOON   /   RESULTS", -1.62, .72, .044, MINT, True)
        self.ui.label("t", "District restored", -1.62, .54, .067, bold=True)
        self.ui.label("body", self.campaign.results_text(), -1.62, .39, .045, wrap=30)
        _nxt = "Next mission" if self.campaign.runtime and self.campaign.runtime.mission_id != "m3" else "Campaign ending"
        self.ui.label("actions", f"ENTER   {_nxt}      R   Replay      ESC   Campaign menu", -1.62, -.63, .043, GOLD, True, wrap=31)
        self.storm = max(.12, self.storm - .45)

    def campaign_ending(self):
        self.campaign.finish_time()
        self.campaign_game.save()
        rt = self.campaign.runtime
        if rt and rt.mission_id == "m3":
            self.actors.road_closed = False
            self.world.transform("road", True)
        self.mixer.play("mission_complete", position=self.actors.position)
        self.mode = "ending"; self.scene_time = 0
        self.ui.reset()
        self.ui.panel(-1.73, .86, 1.61, 1.71, (.018, .058, .069, 1.0))
        self.ui.panel(-1.73, .86, .014, 1.71, MINT)
        self.ui.label("k", "OPERATION MONSOON   /   CAMPAIGN COMPLETE", -1.62, .72, .042, MINT, True)
        self.ui.label("t", "A city reborn", -1.62, .54, .067, bold=True)
        self.ui.label("body", self.campaign.campaign_ending_text(), -1.62, .39, .044, wrap=30)
        self.ui.label("actions", "ENTER   Replay Mission 03   1   Explore district   2   Campaign menu   3   NADI centre", -1.62, -.63, .040, GOLD, True, wrap=31)
        self.storm = max(.12, self.storm - .45)

    def open_free_explore(self):
        rt = self.campaign.runtime
        if rt and rt.mission_id == "m3":
            self.actors.road_closed = False
        for tool in ("rake", "collector", "shovel", "pump", "scanner"):
            if tool not in self.campaign.save.owned_tools:
                self.campaign.save.owned_tools.append(tool)
        self.campaign_game.save()
        self.play("NADI  /  Free explore. Walk the district. TAB opens the NADI centre.")

    # ---------------- map ----------------
    def map_view(self):
        if self.mode == "map":
            self.close_map(); return
        if self.mode != "play":
            return
        self.mode = "map"; self.minimap.hide(); self.ui.reset()
        self.map_controller = self.ui.create_map_view(self.district_map, (self.actors.position.x, self.actors.position.y))
        self.draw_full_map()

    def draw_full_map(self):
        if self.full_map_image:
            self.full_map_image.destroy(); self.full_map_image = None
        from minimap import player_arrow_geom
        self.ui.reset()
        backdrop = self.ui.panel(-1.34, 1, 2.68, 2, (.008, .022, .026, 1))
        backdrop.setBin("fixed", -1)
        texture = getattr(self.district_map, "rect_texture", self.district_map.texture)
        self.full_map_image = OnscreenImage(image=texture, parent=self.ui.root, pos=(0, 0, 0), scale=(.79, 1, .79))
        self.full_map_image.setTransparency(TransparencyAttrib.MAlpha)
        self.full_map_image.setBin("fixed", 0)
        self.ui.panel(-.91, .94, 1.82, .16, (.012, .045, .052, .90))
        self.ui.label("map_title", "OPERATION MONSOON    /    CAMPAIGN MAP", -.86, .87, .045, MINT, True)
        self.ui.label("map_help", "M / ESC  Return    ·    Arrows  Pan    ·    Wheel  Zoom", .06, .87, .034)
        legend = []
        for i, m in enumerate(MISSIONS[:3], 1):
            status = self.campaign.status(m.id)
            mark = "done" if status in ("COMPLETED", "RESULTS") else ("open" if status != "LOCKED" else "locked")
            legend.append(f"{i}  {m.district} [{mark}]")
        legend.append("Gold !  Active target")
        legend.append("Mint arrow  You")
        self.ui.label("map_legend", "\n".join(legend), .82, .49, .040, GOLD, True)
        if self.map_controller:
            target = self.campaign_game.current_target_xy()
            if target is not None:
                route = self.navigation.find_path((self.actors.position.x, self.actors.position.y), target)
                if len(route) > 1:
                    line = LineSegs("fullscreen GPS route"); line.setThickness(2.5); line.setColor(1, .72, .26, .98)
                    drawing = False
                    for point in route:
                        u, v = self.map_controller.project(point); x, z = -.79 + u * 1.58, -.79 + v * 1.58
                        if 0 <= u <= 1 and 0 <= v <= 1:
                            if drawing: line.drawTo(x, 0, z)
                            else: line.moveTo(x, 0, z)
                            drawing = True
                        else:
                            drawing = False
                    node = self.ui.root.attachNewNode(line.create()); node.setBin("fixed", 5); node.setDepthTest(False); node.setDepthWrite(False)
                u, v = self.map_controller.project(target)
                u = min(1.0, max(0.0, u)); v = min(1.0, max(0.0, v))
                self.ui.label("map_target", "!", -.79 + u * 1.58, -.79 + v * 1.58, .05, GOLD, True)
            for i, m in enumerate(MISSIONS[:3]):
                if getattr(m, "district_key", "market") != getattr(self, "_district_key", "market"):
                    continue
                point = m.spawn
                u, v = self.map_controller.project(point)
                u = min(1.0, max(0.0, u)); v = min(1.0, max(0.0, v))
                self.ui.label("map_site_" + str(i), str(i + 1), -.79 + u * 1.58, -.79 + v * 1.58, .045, GOLD, True)
            p = self.actors.position; u, v = self.map_controller.project((p.x, p.y))
            arrow = self.ui.root.attachNewNode(player_arrow_geom("map player arrow", (.46, 1.0, .74, 1), .062))
            arrow.setPos(-.79 + u * 1.58, 0, -.79 + v * 1.58); arrow.setR(-float(self.actors.heading))
            arrow.setBin("fixed", 3); arrow.setDepthTest(False); arrow.setDepthWrite(False)

    def map_pan(self, dx, dy):
        if self.mode == "map" and self.map_controller:
            self.map_controller.pan(dx, dy); self.draw_full_map()

    def map_zoom(self, factor):
        if self.mode == "map" and self.map_controller:
            self.map_controller.zoom_by(factor); self.draw_full_map()

    def close_map(self):
        if self.full_map_image:
            self.full_map_image.destroy(); self.full_map_image = None
        if self.map_controller:
            self.map_controller.close(); self.map_controller = None
        self.play()

    # ---------------- input / flow ----------------
    def toggle_diagnostics(self):
        """F3: interaction diagnostic readout. Off by default in release."""
        self.diagnostics = not self.diagnostics
        self.show_message("Interaction diagnostics " +
                          ("ON" if self.diagnostics else "OFF"))

    def new_campaign(self):
        """Start a genuinely fresh campaign. The previous save is archived,
        never deleted, unless the player confirms removal."""
        if self.mode not in ("menu", "pause", "results", "ending", "play"):
            return
        from campaign_core import SAVE as SAVE_PATH
        archived = None
        try:
            if SAVE_PATH.exists():
                stamp = time.strftime("%Y%m%d-%H%M%S")
                target = SAVE_PATH.with_name("campaign-%s.json" % stamp)
                SAVE_PATH.replace(target)
                archived = target.name
        except OSError:
            archived = None
        fresh = CampaignSave()
        self.campaign = Campaign(fresh)
        self.campaign_game.campaign = self.campaign
        self.campaign_game.save()
        self.campaign_game.mission_started = False
        self.ui.reset()
        self.menu()
        self.show_message("New campaign started." +
                          ("  Previous save archived as %s." % archived
                           if archived else "  No previous save found."))

    def number(self, n):
        if self.mode == "menu":
            if n in (1, 2, 3):
                mid = f"m{n}"
                if self.campaign_game.campaign.is_playable(mid):
                    self.start_mission_flow(mid)
                else:
                    self.show_message(f"NADI  /  {BY_ID[mid].title} is locked. Complete the earlier mission.")
            elif n == 6:
                self.from_menu = True; self.opts()
            elif n == 7:
                self.userExit()
        elif self.mode == "play":
            if 1 <= n <= 5:
                ok, msg = self.campaign_game.select_tool(n - 1)
                self.show_message(TOOL_LABELS[self.campaign_game.current_tool] + "  /  " + msg if ok else msg)
        elif self.mode == "tech":
            self.centre().key(str(n))
        elif self.mode == "results":
            if n == 1:
                self.enter()
        elif self.mode == "ending":
            if n == 1:
                self.open_free_explore()
            elif n == 2:
                self.menu()
            elif n == 3:
                self.centre().scene()
        elif self.mode == "pause":
            if n == 1: self.play()
            elif n == 2: self.from_menu = False; self.opts()
            elif n == 3: self.restart_mission()
            elif n == 4: self.save(); self.menu()
        elif self.mode == "settings":
            if n == 1:
                self.quality = (self.quality + 1) % 3
                prop = WindowProperties(); prop.setSize(*SIZES[self.quality]); self.win.requestProperties(prop)
                self.apply_quality()
            elif n == 2:
                self.volume = round((self.volume + .25) % 1.01, 2); self.set_audio_volume()
            elif n == 3:
                self.actors.sensitivity(.02)
            elif n == 4:
                self.reduced_flash = not self.reduced_flash
                self.campaign.save.reduced_flash = self.reduced_flash
                self.campaign_game.reduced_flash = self.reduced_flash
                try:
                    self.campaign.save.write()
                except OSError:
                    pass
            if not self.verify:
                SETTINGS.parent.mkdir(exist_ok=True, parents=True)
                SETTINGS.write_text(json.dumps(dict(quality=self.quality, volume=self.volume)))
            self.opts()

    def restart_mission(self):
        if self.mode not in ("pause", "results", "play", "ending"):
            return
        rt = self.campaign.runtime
        if rt is None:
            return
        self.start_mission_flow(rt.mission_id, replay=True)

    def escape(self):
        if self.mode == "settings":
            if self.from_menu: self.menu()
            else: self.play()
        elif self.mode == "map":
            self.close_map()
        elif self.mode == "tech" and self.tech_centre:
            self.lab("escape")
        elif self.mode in ("results", "ending"):
            self.menu()
        elif self.mode == "pause":
            self.play()
        elif self.mode == "play":
            self.save()
            c = self.campaign
            self.sheet("pause", "OPERATION MONSOON    /    FIELD NOTEBOOK", "Paused",
                       "Position, credits and mission progress are saved locally.\n"
                       "WASD move  ·  Mouse camera  ·  Shift run  ·  Hold E use tool\n"
                       "1-5 tools  ·  M map  ·  TAB NADI centre  ·  V vision  ·  B compare futures",
                       "1   Resume     2   Settings     3   Restart mission     4   Campaign menu")
        elif self.mode == "intro":
            self.menu()
        elif self.mode == "intro_mission":
            self.begin_play_from_intro()

    def skip(self):
        if self.mode == "intro":
            self.menu()
        elif self.mode == "intro_mission":
            self.begin_play_from_intro()
        elif self.mode == "ending":
            self.restart_mission()

    def enter(self):
        if self.mode == "intro":
            self.menu()
        elif self.mode == "menu":
            nxt = self.campaign.save.current
            if nxt in PLAYABLE and self.campaign.is_playable(nxt):
                self.start_mission_flow(nxt)
            else:
                self.start_mission_flow("m1")
        elif self.mode == "results":
            rt = self.campaign.runtime
            nxt = None
            if rt:
                idx = [m.id for m in MISSIONS].index(rt.mission_id)
                if idx + 1 < len(PLAYABLE):
                    nxt = PLAYABLE[idx + 1]
            if rt and rt.mission_id == "m3":
                self.campaign_ending()
            elif nxt and self.campaign.is_playable(nxt):
                self.start_mission_flow(nxt)
            else:
                self.menu()

    # ---------------- frame loop ----------------
    def tick(self, task):
        dt = min(.08, globalClock.getDt()); self.frames.append(globalClock.getDt()); self.scene_time += dt
        self.poll(); p = self.actors.position
        if self.mode == "tech" and self.tech_centre:
            self.tech_centre.update(dt)
        if self.mode == "intro":
            target = campaign_cinema.storm_at(self.scene_time)
        elif self.mode == "intro_mission":
            target = self.campaign.mission().storm
        elif self.mode == "play":
            target = self.campaign.mission().storm
        elif self.mode in ("results", "ending"):
            target = max(.12, self.storm - dt * .05)
        elif self.mode == "menu":
            target = .18
        else:
            target = self.storm
        if self.mode not in ("intro", "intro_mission"):
            self.storm += (target - self.storm) * (1 - math.exp(-dt * 1.1))
        active = self.mode == "play"
        self.actors.update(dt, active=active, storm=self.storm)
        self.visibility()
        restored = self.mode in ("results", "ending")
        self.world.update(dt, self.storm, restored)
        self.fx["runoff"].setVolume(self.volume * self.storm * .45)
        anchor = round(p.y / 8) * 8
        if self.shadow_anchor != anchor:
            self.shadow_anchor = anchor
            self.sun_path.setPos(-30, anchor - 18, 58)
            self.sun_path.lookAt(0, anchor + 6, 0)
        self.marker.hide(); self.rain.hide(); self.scan_root.hide(); self.ring.hide()
        if self.mode == "intro":
            if campaign_cinema.opening_camera(self):
                self.menu()
        elif self.mode == "intro_mission":
            if campaign_cinema.mission_intro_camera(self, self.campaign.mission()):
                self.begin_play_from_intro()
        elif self.mode == "ending":
            pass  # campaign ending sheet is static; do not run story ending_camera
        if self.mode == "play":
            self.campaign_game.tick(dt, self.hold_e)
            self.timer -= dt; self.hud()
            if self.vision and self.result:
                self.scan_age += dt
                cg = self.campaign_game
                if cg is not None and cg.zone is not None:
                    t = cg.current_target_xy()
                    if t is not None:
                        z = self.world.ground_z(t[0], t[1]) + max(.05, cg.zone.depth)
                        self.ring.setPos(t[0], t[1], z)
                        self.ring.setScale(min(1, self.scan_age * 3)); self.ring.show()
        if self.storm > .25 and self.mode != "menu":
            self.rain.show(); self.rain.setPos(self.camera.getX(), self.camera.getY(), (self.scene_time * -10) % 3 - 1)
        if self.result and self.mode in ("play", "tech"):
            if self.mode == "play":
                self.storm_clock += dt
            key = "baseline" if self.original else "improved"
            epoch = (self.original, self.vision, key)
            if self.epoch != epoch:
                if self.water:
                    self.water.removeNode(); self.water = None
                if self.vision or self.future_view:
                    from water import surface
                    self.water = surface(self.render, self.result[key]["depth"], terrain_z)
                self.epoch = epoch
        if self.rain:
            self.rain.setColorScale(1, 1, 1, min(.84, self.storm * .90))
        if self.water:
            self.water.setShaderInput("observer", self.camera.getPos(self.render))
            self.water.setShaderInput("quality", float(self.quality))
            self.water.setShaderInput("stormIntensity", float(self.storm))
        self.mixer.set_listener(self.actors.position)
        self.mixer.update()
        return task.cont

    def userExit(self):
        self.save()
        try:
            self.pool.shutdown(wait=False, cancel_futures=True)
        except Exception:
            pass
        super().userExit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("--verify", action="store_true")
    Game(parser.parse_args()).run()
