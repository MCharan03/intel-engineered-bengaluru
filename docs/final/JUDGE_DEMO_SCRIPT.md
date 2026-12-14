# Judge demonstration script

## Two ways in

1. From the field: press **Tab** to open the Intel Technology Centre, then **J**.
2. The demonstration can be skipped with **N** and left at any time with **Esc**.

It runs for about 70 seconds and executes real inference; nothing is animated or
pre-recorded.

## Sequence

| Step | What the judge sees | What is real |
| --- | --- | --- |
| 1 / 8 The problem | The district, one three-hour storm | The game world |
| 2 / 8 Rendering hardware | Adapter and processor names | Read from the running process |
| 3 / 8 Live inference | "Running the model" then measured timings | An OpenVINO run on the selected Intel device |
| 4 / 8 Predicted field | 15 x 15 depth heat map with a legend | Model output for this storm |
| 5 / 8 Solver comparison | Land-cell MAE in millimetres | Solver run of the same storm |
| 6 / 8 Intervention | Clearing the inlet funded in the sandbox | The existing parameters and cost |
| 7 / 8 Measured outcome | Peak depth and flooded cells before and after | Paired solver result |
| 8 / 8 Limitations | Synthetic training, no Bengaluru validation | Authoritative statement |

## Talking points after the demonstration

- Press **R** in the laboratory to re-run inference and show the warm latency
  change from the cold call.
- Press **4** to move inference from the Intel CPU to the Intel integrated GPU
  and show that the measured latency is not automatically better.
- Press **6** for the model-information panel: data origin, architecture,
  inputs, output, precision, validation and limits.
- Press **B** to switch the heat map between the original and the funded
  district for the same storm.

## What not to claim

Do not describe the district as a digital twin of Bengaluru, and do not quote
the model as a real flood forecast. The build states the same limitation on
screen.
