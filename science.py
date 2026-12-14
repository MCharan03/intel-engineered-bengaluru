"""Paired district simulations and the trained expanded flood surrogate."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from time import perf_counter
from math import isfinite

import numpy as np

from scientific.flood_engine import run_flood_simulation, FLOOD_THRESHOLD_M
from terrain_field import DX, DY, cell_at, centre, terrain_z

MODEL = Path(__file__).resolve().parent / "scientific/models/expanded_fp32.xml"
SITES = {"drain": (6, -3), "road": (-6, 22), "garden": (7, 52)}
# This second, lower threshold is for neighbourhood waterlogging comparisons.
WATERLOGGED_M = 0.15


def build_grid(actions=()):
    actions = frozenset(actions)
    if actions.difference(SITES):
        raise ValueError("Unknown district intervention")
    grid = []
    for row in range(15):
        tiles = []
        for col in range(15):
            x, y = centre(row, col)
            lake = x > 10 and 39 < y < 76
            kind = "lake" if lake else "road" if abs(x) < 8 else "house"
            capacity, blockage = (40., .65) if kind == "road" else (28., .28)
            perm = .08 if kind == "road" else .32
            iv = None
            for key, (sx, sy) in SITES.items():
                if lake or abs(x-sx) > 3.5 or abs(y-sy) > 9:
                    continue
                if key == "garden":
                    kind, perm = "empty", .45
                if key in actions:
                    if key == "drain":
                        capacity, blockage = min(100., capacity+20), 0.
                        iv = "clean_drain"
                    elif key == "garden":
                        capacity, perm = min(100., capacity+15), min(1., perm+.4)
                        iv = "retention_pond"
                    else:
                        perm, capacity = .60, min(100., capacity+15)
            tiles.append(dict(tile_type=kind, elevation=terrain_z(x,y)+4,
                              drainage_capacity=capacity, drainage_blockage=blockage,
                              surface_permeability=perm, intervention=iv))
        grid.append(tiles)
    return grid


def encode(grid, rain_mm):
    """Expanded surrogate's original twelve feature channels, batch size one."""
    inputs = np.empty((1,12,15,15), dtype=np.float32)
    for r,row in enumerate(grid):
        for c,t in enumerate(row):
            iv, kind = t["intervention"], t["tile_type"]
            inputs[0,:,r,c] = (t["elevation"]/10, t["drainage_capacity"]/100,
                t["drainage_blockage"], iv=="retention_pond", iv=="raise_road",
                iv=="relocate_residents", kind=="lake", kind=="house", kind=="road",
                rain_mm/1000, t["surface_permeability"], 0.)
    if not np.isfinite(inputs).all() or inputs.min()<0 or inputs.max()>1:
        raise ValueError("Model input outside its training contract")
    return inputs


@lru_cache(maxsize=1)
def inference_devices() -> dict[str, str]:
    """Detected Intel CPU and integrated GPU execution device IDs and full names."""
    import openvino as ov
    core = ov.Core()
    supported = {}
    for device in core.available_devices:
        name = str(core.get_property(device, "FULL_DEVICE_NAME"))
        if "intel" in name.lower() and (device=="CPU" or "igpu" in name.lower()):
            supported[device] = name
    return supported


@lru_cache(maxsize=2)
def model(device):
    import openvino as ov
    core = ov.Core()
    supported = inference_devices()
    if device not in supported:
        raise ValueError(f"Unavailable Intel CPU/iGPU device: {device}")
    name = supported[device]
    props = {"PERFORMANCE_HINT":"LATENCY"}
    if device == "CPU":
        props.update(INFERENCE_NUM_THREADS=4, INFERENCE_PRECISION_HINT="f32")
    compiled = core.compile_model(str(MODEL), device, props)
    return compiled, name


def forecast(grid, rain_mm, reference, device="CPU"):
    compiled,name = model(device)
    inputs = encode(grid,rain_mm)
    request = compiled.create_infer_request()
    t = perf_counter()
    result = request.infer({0:inputs})
    latency = (perf_counter()-t)*1000
    depth = result[compiled.output(0)][0,0].copy()
    if depth.shape != (15,15) or not np.isfinite(depth).all() or depth.min()<0:
        raise RuntimeError("Invalid expanded CNN output")
    land = inputs[0,6] < .5
    return dict(depth=depth.tolist(), peak_m=float(depth[land].max()),
                device=name, latency_ms=latency,
                mae_m=float(np.abs(depth[land]-np.asarray(reference)[land]).mean()))


def simulate(grid, rain_mm):
    result = run_flood_simulation(grid, rain_mm)
    depth = np.asarray(result["final_depth_grid_m"])
    affected = int((depth>=WATERLOGGED_M).sum())
    return dict(depth=depth.tolist(), frames=result["frames"],
                peak_m=result["summary"]["maximum_land_depth_m"],
                mean_m=result["summary"]["mean_land_depth_m"],
                affected_cells=affected, affected_area_m2=affected*DX*DY,
                affected_threshold_m=WATERLOGGED_M,
                flooded_cells=result["summary"]["flooded_land_tiles"],
                flood_threshold_m=FLOOD_THRESHOLD_M)


def compare(actions=(), rain_mm=180, device="CPU"):
    if not isfinite(rain_mm) or not 0 <= rain_mm <= 1000:
        raise ValueError("Storm total must be in [0, 1000] mm")
    actions = tuple(actions)
    t = perf_counter()
    baseline = simulate(build_grid(), rain_mm)
    grid = build_grid(actions)
    improved = simulate(grid,rain_mm) if actions else baseline
    elapsed = (perf_counter()-t)*1000
    prediction = forecast(grid,rain_mm,improved["depth"],device)
    return dict(baseline=baseline, improved=improved, forecast=prediction,
                rain_mm=rain_mm, simulation_ms=elapsed)


class ScienceWorker(ThreadPoolExecutor):
    def __init__(self):
        super().__init__(max_workers=1, thread_name_prefix="urban-science")

    def submit(self, actions=(), rain_mm=180):
        return super().submit(compare,tuple(actions),rain_mm)
