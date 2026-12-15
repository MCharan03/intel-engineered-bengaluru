# Quick start

## Launch

1. Extract the whole `INTEL-Engineered-BENGALURU-Windows.zip`.
2. Keep the folder together. Do not run from inside the archive.
3. Double-click **INTEL Engineered BENGALURU.exe**, or run **Launch.cmd**.

No Python install, no model download and no network connection are needed.

The launcher sets the Windows power-saving GPU preference for the bundled
interpreter. The game checks the OpenGL driver renderer at start-up and stops
with a message if the active adapter is not Intel. If that happens, open
Windows Settings, System, Display, Graphics, add `runtime\python.exe` and choose
Power saving.

## Controls

| Key | Action |
| --- | --- |
| W A S D | Walk |
| Mouse | Orbit the camera |
| Shift / Space | Sprint / jump |
| Mouse wheel / Q | Zoom / switch shoulder |
| E | Talk, inspect, review NADI analysis |
| V | Engineering Vision (scan) |
| 1 / 2 | Fund or defer the proposed works |
| M / Tab | District map / Intel Technology Centre |
| B | Compare the original and funded futures |
| Esc / F5 | Pause / save |

## Inside the Intelligence Centre

| Key | Action |
| --- | --- |
| 1 2 3 | Storm total 120 / 180 / 240 mm |
| 7 8 9 | Toggle the three works in the sandbox |
| 4 | Cycle the Intel inference device |
| R | Run the solver pair and one measured OpenVINO inference |
| B | Show the original or the funded district |
| 6 | Model information panel |
| L | Storm replay |
| 0 | Reset the sandbox |
| J | Judge technology demonstration |
| Arrows | Inspect a grid cell |
| Esc | Back to the field |

## System requirements

- Windows 10 or 11, x64.
- Intel processor and Intel integrated graphics with an OpenGL driver.
- About 2 GB of free disk space and 1 GB of RAM.
- Speakers or headphones for the bundled audio.

## If something goes wrong

- Save data lives in `%LOCALAPPDATA%\EngineeredBengaluru`. Delete that folder to
  reset progress.
- `docs/final/KNOWN_LIMITATIONS.md` lists what the build does not do.
