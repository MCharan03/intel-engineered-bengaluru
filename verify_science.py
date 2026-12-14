"""Reproduce scientific invariants and device measurements using the shipped runtime."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import openvino as ov

from science import SITES, build_grid, cell_at, compare, forecast, model, simulate
from scientific.flood_engine import _move_water

ROOT = Path(__file__).resolve().parent
SOURCE_HASHES = {
    "scientific/flood_engine.py":"44c63ad106996fc8a5a7cf8ac4ad0de60414dabecc2ad44c8401249760328699",
    "scientific/models/expanded_fp32.xml":"bf80914e53673ba9c4663a112259bd64de4979318d74e57218d8d84be79595f4",
    "scientific/models/expanded_fp32.bin":"891c7dada3418c3eb22b39efd8b0a48e434abe1fe2a120f206fd04639ede5bd3",
}


def main(out=None):
    for name, expected in SOURCE_HASHES.items():
        assert sha256((ROOT/name).read_bytes()).hexdigest() == expected
    rng = np.random.default_rng(42)
    lakes = np.zeros((15,15),dtype=bool).tolist()
    residual = 0.
    for _ in range(1000):
        depths = rng.uniform(0,1.5,(15,15))
        terrain = rng.uniform(0,5,(15,15))
        updated = np.array(_move_water(depths.tolist(),terrain.tolist(),lakes))
        assert np.min(updated)>=0
        residual = max(residual,abs(updated.sum()-depths.sum()))
    assert residual<1e-9
    # Uniform surface leads to zero transfers. A 50% permeable tile loses
    # 17.5% of incoming rain and 0.018 m to drainage over the three hours.
    flat = [[dict(tile_type="road",elevation=0.,drainage_capacity=100.,
                  surface_permeability=.5) for _ in range(15)] for _ in range(15)]
    assert np.allclose(simulate(flat,200)["depth"],.2*(1-.5*.35)-.018)
    grid = build_grid()
    lake_mask = np.array([[t["tile_type"]=="lake" for t in row] for row in grid])
    assert not np.any(simulate(grid,0)["depth"])
    times, errors = [], []
    changes = []
    for rain in (120,180,240):
        base = simulate(grid,rain)["depth"]
        for count in range(4):
            for actions in combinations(SITES,count):
                paired = compare(actions,rain)
                assert paired["baseline"]["depth"]==base
                frames=np.asarray(paired["improved"]["frames"])
                assert frames.shape==(12,15,15) and np.isfinite(frames).all()
                assert frames.min()>=0 and not np.any(frames[:,lake_mask])
                assert np.all(frames[-1]==paired["improved"]["depth"])
                times.append(paired["simulation_ms"])
                errors.append(paired["forecast"]["mae_m"])
                if len(actions)==1 and rain==180:
                    r,c=cell_at(*SITES[actions[0]])
                    changes.append(dict(site=actions[0], baseline_m=base[r][c],
                                        improved_m=float(frames[-1,r,c])))
    inventory = ov.Core()
    devices = []
    reference = simulate(grid,180)["depth"]
    predictions = {}
    for dev in inventory.available_devices:
        name = inventory.get_property(dev,"FULL_DEVICE_NAME")
        if "intel" not in name.lower() or not(dev=="CPU" or "igpu" in name.lower()):
            continue
        tick=perf_counter()
        model(dev)
        first = forecast(grid,180,reference,dev)
        warmup_ms=(perf_counter()-tick)*1000
        measurements=[forecast(grid,180,reference,dev)["latency_ms"] for _ in range(60)]
        predictions[dev]=np.asarray(first["depth"])
        devices.append(dict(id=dev,full_name=name, samples=len(measurements),
            median_ms=float(np.median(measurements)), p95_ms=float(np.percentile(measurements,95)),
            max_ms=max(measurements),land_mae_m=first["mae_m"],
            first_call_in_measurement_loop_ms=warmup_ms))
    cross_device={d:float(np.abs(a-predictions["CPU"]).max()) for d,a in predictions.items() if d!="CPU"}
    report=dict(openvino=ov.__version__,source_sha256=SOURCE_HASHES,
        closed_grid_trials=1000,largest_conservation_residual_m_cells=residual,
        analytical_flat_basin="passed",dry_boundary="passed",lake_outlets="passed",
        paired_scenarios=len(times),simulation_median_ms=float(np.median(times)),
        simulation_p95_ms=float(np.percentile(times,95)),local_interventions=changes,
        scenario_land_mae_m_range=[min(errors),max(errors)],inference=devices,
        max_abs_difference_vs_cpu_m=cross_device)
    out=Path(out) if out else ROOT/"evidence/science-validation.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    main(parser.parse_args().out)
