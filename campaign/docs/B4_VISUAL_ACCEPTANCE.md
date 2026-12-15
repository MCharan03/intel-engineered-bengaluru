# B4 Visual Acceptance

| Gate | Result | Evidence and limits |
|---|---|---|
| A. Responsive protagonist movement | Pass, with a clip limit | Live walk and sprint inputs moved the rigged protagonist and selected the walk cycle at movement speed. The source rig has no dedicated run cycle; sprint accelerates walk. |
| B. Camera clipping | Partial pass | Smooth follow, orbit, zoom, shoulder selection and tree/vehicle obstruction checks are present. The new replay conversation frame is clear. The candidate has not been reviewed across every arbitrary exploration angle. |
| C. Acceptable primary characters | Pass | Three contacts and player use licensed rigged character GLBs, loaded and animated through Panda3D `Actor`. Models are stylized low-poly; export logs mention unused legacy finger channels. |
| D. Clear objectives | Pass | Objective, marker/distance and contextual interaction prompt remain visible through the mission replay. |
| E. Visible engineering activities | Partial pass | Temporary site props and work animations were captured for drainage, crossing and garden work. Props and construction animation are simple low-poly assets; crossing frame shows the worker from behind. |
| F. Funded changes persist | Pass for modeled state | Two affordable funding plans produced distinct funded scopes. The paired future uses the chosen solver interventions; garden landscaping is explicitly illustrative. |
| G. Scientific outputs unchanged | Pass | 24 paired scenarios and 1,000 conservation trials passed with unchanged scientific source hashes documented in `evidence/bengaluru/b4/science-validation.json`. |
| H. Intel renderer and frame pacing | Partial | Visible replays and the performance harness verified the Intel adapter and exceeded 60 FPS average. The measured 1% low remains below 60 FPS; see `B4_PERFORMANCE_REPORT.md`. |
| I. Clean extraction launch | Pass | The 4,001-entry candidate passed ZIP CRC and SHA-256 checks; a fresh extraction launched on Intel and completed all 16 replay events with exit code 0. See `B4_TEST_REPORT.md`. |
| J. Three missions completable | Pass for exercised routes | Both full visible replays visited all three sites and reached the ending. Separate runs tested drainage/garden funding and crossing/garden funding. |

The visual captures are in `evidence/bengaluru/b4/`. This report distinguishes measured scene changes from illustrative scenery and does not imply field validation.
