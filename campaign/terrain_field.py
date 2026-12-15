"""Ground elevations and indexing for the representative 44 by 124 metre district."""
from math import exp, floor

NX = NY = 15
X0, Y0 = -22.0, -42.0
DX, DY = 44.0 / NX, 124.0 / NY


def terrain_z(x: float, y: float) -> float:
    inlet = exp(-((x - 6) / 4.5) ** 2 - ((y + 3) / 8.0) ** 2)
    crossing = exp(-((x + 6) / 5.0) ** 2 - ((y - 22) / 9.0) ** 2)
    return -0.003 * y - 0.16 * inlet - 0.12 * crossing


def cell_at(x: float, y: float) -> tuple[int, int]:
    return (min(14, max(0, floor((y-Y0)/DY))),
            min(14, max(0, floor((x-X0)/DX))))


def centre(row: int, col: int) -> tuple[float, float]:
    return X0 + DX * (col + 0.5), Y0 + DY * (row + 0.5)
