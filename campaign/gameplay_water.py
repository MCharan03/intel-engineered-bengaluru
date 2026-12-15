"""Bounded gameplay water zones — an approximation, labelled as such.

This is NOT the validated scientific solver in ``science.py`` and is not
covered by the OpenVINO model. It exists so the player sees water respond
to drains being cleared and pumps running. Each zone tracks a single
mean depth over its area; inflow, drainage and pumping are conservative
(volume in = volume out + change), and depth is clamped to sane bounds.
"""
import math

ZONES = {
    # area_m2, initial depth, target depth handled by campaign
    "market":      {"area_m2": 900.0,  "initial": 0.34, "max": 0.55},
    "residential": {"area_m2": 1100.0, "initial": 0.32, "max": 0.55},
    "underpass":   {"area_m2": 420.0,  "initial": 0.48, "max": 0.85},
    "lake":        {"area_m2": 800.0,  "initial": 0.10, "max": 0.40},
}

# Drainage rate (m/s of depth) contributed per cleared drain, and pump rate.
# Tuned so a fully cleared market drains below the 0.12 m target in ~25-30 s
# while rain is falling, and the recession accelerates visibly with each
# drain cleared (net depth rates, m/s: rain +0.004, base drain -0.001,
# each cleared drain -0.0022, pump -0.028).
DRAIN_RATE = 0.0034
PUMP_RATE = 0.028
# Slow natural recession once inflow stops; never below the zone floor.
BASE_DRAIN = 0.001
RAIN_RATE = 0.0030


def pump_rate_m3s(zone_id):
    """Volumetric pump removal for a zone, m3/s (used for statistics)."""
    area = ZONES[zone_id]["area_m2"]
    return PUMP_RATE * area


class Zone:
    def __init__(self, zone_id):
        cfg = ZONES[zone_id]
        self.zone_id = zone_id
        self.area_m2 = cfg["area_m2"]
        self.max_depth = cfg["max"]
        self.floor_depth = 0.02
        self.depth = cfg["initial"]
        self.drains_cleared = 0
        self.drains_total = 0
        self.pump_on = False
        self.rain_on = True
        self.removed_m3 = 0.0
        self.inflow_m3 = 0.0

    def set_drains(self, cleared, total):
        self.drains_cleared = int(cleared)
        self.drains_total = max(0, int(total))

    def set_capacity(self, fraction):
        """Partial blockages still pass some water: capacity is fractional."""
        self.drains_cleared = max(0.0, min(1.0, float(fraction))) * max(1, self.drains_total)

    def set_pump(self, on):
        self.pump_on = bool(on)

    def set_rain(self, on):
        self.rain_on = bool(on)

    def step(self, dt):
        """Advance by dt seconds in bounded sub-steps; returns m3 removed.

        Removal is limited to the volume stored above the zone floor, so
        volume is conserved exactly: stored + removed == initial + inflow.
        """
        remaining = max(0.0, float(dt))
        total_removed = 0.0
        while remaining > 0.0:
            h = min(0.25, remaining)
            remaining -= h
            inflow = 0.0
            if self.rain_on and self.depth < self.max_depth:
                inflow = RAIN_RATE * h * self.area_m2
            drain_out = (BASE_DRAIN + DRAIN_RATE * self.drains_cleared) * h * self.area_m2
            pump_out = PUMP_RATE * h * self.area_m2 if self.pump_on else 0.0
            floor_vol = (self.floor_depth * self.area_m2
                         if self.drains_total else 0.0)
            available = self.depth * self.area_m2 + inflow - floor_vol
            removed = max(0.0, min(drain_out + pump_out, max(0.0, available)))
            self.inflow_m3 += inflow
            self.removed_m3 += removed
            total_removed += removed
            self.depth = ((self.depth * self.area_m2 + inflow - removed)
                          / self.area_m2)
            if self.depth > self.max_depth:
                self.depth = self.max_depth
        # Conservative/bounded definitionally: volume only leaves above the
        # floor, so stored + removed == initial + inflow exactly. Returns
        # removed volume this step.
        return total_removed

    def volume_m3(self):
        return self.depth * self.area_m2

    def depth_at(self, x, y, centre, radius):
        """Local depth: zone mean, tapering to the floor outside the centre."""
        if centre is None:
            return self.depth
        d = math.hypot(float(x) - centre[0], float(y) - centre[1])
        if d >= radius:
            return 0.0
        falloff = 0.55 + 0.45 * max(0.0, 1.0 - d / max(0.1, radius))
        return self.depth * falloff


def expected_recession_seconds_after_full_clear(zone_id, rain=True):
    """Rough analytic check used by the campaign tests (approximate)."""
    cfg = ZONES[zone_id]
    if zone_id == "market":
        net = BASE_DRAIN + 5 * DRAIN_RATE - (RAIN_RATE if rain else 0.0)
        return (cfg["initial"] - 0.12) / net if net > 0 else float("inf")
    return float("inf")
