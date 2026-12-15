# NADI inference architecture

NADI runs the expanded flood CNN locally. A field scan uses the selected site's row and column to show its simulated depth and the CNN's estimate for the funded district. The budget screen uses the same cell in a second scenario with the proposed intervention. This lets a player inspect the predicted site depth before spending any credits.

## From site inspection to forecast

1. The runtime snapshots the player's funded interventions, proposed works and storm total. A single background worker processes the request while the simulation clock, character and renderer continue.
2. The numerical model receives a dry, representative district with 225 cells. It calculates twelve depth fields across three hours for the original district and the funded district under identical forcing. The game also runs a candidate scenario for the current proposal.
3. The feature encoder prepares a contiguous float32 tensor of shape 1 Ã— 12 Ã— 15 Ã— 15. It encodes elevation / 10, drain capacity / 100, blockage, three intervention indicators, lake, residential and road flags, rainfall / 1000, permeability, and initial depth / 0.1. All gameplay storms start dry. The encoder rejects nonfinite or out-of-range features.
4. OpenVINO compiles the expanded FCN once per device and creates a request per prediction. The game requests four CPU threads and FP32 compute. The graph stores compressed FP16 weights, converts them to FP32 and uses FP32 input and output tensors. The output tensor contains the final depth estimate in metres for every cell. The UI checks the worker's completion each frame and only consumes the current request.
5. A proposed project changes the district's physical parameters. Funding persists the choice in the story save. NADI recomputes the pair and the next candidate. Deferral advances the story with the same physical state and unspent credit balance.

The trained network has 77,409 parameters. It estimates the final field only. Site dialogue and mission prompts are authored text. The numerical solver drives water surfaces and area measurements. The surrogate supplies a point estimate and no statistical confidence interval.

## Verified site readouts

At a synthetic 180 mm event total, these are the final depths at the selected field contact when independently funding each intervention from the original district. Earlier interventions may change subsequent readouts.

| Site | Original simulator | Funded simulator | Funded CPU CNN |
| --- | ---: | ---: | ---: |
| Market inlet | 27.11 cm | 26.66 cm | 26.26 cm |
| Bus crossing | 24.04 cm | 22.07 cm | 22.20 cm |
| Lake garden | 14.52 cm | 13.28 cm | 12.04 cm |

The game's area comparison counts cells with at least 15 cm of simulated water. The solver separately retains its original 45 cm flooding threshold. The 80-credit budget can fund any two proposals. Their individual costs are 35, 40 and 30 credits in story order.

## Hardware and validation

On the Renaissance retest, 60 warm requests per device produced the measurements below. The CPU used four threads and requested FP32. The iGPU used its default inference precision. The timed interval includes execution and output retrieval. The test ran independently of the visible game.

| Intel inference device | Original median | Retest median | Retest p95 |
| --- | ---: | ---: | ---: |
| Core i7-13650HX CPU | 0.323 ms | 0.436 ms | 0.731 ms |
| RaptorLake-S Mobile Graphics Controller (GPU.0) | 1.037 ms | 1.809 ms | 3.474 ms |

CPU had the lower median on both runs. The game uses the CPU worker so graphics retain the iGPU. Device comparisons do not measure concurrent rendering contention. OpenVINO reported version 2026.5.0. Reproduce the benchmark on both devices with `runtime\python.exe -B verify_science.py --out evidence/renaissance/science-validation.json`.

Across all 24 combinations of storm total and intervention set, the CPU surrogate's per-scenario land-cell mean absolute difference from the simulator ranged from 5.48 to 6.63 mm. The largest observed CPU–iGPU output difference for the 180 mm reference district was 3.17 mm. These comparisons use synthetic targets. Real-world accuracy remains unmeasured. The uniform basin, dry boundary, lake outlets, all paired scenarios and 1,000 closed-grid conservation trials passed against the original artifact fingerprints. [Model and validation protocol](SCIENCE.md) · [Original evidence](../evidence/science-validation.json) · [Renaissance retest](../evidence/renaissance/science-validation.json).

## Artifact provenance

The supplied Intel Safe Bengaluru project's scientific artifacts were reused at the project owner's direction. Its README identifies project code as provided for the hackathon submission. Its DATA_PROVENANCE document identifies the bundled model family as trained in that project on synthetic labels, and includes model files in its submission package. Those documents specify no general public redistribution license for the project's code or weights.

| Bundled artifact | Source-relative path | Treatment |
| --- | --- | --- |
| scientific/flood_engine.py | simulation/flood_engine.py | Byte-identical scientific engine |
| scientific/models/expanded_fp32.xml | models/expanded/expanded_fp32.xml | Byte-identical OpenVINO graph |
| scientific/models/expanded_fp32.bin | models/expanded/expanded_fp32.bin | Byte-identical network constants |

The original training summary identifies the baseline fully convolutional architecture and 70,000 training rows. Its evaluation report records 12.54 mm land-cell MAE on 15,000 held-out simulated scenarios. These figures describe the earlier project's training and evaluation. The new runtime's district-specific measurements appear above. The deployed bundle uses original game geometry, synthetic rainfall and model weights. Observational rainfall and third-party geographic layers from the earlier project are excluded.

