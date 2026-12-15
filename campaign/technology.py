"""B6 NADI Intelligence Centre.

One integrated laboratory screen built from real runtime data:

* hardware telemetry read from the live process, Panda3D window and OpenVINO,
* the authoritative 15 x 15 numerical flood solver,
* an explicit OpenVINO inference run with measured compile / cold / warm timings,
* a funding sandbox that never touches the story save,
* a model-information panel,
* a skippable judge demonstration that executes real inference.

Nothing on this screen is a recorded or fabricated number: every value comes
from the current process, the current simulation or the current inference run.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import numpy as np
from panda3d.core import CardMaker, TextNode, Texture, TransparencyAttrib
from direct.gui.OnscreenImage import OnscreenImage

import science
from story import COST, KEYS, WORKS
from terrain_field import DX, DY, X0, Y0, cell_at

INK = (.012, .041, .050, 1.0)
CARD = (.020, .056, .066, 1.0)
MINT = (.52, .93, .78, 1)
GOLD = (1, .79, .48, 1)
WHITE = (.97, .96, .90, 1)
DIM = (.72, .82, .82, 1)
RED = (1, .55, .45, 1)

SCENARIOS = ((120, "MODERATE"), (180, "DESIGN"), (240, "SEVERE"))
PEAK_SCALE_M = 0.90
SITE_LABELS = ("INLET", "CROSSING", "LAKE EDGE")

# Measured once per device for the life of the process. The OpenVINO model is
# cached by science.model(), so a second call cannot report a compile time.
COMPILE_MS: dict[str, float] = {}


def wrap_words(text, width=32):
    """Break a long hardware name so it stays inside a fixed panel."""
    lines, line = [], ""
    for word in str(text).split():
        if line and len(line) + len(word) + 1 > width:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    if line:
        lines.append(line)
    return "\n".join(lines)


def ramp(depth_m: float, peak_m: float = PEAK_SCALE_M) -> tuple[float, float, float]:
    """Ordered blue to red scale for simulated water depth in metres."""
    t = 0.0
    if peak_m > 0:
        t = max(0.0, min(1.0, float(depth_m) / peak_m))
    stops = ((0.00, (.05, .13, .22)), (0.25, (.05, .38, .56)),
             (0.50, (.10, .66, .68)), (0.75, (.86, .74, .26)),
             (1.00, (.87, .24, .17)))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            k = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            return tuple(a + (b - a) * k for a, b in zip(c0, c1))
    return stops[-1][1]


def depth_texture(depth, lake, name="flood field"):
    """Build a Panda texture from a 15 x 15 simulated depth field."""
    rows = len(depth)
    cols = len(depth[0])
    pixels = bytearray(rows * cols * 4)
    for row in range(rows):
        # A ram image row 0 is the bottom of the on-screen quad, and grid row 0
        # is the south edge, so the grid maps to the texture without a flip.
        target = row
        for col in range(cols):
            if lake[row][col]:
                color = (46, 60, 66)
            else:
                r, g, b = ramp(depth[row][col])
                color = (int(r * 255), int(g * 255), int(b * 255))
            index = (target * cols + col) * 4
            # Panda reads a ram image as blue, green, red, alpha.
            pixels[index:index + 4] = bytes((color[2], color[1], color[0], 255))
    texture = Texture(name)
    texture.setup2dTexture(cols, rows, Texture.TUnsignedByte, Texture.FRgba)
    texture.setRamImage(bytes(pixels))
    texture.setMagfilter(Texture.FTLinear)
    texture.setMinfilter(Texture.FTLinear)
    return texture


def lake_mask(actions) -> list:
    grid = science.build_grid(tuple(actions))
    return [[tile["tile_type"] == "lake" for tile in row] for row in grid]


def land_metrics(depth, lake):
    """Peak and mean depth over land cells only."""
    values = [depth[r][c] for r in range(15) for c in range(15) if not lake[r][c]]
    return dict(peak_m=float(max(values)), mean_m=float(sum(values) / len(values)))


def exposure(depth, lake, threshold=science.WATERLOGGED_M):
    """Cells at or above the 15 cm waterlogging threshold, land only."""
    return sum(1 for r in range(15) for c in range(15)
               if not lake[r][c] and depth[r][c] >= threshold)


def device_options():
    """Intel CPU and integrated-GPU inference devices that OpenVINO reports."""
    try:
        return list(science.inference_devices())
    except Exception:
        return ["CPU"]


def measure_inference(device, actions, rain_mm, runs=24):
    """Compile, cold-start and warm latency for one device and one input."""
    grid = science.build_grid(tuple(actions))
    inputs = science.encode(grid, rain_mm)
    started = perf_counter()
    compiled, full_name = science.model(device)
    compile_ms = (perf_counter() - started) * 1000.0
    if compile_ms > 1.0 or device not in COMPILE_MS:
        COMPILE_MS[device] = compile_ms
    request = compiled.create_infer_request()
    started = perf_counter()
    output = request.infer({0: inputs})
    cold_ms = (perf_counter() - started) * 1000.0
    reference = np.array(output[compiled.output(0)])[0, 0].copy()
    warm = []
    drift = 0.0
    for _ in range(runs):
        started = perf_counter()
        output = request.infer({0: inputs})
        warm.append((perf_counter() - started) * 1000.0)
        current = np.array(output[compiled.output(0)])[0, 0]
        drift = max(drift, float(np.abs(current - reference).max()))
    return dict(device=device, full_name=full_name, compile_ms=COMPILE_MS[device],
                compiled_now=bool(compile_ms > 1.0),
                cold_ms=cold_ms, median_ms=float(np.median(warm)),
                p95_ms=float(np.percentile(warm, 95)), runs=len(warm),
                self_consistency_m=drift, depth=reference)


class TechnologyCentre:
    """The integrated Intel laboratory. Owns its own worker and its own budget."""

    def __init__(self, app):
        self.app = app
        self.ui = app.ui
        self.devices = device_options()
        self.device = app.device if app.device in self.devices else self.devices[0]
        self.budget = 80
        self.funded: list[str] = []
        self.rain = 180
        self.view_improved = True
        self.cursor = cell_at(*science.SITES["drain"])
        self.panel = "lab"
        self.replay = False
        self.replay_clock = 0.0
        self.replay_frame = -1
        self.job = None
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="nadi-lab")
        self.result = None
        self.telemetry = None
        self.stale = True
        self.notice = "Press R to run the OpenVINO forecast."
        self.heat_image = None
        self.textures: dict[str, Texture] = {}
        self.demo = None
        self.demo_clock = 0.0
        self.demo_step = 0
        self.demo_wait = False
        self.open = False
        self.peak_memory = 0.0
        try:
            import openvino
            self.openvino_version = openvino.__version__.split("-")[0]
        except Exception:
            self.openvino_version = "unavailable"

    # ----------------------------------------------------------------- state
    @property
    def spent(self):
        return sum(COST[KEYS.index(key)] for key in self.funded)

    @property
    def remaining(self):
        return self.budget - self.spent

    def actions(self):
        return tuple(self.funded)

    def scene(self):
        """Open the laboratory from the field."""
        self.open = True
        self.app.mode = "tech"
        self.app.minimap.hide()
        self.draw()
        if self.result is None and not self.stale:
            self.stale = True

    def leave(self):
        self.open = False
        self.demo = None
        self.replay = False
        self.app.play()

    def reset_sandbox(self):
        if self.job:
            self.job.cancel()
        self.funded = []
        self.rain = 180
        self.view_improved = True
        self.replay = False
        self.replay_frame = -1
        self.result = None
        self.telemetry = None
        self.stale = True
        self.notice = "Sandbox reset. Story credits untouched."
        self.draw()

    def toggle_intervention(self, key):
        if self.job:
            self.notice = "Waiting for the current analysis to finish."
            self.draw()
            return
        cost = COST[KEYS.index(key)]
        if key in self.funded:
            self.funded.remove(key)
            self.notice = f"{WORKS[KEYS.index(key)]} withdrawn from the sandbox."
        elif cost > self.remaining:
            self.notice = (f"{WORKS[KEYS.index(key)]} costs {cost} credits; "
                           f"only {self.remaining} remain in this sandbox.")
            self.draw()
            return
        else:
            self.funded.append(key)
            self.notice = f"{WORKS[KEYS.index(key)]} funded in the sandbox ({cost} credits)."
        self.stale = True
        self.run_analysis()

    def set_storm(self, index):
        if self.job:
            return
        self.rain = SCENARIOS[max(0, min(2, index))][0]
        self.replay_frame = -1
        self.stale = True
        self.notice = f"{self.rain} mm over the fixed three-hour storm."
        self.run_analysis()

    def cycle_device(self):
        if self.job:
            return
        if len(self.devices) < 2:
            self.notice = "Only one Intel inference device is available."
            self.draw()
            return
        self.device = self.devices[(self.devices.index(self.device) + 1) % len(self.devices)]
        self.app.device = self.device
        self.stale = True
        self.notice = f"Inference device changed to {self.device}."
        self.run_analysis()

    # ------------------------------------------------------------- analysis
    def run_analysis(self):
        """Start one real paired simulation plus one measured inference run."""
        if self.job:
            return
        rain, actions, device = self.rain, self.actions(), self.device
        self.stale = True
        self.notice = "Running the solver pair and the OpenVINO forecast..."
        self.draw()
        self.job = self.executor.submit(self._work, device, actions, rain)

    def _work(self, device, actions, rain):
        started = perf_counter()
        paired = science.compare(actions, rain, device)
        total_ms = (perf_counter() - started) * 1000.0
        measured = measure_inference(device, actions, rain)
        consistency = None
        if device != "CPU":
            try:
                cpu = measure_inference("CPU", actions, rain, runs=8)
                consistency = float(np.abs(measured["depth"] - cpu["depth"]).max())
            except Exception:
                consistency = None
        return dict(paired=paired, measured=measured, total_ms=total_ms,
                    consistency_m=consistency, rain=rain, actions=tuple(actions),
                    device=device, lake=lake_mask(actions))

    def poll(self):
        if not self.job or not self.job.done():
            return
        try:
            self.result = self.job.result()
            self.telemetry = self.result["measured"]
            self.job = None
            self.stale = False
            self.replay_frame = -1
            self.replay_clock = 0.0
            self.notice = "Analysis complete."
            self.textures.clear()
        except Exception as error:  # a failed run must never kill the game
            self.job = None
            self.result = None
            self.telemetry = None
            self.stale = True
            self.notice = f"Inference failed: {type(error).__name__}: {error}"
            if self.device != "CPU" and "CPU" in self.devices:
                self.device = "CPU"
                self.app.device = "CPU"
                self.notice += " Falling back to the Intel CPU."
                self.job = self.executor.submit(self._work, "CPU", self.actions(), self.rain)
        self.draw()

    # -------------------------------------------------------------- drawing
    def _panel(self, x, z, w, h, color=CARD):
        card = CardMaker("lab panel")
        card.setFrame(0, w, -h, 0)
        node = self.ui.root.attachNewNode(card.generate())
        node.setPos(x, 0, z)
        node.setColor(color)
        node.setTransparency(TransparencyAttrib.MAlpha)
        node.setBin("fixed", 1)
        # An opaque plate: the shared depth buffer must not let the street
        # show through the laboratory text.
        node.setDepthTest(False)
        node.setDepthWrite(False)

    def _text(self, key, value, x, z, size=.038, color=WHITE, bold=False):
        self.ui.label(key, value, x, z, size, color, bold)

    def _value(self, key):
        if key in self.ui.labels:
            return self.ui.labels[key].getText()
        return None

    def draw(self):
        """Rebuild the laboratory layout. Labels are cached for cheap updates."""
        ui = self.ui
        a = self.app.getAspectRatio()
        left, right = -a + .045, a - .045
        self.ui.reset()
        self.heat_image = None
        # Header
        self._panel(left, .985, right - left, .155, INK)
        self._text("lab_title", "NADI   /   INTEL INTELLIGENCE CENTRE", left + .035, .925, .046, MINT, True)
        footer = ("1 2 3  Storm    7 8 9  Sandbox works    4  Device    R  Run AI    B  Pair    "
                  "6  Model    0  Reset    L  Replay    J  Demo    ESC  Field")
        self._panel(left, -.905, right - left, .075, INK)
        self._text("lab_footer2", footer, left + .035, -.945, .028, DIM)

        if self.panel == "model":
            self._model_panel()
            return
        self._telemetry_panel(left)
        self._laboratory_panel(left + .62, .84, a)
        self._sandbox_panel(right - 1.10, .84)

    # -- left column ------------------------------------------------------
    def _telemetry_panel(self, left):
        app = self.app
        width = .58
        top = .84
        self._panel(left, top, width, 1.76, CARD)
        self._panel(left, top, .012, 1.76, MINT)
        x = left + .028
        z = top - .075
        self._text("tel_head", "INTEL HARDWARE", x, z, .040, MINT, True)
        z -= .075
        self._text("tel_render", "GRAPHICS RENDERING", x, z, .030, DIM, True)
        z -= .048
        adapter = wrap_words(app.adapter, 34)
        self._text("tel_adapter", adapter, x, z, .031, WHITE, False)
        z -= .052 + .033 * adapter.count("\n")
        self._text("tel_gpu_note", "OpenGL, Intel integrated only", x, z, .026, DIM)
        z -= .070
        self._text("tel_cpu_head", "PROCESSOR", x, z, .030, DIM, True)
        z -= .048
        cpu = wrap_words(app.cpu, 34)
        self._text("tel_cpu", cpu, x, z, .029, WHITE)
        z -= .070 + .030 * cpu.count("\n")
        self._text("tel_ov", f"OpenVINO {self.openvino_version}", x, z, .030, WHITE)
        z -= .048
        self._text("tel_devices", "Devices: " + ", ".join(self.devices), x, z, .026, DIM)
        z -= .070
        self._text("tel_ai_head", "AI INFERENCE", x, z, .030, DIM, True)
        z -= .048
        device_line = self.device + "\n" + wrap_words(self._device_name(), 36)
        self._text("tel_device", device_line, x, z, .026, GOLD)
        z -= .048 + .028 * device_line.count("\n")
        self._text("tel_precision", "FP32 compute, FP16 weights in IR", x, z, .026, DIM)
        z -= .070
        self._text("tel_lat_head", "MEASURED THIS RUN", x, z, .030, DIM, True)
        z -= .048
        tele = self.telemetry
        if tele and not self.job:
            self._text("tel_lat", f"Warm median {tele['median_ms']:.2f} ms / P95 {tele['p95_ms']:.2f} ms",
                       x, z, .027, WHITE)
            z -= .040
            if tele["compiled_now"]:
                self._text("tel_lat2", f"Compile {tele['compile_ms']:.1f} ms / cold {tele['cold_ms']:.2f} ms",
                           x, z, .027, WHITE)
            else:
                self._text("tel_lat2", f"Graph already compiled / cold {tele['cold_ms']:.2f} ms",
                           x, z, .027, WHITE)
            z -= .040
            if tele.get("consistency_m") is not None:
                self._text("tel_lat3", f"Max diff vs CPU {tele['consistency_m']*1000:.2f} mm",
                           x, z, .027, WHITE)
            else:
                self._text("tel_lat3", f"Repeatable to {tele['self_consistency_m']*1000:.3f} mm",
                           x, z, .027, WHITE)
        else:
            self._text("tel_lat", "Compile / cold / warm: not measured", x, z, .027, DIM)
            z -= .040
            self._text("tel_lat2", "Press R to run a fresh inference", x, z, .027, DIM)
            z -= .040
            self._text("tel_lat3", " ", x, z, .027, DIM)
        z -= .070
        self._text("tel_app_head", "APPLICATION", x, z, .030, DIM, True)
        z -= .048
        rss = self.app.proc.memory_info().rss / 1048576.0
        self.peak_memory = max(self.peak_memory, rss)
        frames = list(self.app.frames)
        if frames:
            mean_ms = float(np.mean(frames)) * 1000.0
            p95_ms = float(np.percentile(frames, 95)) * 1000.0
            fps = 1000.0 / mean_ms
            self._text("tel_rss", f"Memory {rss:.0f} MiB / peak {self.peak_memory:.0f} MiB", x, z, .027, WHITE)
            z -= .040
            self._text("tel_fps", f"{fps:.1f} FPS   P95 {p95_ms:.1f} ms", x, z, .027, WHITE)
        else:
            self._text("tel_rss", f"Memory {rss:.0f} MiB", x, z, .027, WHITE)
            z -= .040
            self._text("tel_fps", "Frame timing starting up", x, z, .027, DIM)
        z -= .062
        self._text("tel_note",
                   "Rendering and AI run on different Intel engines.\n"
                   "No utilisation or NPU figure is available, so none is shown.",
                   x, z, .024, DIM)

    def _device_name(self):
        try:
            return science.inference_devices()[self.device]
        except Exception:
            return ""

    # -- centre column ----------------------------------------------------
    def _laboratory_panel(self, x, top, aspect):
        width = aspect - .045 - x - 1.13
        self._panel(x, top, width, 1.76, CARD)
        self._panel(x, top, .012, 1.76, GOLD)
        self._text("lab_head", "FLOOD LABORATORY", x + .028, top - .075, .040, GOLD, True)
        storm = next((label for value, label in SCENARIOS if value == self.rain), "CUSTOM")
        self._text("lab_storm", f"STORM {self.rain} mm / 3 h   {storm}", x + .028, top - .125, .030, WHITE)
        self._text("lab_dev", f"Device {self.device}   Spend {self.spent} / {self.budget} CR",
                   x + .028, top - .168, .028, DIM)

        # Heatmap: the real 15 x 15 grid, drawn at its true 44 m x 124 m aspect.
        map_x = x + .28
        map_z = -.10
        map_w = .40
        map_h = map_w * (124.0 / 44.0)
        view = self._view_field()
        self._panel(map_x - .012, map_z + map_h / 2 + .012, map_w + .024, map_h + .024,
                    (.004, .014, .018, .96))
        if view is not None:
            texture = self._texture(view["key"], view["depth"], view["lake"])
            self.heat_image = OnscreenImage(image=texture, parent=self.ui.root,
                                            pos=(map_x, 0, map_z), scale=(map_w / 2, 1, map_h / 2))
            self.heat_image.setTransparency(TransparencyAttrib.MAlpha)
            self.heat_image.setBin("fixed", 2)
        self._text("lab_frame", self._frame_label(view), map_x - .012, map_z + map_h / 2 + .030,
                   .026, DIM)
        self._text("lab_north", "N", map_x - .065, map_z + map_h / 2 - .012, .030, WHITE, True)
        self._text("lab_south", "44 m wide / 124 m long", map_x - .012, map_z - map_h / 2 - .040, .024, DIM)

        # Legend
        legend_x = map_x + map_w + .04
        self._text("lab_legend", "DEPTH", legend_x, map_z + map_h / 2, .028, DIM, True)
        step = map_h / 8.0
        for index in range(7):
            value = PEAK_SCALE_M * (6 - index) / 6.0
            z = map_z + map_h / 2 - .055 - index * step
            r, g, b = ramp(value)
            self._panel(legend_x, z, .075, step - .012, (r, g, b, 1))
            self._text(f"legend_{index}", f"{value:.2f} m", legend_x + .095, z - step + .030, .026, WHITE)
        lake_z = map_z + map_h / 2 - .055 - 7 * step
        self._panel(legend_x, lake_z, .075, step - .012, (46 / 255, 60 / 255, 66 / 255, 1))
        self._text("legend_lake", "lake cell", legend_x + .095, lake_z - step + .030, .026, DIM)

        # Readouts
        rx = legend_x + .20
        rz = map_z + map_h / 2 - .02
        data = self.result
        if data:
            base = data["paired"]["baseline"]
            improved = data["paired"]["improved"]
            lake = data["lake"]
            row, col = self.cursor
            land_base = base["depth"][row][col] if not lake[row][col] else 0.0
            land_improved = improved["depth"][row][col] if not lake[row][col] else 0.0
            prediction = data["paired"]["forecast"]["depth"][row][col]
            if lake[row][col]:
                prediction = 0.0
            cx, cy = X0 + DX * (col + .5), Y0 + DY * (row + .5)
            self._text("lab_cursor", f"CELL {row},{col}   x {cx:.0f} m   y {cy:.0f} m",
                       rx, rz, .028, GOLD, True)
            self._text("lab_depth", f"Solver now    {100*land_base:5.1f} cm\n"
                                    f"Solver after  {100*land_improved:5.1f} cm\n"
                                    f"Model after   {100*prediction:5.1f} cm",
                       rx, rz - .050, .027, WHITE)
            peak_base = base["peak_m"]
            peak_after = improved["peak_m"]
            cells_base = exposure(base["depth"], lake)
            cells_after = exposure(improved["depth"], lake)
            self._text("lab_totals",
                       f"Peak depth     {100*peak_base:5.1f} -> {100*peak_after:5.1f} cm\n"
                       f"Area >= 15 cm  {cells_base:3d} -> {cells_after:3d} cells",
                       rx, rz - .190, .027, WHITE)
            self._text("lab_arrow", "Arrows inspect a cell. B switches the pair.",
                       rx, rz - .296, .024, DIM)
        else:
            self._text("lab_cursor", "No analysis for this configuration yet.",
                       rx, rz, .028, DIM, True)
            self._text("lab_depth", "Press R to run the numerical solver pair\n"
                                    "and one measured OpenVINO inference.",
                       rx, rz - .050, .027, WHITE)
            self._text("lab_totals", "", rx, rz - .190, .027, WHITE)
            self._text("lab_arrow", "Arrows inspect a cell. B switches the pair.",
                       rx, rz - .296, .024, DIM)
        self._text("lab_notice", self.notice, x + .028, -0.760, .027, GOLD)

    def _view_field(self):
        data = self.result
        if not data:
            return None
        pair = "improved" if self.view_improved else "baseline"
        frames = data["paired"][pair].get("frames") or []
        if self.replay and frames:
            index = max(0, min(len(frames) - 1, self.replay_frame))
            return dict(key=f"{pair}-frame-{index}", depth=frames[index], lake=data["lake"],
                        label=f"{pair.upper()}  STEP {index+1}/{len(frames)}")
        return dict(key=pair, depth=data["paired"][pair]["depth"], lake=data["lake"],
                    label=pair.upper() + " FINAL")

    def _frame_label(self, view):
        if view is None:
            return "NO FIELD"
        if self.stale:
            return "STALE - PRESS R"
        return view["label"]

    def _texture(self, key, depth, lake):
        cached = self.textures.get(key)
        if cached is None:
            cached = depth_texture(depth, lake, key)
            self.textures[key] = cached
        return cached

    # -- right column -----------------------------------------------------
    def _sandbox_panel(self, x, top):
        width = 1.10
        self._panel(x, top, width, 1.00, CARD)
        self._panel(x, top, .012, 1.00, WHITE)
        tx = x + .028
        self._text("sb_head", "ENGINEERING SANDBOX", tx, top - .062, .036, WHITE, True)
        self._text("sb_note", "Fictional credits. The story save is not touched.",
                   tx, top - .100, .023, DIM)
        z = top - .150
        for index, (key, work, cost) in enumerate(zip(KEYS, WORKS, COST)):
            funded = key in self.funded
            mark = "FUNDED" if funded else "      "
            color = MINT if funded else WHITE
            self._text(f"sb_{index}", f"{index+7}  {work}   {cost} CR   {mark}",
                       tx, z, .028, color)
            z -= .046
        self._text("sb_budget", f"SPENT {self.spent}   /   REMAINING {self.remaining}",
                   tx, z - .012, .030, GOLD, True)
        z -= .058
        data = self.result
        if data:
            base = data["paired"]["baseline"]
            improved = data["paired"]["improved"]
            lake = data["lake"]
            peak_b, peak_i = base["peak_m"], improved["peak_m"]
            area_b, area_i = exposure(base["depth"], lake), exposure(improved["depth"], lake)
            delta = peak_i - peak_b
            percent = (100.0 * delta / peak_b) if peak_b > 0 else 0.0
            self._text("sb_peak", f"Peak depth    {100*peak_b:5.1f} -> {100*peak_i:5.1f} cm",
                       tx, z, .027, WHITE)
            self._text("sb_area", f"Area >= 15 cm {area_b:3d} -> {area_i:3d} cells",
                       tx, z - .040, .027, WHITE)
            self._text("sb_delta", f"Change {100*delta:+.1f} cm ({percent:+.1f} %)   {area_i-area_b:+d} cells",
                       tx, z - .080, .027, MINT if delta < -0.0005 else WHITE)
            self._text("sb_hint", "Works act on a few cells, so a small change is normal.",
                       tx, z - .118, .022, DIM)
        else:
            self._text("sb_peak", "Peak depth    awaiting analysis", tx, z, .027, DIM)
            self._text("sb_area", "Area >= 15 cm awaiting analysis", tx, z - .040, .027, DIM)
            self._text("sb_delta", "", tx, z - .080, .027, DIM)
            self._text("sb_hint", "Works act on a few cells, so a small change is normal.",
                       tx, z - .118, .022, DIM)

        # Inference block
        ai_top = top - 1.06
        self._panel(x, ai_top, width, .70, CARD)
        self._panel(x, ai_top, .012, .70, MINT)
        self._text("ai_head", "OPENVINO LIVE RUN", tx, ai_top - .062, .036, MINT, True)
        tele = self.telemetry
        if self.job:
            self._text("ai_state", "Running inference and solver pair...", tx, ai_top - .105, .027, GOLD)
            self._text("ai_det", "Measured cold and warm timings follow.", tx, ai_top - .145, .024, DIM)
        elif tele:
            self._text("ai_state", f"{tele['device']}  /  {tele['runs']} warm runs", tx, ai_top - .105, .027, WHITE)
            compile_line = (f"Compile {tele['compile_ms']:.1f} ms   Cold {tele['cold_ms']:.2f} ms"
                            if tele["compiled_now"] else
                            f"Graph cached   Cold {tele['cold_ms']:.2f} ms")
            self._text("ai_det",
                       f"Median {tele['median_ms']:.2f} ms   P95 {tele['p95_ms']:.2f} ms\n"
                       + compile_line,
                       tx, ai_top - .150, .025, WHITE)
            forecast = self.result["paired"]["forecast"] if self.result else None
            if forecast:
                self._text("ai_mae", f"Land-cell MAE vs solver {1000*forecast['mae_m']:.2f} mm",
                           tx, ai_top - .240, .025, GOLD)
        else:
            self._text("ai_state", "No inference run in this process yet.", tx, ai_top - .105, .027, DIM)
            self._text("ai_det", "Press R to compile the model and run it.", tx, ai_top - .150, .025, DIM)
        self._text("ai_lim", "Surrogate trained on synthetic scenarios. Not validated\n"
                             "against observed Bengaluru flooding.",
                   tx, ai_top - .545, .023, DIM)

    # -- model transparency ----------------------------------------------
    def _model_panel(self):
        a = self.app.getAspectRatio()
        x, top, width, height = -a + .045, .83, (a - .045) * 2 - .09, 1.74
        self._panel(x + .02, top, width - .04, height, (.010, .026, .032, .98))
        tx = x + .06
        self._text("mi_head", "MODEL INFORMATION   /   NADI FLOOD SURROGATE", tx, top - .075, .042, MINT, True)
        body = (
            "TRAINING DATA\nThe surrogate was trained on synthetic scenarios produced by the\n"
            "numerical solver in this project, not on observed flood records.\n\n"
            "ARCHITECTURE\nFully convolutional network, 12 input channels, 77,409 parameters,\n"
            "one output channel. Deployed as an FP32 OpenVINO graph with FP16 weights.\n\n"
            "INPUTS\nElevation, drain capacity, blockage, three intervention flags, lake,\n"
            "residential and road flags, rainfall and surface permeability.\n\n"
            "OUTPUT\nFinal water depth in metres for all 225 cells of the 15 x 15 grid.\n\n"
            "VALIDATION\nPaired solver scenarios across 120, 180 and 240 mm storms, all\n"
            "intervention combinations, 1,000 closed-grid conservation trials and\n"
            "cross-device output comparison. Agreement with the simulator only.\n\n"
            "LIMITATIONS\nThe flood prediction model is a surrogate trained on synthetic simulation\n"
            "scenarios. It has not been validated against observed Bengaluru flooding.\n"
            "The district is Bengaluru-inspired, not a geographically verified digital twin.\n"
            "Visual dressing is artistic and is not part of the modelled flood reduction."
        )
        self._text("mi_body", body, tx, top - .135, .030, WHITE)
        self._text("mi_close", "6 or I   Close model information", tx, -.79, .028, GOLD, True)

    # ------------------------------------------------------------- update
    def update(self, dt):
        """Per-frame work: poll the worker, advance replay and the demo clock."""
        if self.job:
            self.poll()
            return
        if self.replay and self.result:
            self.replay_clock += dt
            frames = self.result["paired"][
                "improved" if self.view_improved else "baseline"].get("frames") or []
            if frames:
                index = int(self.replay_clock / 1.2) % len(frames)
                if index != self.replay_frame:
                    self.replay_frame = index
                    view = self._view_field()
                    if view is not None and self.heat_image is not None:
                        self.heat_image.setTexture(self._texture(view["key"], view["depth"], view["lake"]), 1)
                        self.ui.change("lab_frame", self._frame_label(view))
        elif self.replay and not self.result:
            self.replay_clock += dt
        if self.demo is not None:
            self._advance_demo(dt)

    def demo_steps(self):
        return (
            ("1 / 8   THE PROBLEM",
             "One Bengaluru district, one three-hour storm.\n"
             "Drains block, water ponds and the crossing floods.\n"
             "Engineers change the district, not the storm."),
            ("2 / 8   RENDERING HARDWARE",
             f"This frame is drawn by {self.app.adapter}.\n"
             f"The processor is {self.app.cpu}.\n"
             "Rendering uses Intel integrated graphics only."),
            ("3 / 8   LIVE OPENVINO INFERENCE",
             f"Running the model on the Intel {self.device} device now.\n"
             "Compile, cold start and warm latency are measured."),
            ("4 / 8   PREDICTED FLOOD FIELD",
             "The colours are the model's depth estimate for every cell.\n"
             "Darker blue is shallow, red is deep water."),
            ("5 / 8   SOLVER COMPARISON",
             "The numerical solver runs the same storm.\n"
             "The difference tells us how good the surrogate is."),
            ("6 / 8   ENGINEERING INTERVENTION",
             "Clearing the inlet is funded in the sandbox.\n"
             "The story budget and save stay untouched."),
            ("7 / 8   MEASURED OUTCOME",
             "These numbers are the new paired result.\n"
             "A small change is honest: the works affect a few cells."),
            ("8 / 8   LIMITATIONS",
             "The surrogate was trained on synthetic scenarios.\n"
             "It is not validated against observed Bengaluru flooding.\n"
             "The district is Bengaluru-inspired, not a digital twin."),
        )

    def start_demo(self):
        self.demo = True
        self.demo_step = 0
        self.demo_clock = 0.0
        self.demo_wait = False
        self.funded = []
        self.rain = 180
        self.stale = True
        self.result = None
        self.telemetry = None
        self._demo_draw()

    def stop_demo(self):
        self.demo = None
        self.draw()

    def _demo_draw(self):
        steps = self.demo_steps()
        title, body = steps[min(len(steps) - 1, self.demo_step)]
        a = self.app.getAspectRatio()
        self.ui.reset()
        self.heat_image = None
        self._panel(-a + .045, .985, 2 * a - .09, .155, INK)
        self._text("demo_title", "INTEL TECHNOLOGY DEMONSTRATION   /   PRESS ESC TO EXIT",
                   -a + .08, .925, .044, MINT, True)
        self._panel(-.90, .50, 1.80, 1.20, (.010, .030, .036, .97))
        self._panel(-.90, .50, .014, 1.20, GOLD)
        self._text("demo_head", title, -.85, .39, .048, GOLD, True)
        self._text("demo_body", body, -.85, .24, .038, WHITE)
        # Real measured evidence for the current step.
        if self.telemetry and self.demo_step in (2, 3, 4, 5, 6):
            tele = self.telemetry
            forecast = self.result["paired"]["forecast"] if self.result else None
            evidence = (f"{tele['device']}   {tele['full_name']}\n"
                        f"Warm median {tele['median_ms']:.2f} ms   P95 {tele['p95_ms']:.2f} ms\n"
                        f"Compile {tele['compile_ms']:.1f} ms   Cold {tele['cold_ms']:.2f} ms")
            if forecast:
                evidence += f"\nLand-cell MAE vs solver {1000*forecast['mae_m']:.2f} mm"
            self._text("demo_evidence", evidence, -.85, -.02, .030, DIM)
        if self.demo_step == 6 and self.result:
            base = self.result["paired"]["baseline"]
            improved = self.result["paired"]["improved"]
            lake = self.result["lake"]
            self._text("demo_outcome",
                       f"Peak depth {100*base['peak_m']:.1f} -> {100*improved['peak_m']:.1f} cm\n"
                       f"Area >= 15 cm {exposure(base['depth'], lake)} -> "
                       f"{exposure(improved['depth'], lake)} cells\n"
                       f"Sandbox spend {self.spent} of {self.budget} credits",
                       -.85, -.20, .030, MINT)
        if self.job:
            self._text("demo_wait", "Running real inference...", -.85, -.60, .030, GOLD)
        self._text("demo_skip", "N   Next      ESC   Exit demonstration",
                   -.85, -.74, .028, DIM)
        # Live field during the result steps.
        view = self._view_field()
        if view is not None and self.demo_step >= 3:
            map_w = .34
            map_h = map_w * (124.0 / 44.0)
            texture = self._texture(view["key"], view["depth"], view["lake"])
            self.heat_image = OnscreenImage(image=texture, parent=self.ui.root,
                                            pos=(.62, 0, -.10), scale=(map_w / 2, 1, map_h / 2))
            self.heat_image.setTransparency(TransparencyAttrib.MAlpha)
            self.heat_image.setBin("fixed", 2)
            self._text("demo_map", view["label"], .48, -.40 + map_h / 2 + .02, .026, DIM)

    def _advance_demo(self, dt):
        steps = self.demo_steps()
        self.demo_clock += dt
        step = self.demo_step
        if step == 2 and not self.job and self.result is None:
            self.run_analysis()
        if step == 5 and not self.job and "drain" not in self.funded:
            self.funded = ["drain"]
            self.stale = True
            self.run_analysis()
        if self.job:
            return
        duration = 12.0 if step == 2 else 8.0
        if self.demo_clock < duration:
            return
        self.demo_step += 1
        self.demo_clock = 0.0
        if self.demo_step >= len(steps):
            self.demo = None
            self.draw()
            return
        self._demo_draw()

    # ---------------------------------------------------------------- keys
    def key(self, name):
        if self.demo is not None:
            if name in ("n", "enter", "space"):
                self.demo_clock = 99.0
                self._advance_demo(0.0)
            elif name == "escape":
                self.stop_demo()
            return True
        if name in ("1", "2", "3"):
            self.set_storm(int(name) - 1)
        elif name in ("7", "8", "9"):
            self.toggle_intervention(KEYS[int(name) - 7])
        elif name == "4":
            self.cycle_device()
        elif name in ("r", "5"):
            if self.stale or not self.result:
                self.stale = True
                self.run_analysis()
            else:
                self.run_analysis()
        elif name == "b":
            self.view_improved = not self.view_improved
            self.replay_frame = -1
            self.notice = "Showing the " + ("funded" if self.view_improved else "original") + " district."
            self.draw()
        elif name == "6":
            self.panel = "lab" if self.panel == "model" else "model"
            self.draw()
        elif name == "l":
            if self.result:
                self.replay = not self.replay
                self.replay_clock = 0.0
                self.replay_frame = -1
                self.notice = "Storm replay " + ("running." if self.replay else "stopped.")
                self.draw()
        elif name == "0":
            self.reset_sandbox()
        elif name == "j":
            self.start_demo()
        elif name == "i":
            self.panel = "lab" if self.panel == "model" else "model"
            self.draw()
        elif name == "escape":
            self.leave()
        elif name in ("arrow_left", "arrow_right", "arrow_up", "arrow_down"):
            row, col = self.cursor
            if name == "arrow_left":
                col -= 1
            elif name == "arrow_right":
                col += 1
            elif name == "arrow_up":
                row += 1
            else:
                row -= 1
            self.cursor = (max(0, min(14, row)), max(0, min(14, col)))
            self.draw()
        elif name == "v":
            self.view_improved = not self.view_improved
            self.replay_frame = -1
            self.draw()
        return True
