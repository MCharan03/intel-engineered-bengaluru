"""Operation Monsoon animated storm opening (35 s, skippable).

Timeline drives real in-engine state: ``app.storm`` (wetness 0..1) feeds
world lighting/fog and the rain rig; camera shots move through the shipped
district; thunder plays when the storm peaks (suppressed when reduced-flash
is on). The final beat hands control to gameplay.
"""
import math

OPENING_SECONDS = 35.0

# (end_time, camera_from, camera_to, look_at, caption)
SHOTS = (
    (5.0, (4, -36, 2.0), (5, -24, 2.1), (3, -8, 1.2),
     "06:10  /  KERE MARKET — a normal Bengaluru morning"),
    (10.0, (5, -26, 2.1), (3, -10, 3.4), (1, 22, 2.0),
     "Clouds darken over Lake Road. Wind rises."),
    (18.0, (3, -12, 3.2), (4, 2, 5.0), (6, -3, .8),
     "The monsoon breaks — heavy rain, lightning, streets flooding."),
    (25.0, (4, -6, 2.0), (6, 6, 1.7), (-6, 22, .8),
     "Blocked drains. Stopped traffic. Residents run for shelter."),
    (35.0, (5, -28, 2.4), (6.8, -31, 1.9), (7, -32, 1.2),
     "NADI  /  Engineer Kavya Rao, you are assigned to restore this district."),
)


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def storm_at(t):
    """Wetness 0..1 across the opening timeline (progressive, not a swap)."""
    if t < 5.0:
        return 0.0
    if t < 10.0:
        return 0.35 * (t - 5.0) / 5.0
    if t < 18.0:
        return 0.35 + 0.55 * (t - 10.0) / 8.0
    if t < 25.0:
        return 0.90
    return 0.90 - 0.06 * (t - 25.0) / 10.0


def opening_camera(g):
    """Animate one frame of the storm opening; returns True when done."""
    t = max(0.0, float(g.scene_time))
    if t >= OPENING_SECONDS:
        return True
    bounds = [0.0] + [s[0] for s in SHOTS]
    shot = next(i for i in range(len(SHOTS)) if t < bounds[i + 1])
    start = bounds[shot]
    end, a, b, aim, caption = SHOTS[shot]
    f = _smooth((t - start) / max(.1, end - start))
    g.camera.setPos(*(x + (y - x) * f for x, y in zip(a, b)))
    g.camera.lookAt(*aim)
    g.storm = storm_at(t)
    if g.shot != shot:
        g.shot = shot
        g.ui.change("radio", caption)
        if shot == 2 and not getattr(g, "reduced_flash", False):
            thunder = getattr(g, "fx", {}).get("thunder")
            if thunder is not None:
                try:
                    thunder.setVolume(getattr(g, "volume", .65) * .7)
                    thunder.play()
                except Exception:
                    pass
        if shot == 4:
            g.ui.change("title", "INTEL Engineered BENGALURU")
            g.ui.change("tag", "Operation Monsoon — Campaign Edition")
    return False


def mission_intro_camera(g, mission):
    """Skippable 15 s establishing sequence inside the mission's own district.

    Each mission carries its own shot list (``MissionDef.cinema``), so the
    camera flies through the residential lanes or the underpass instead of a
    generic offset over one street. HUD is hidden by ``Game.visibility``.
    """
    t = max(0.0, float(g.scene_time))
    shots = tuple(getattr(mission, "cinema", ()) or ())
    if not shots:
        if t >= 15.0:
            return True
        frac = t / 15.0
        f = _smooth(frac)
        x, y = mission.spawn
        g.camera.setPos(x - 1.5 + 3.0 * f, y - 6.0 + 3.0 * f, 2.2 - .3 * f)
        g.camera.lookAt(x, y + 6, 1.0)
        g.storm = mission.storm
        if g.shot != 0:
            g.shot = 0
            lines = mission.intro_lines
            speaker, line, _dur = lines[int(frac * len(lines))] if lines else ("NADI", mission.subtitle, 5)
            g.play_intro_line(speaker, line)
        return False
    total = shots[-1][0]
    if t >= total:
        return True
    bounds = [0.0] + [s[0] for s in shots]
    shot = next(i for i in range(len(shots)) if t < bounds[i + 1])
    start = bounds[shot]
    end, a, b, aim, caption = shots[shot]
    f = _smooth((t - start) / max(.1, end - start))
    g.camera.setPos(*(x + (y - x) * f for x, y in zip(a, b)))
    g.camera.lookAt(*aim)
    g.storm = mission.storm
    if g.shot != shot:
        g.shot = shot
        g.play_intro_line("NADI", caption)
    return False
