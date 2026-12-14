# Submission compliance

## Status of the official guide

The brief refers to `docs/GFG_2026.pdf`. **That file is not in the workspace and
no copy exists anywhere under the project folder.** The directory holds no PDF
at all. So the detailed rules of the guide are unknown, and this page separates
what is verified from what is assumed.

What is known from the owner:

- Deadline: **15 December 2026, 12:00 IST**.
- The guide asks for a deployed live game link, and it does not say whether a
  native downloadable Windows game counts as that link.

## What the bundle contains

| Guide expectation | Project answer | State |
| --- | --- | --- |
| Playable build | `release/FINAL/INTEL-Engineered-BENGALURU-Windows.zip`, 274 MiB, Windows x64 | Ready |
| Integrity | SHA-256 `79ea0c72…63c4f26a8` plus a sidecar file | Verified |
| Source code | This repository | Ready, not yet pushed |
| Project website | `website/`, static, no tracking | Ready, not yet published |
| Gameplay video | `FINAL_GAMEPLAY.mp4`, 2:01, 1280 × 720, 30 fps, stereo | Ready |
| Technology video | `INTEL_TECH_DEMO.mp4`, 1:19, 1280 × 720, 30 fps, stereo | Ready |
| Screenshots | 12 images at 1600 × 900 | Ready |
| Measured results | Science, demo, audio and performance reports | Ready |
| Live game link | Native Windows build, not a web build | **Unclear** |

## The live link question

The release is a compiled Python and Panda3D application with an Intel OpenGL
renderer and a bundled OpenVINO runtime. It does not run in a browser, and this
project did not build or test a browser version. No browser version will be
claimed.

The honest options, in order of risk:

1. **Submit the site URL plus the Windows download.** The site is a live link.
   It is not the game. State clearly in the submission form that the game is a
   Windows download and that the site hosts the demonstration, the videos and
   the download.
2. **Ask the organisers** whether a native Windows build satisfies the live game
   link requirement. This is the only reliable answer, and there is still time
   before 15 December 12:00 IST.
3. **Cloud Windows host.** A Windows virtual machine with Intel graphics is not
   available cheaply or reliably; software OpenGL would fail the Intel adapter
   check that the build enforces. Do not promise this.

## What must not be claimed

- Do not claim browser execution.
- Do not claim guide compliance beyond the items marked ready above.
- Do not claim validation against observed Bengaluru flooding.
- Do not claim an iGPU speedup; measured iGPU inference is slower than the CPU
  on this machine.

## Submission form draft

> **Project.** INTEL Engineered BENGALURU — a third-person engineering game set
> in a Bengaluru-inspired district. Players inspect three flood sites, fund two
> works from a fixed budget, and compare the original and funded districts in
> the same storm. All flood numbers come from a numerical solver and an
> OpenVINO surrogate that runs locally on Intel hardware.
>
> **Platform.** Windows 10/11 x64, native build, offline, Intel integrated
> graphics. Download: <release URL>, SHA-256 in the release notes.
>
> **Live link.** <site URL> — project site with the 2-minute gameplay video, the
> Intel technology demonstration, screenshots, measured results and the
> download. The game itself is the Windows build; there is no browser version.
>
> **Videos.** Gameplay: <url>. Technology: <url>.
>
> **Source.** <repository URL>.
>
> **Honesty note.** The model was trained on synthetic scenarios and is not
> validated against observed flooding. The district is fictional.

## Remaining work before the deadline

1. Owner approves the licence and the repository name.
2. Owner authorises the push and the release upload.
3. Owner confirms the final submission answers, or asks the organisers about the
   live link.
