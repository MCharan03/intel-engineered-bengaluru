# Rendering architecture

At environment inspection, Panda3D 1.10.16 and its Windows OpenGL backend were available locally. Godot, Unity and Unreal editors were absent from the PATH and standard locations examined. A visible Panda window reported Intel(R) RaptorLake-S Mobile Graphics Controller. This was a time-boxed availability and device test. It does not establish relative frame rates across engines.

Panda3D supplies the native Windows window, scene graph, materials, animation and camera. A single local application shares data with NumPy and OpenVINO, avoiding transport delays and separate backend processes. Resolution presets request 1280 × 720, 1600 × 900 and 1920 × 1080.

The depth mesh triangulates neighbouring model sample centres and clips its outer polygons at 4 mm depth. The surface follows the game ground height plus local depth. A subtle graphical offset reduces z-fighting. The fragment shader draws ripples and an approximate sky response. Optical ripples do not alter the numeric depths. Short storm playback advances through stored solver states. Only the visual layer interpolates between sample centres. The lake itself is scenery.

The Windows launcher requests power-saving graphics per executable. The application also rejects a non-Intel active rendering adapter. No system graphics device is disabled.
