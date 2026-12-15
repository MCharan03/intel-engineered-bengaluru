"""Grid navigation over the district's authoritative ``World.walkable`` mask.

Typical integration::

    nav = DistrictNavigation(world)
    route = nav.update((player.x, player.y), objective_xy)
    # route is a tuple of (world_x, world_y); empty means unreachable.

The grid is sampled once and cached. A* runs only when the objective changes,
the player has moved away from the cached path, or ``invalidate()`` is called.
"""
from __future__ import annotations

from heapq import heappop, heappush
from math import hypot


class DistrictNavigation:
    """A* pedestrian routes that never cross cells rejected by ``world.walkable``."""

    def __init__(self, world, bounds=(-22.0, 36.0, -42.0, 81.0), cell_size=1.0):
        self.world = world
        self.bounds = tuple(map(float, bounds))
        self.cell_size = float(cell_size)
        if self.cell_size <= 0:
            raise ValueError("cell_size must be positive")
        self.width = int((self.bounds[1] - self.bounds[0]) / self.cell_size) + 1
        self.height = int((self.bounds[3] - self.bounds[2]) / self.cell_size) + 1
        self._passable = bytearray(self.width * self.height)
        for row in range(self.height):
            for col in range(self.width):
                x, y = self._world_xy((col, row))
                self._passable[self._index((col, row))] = bool(world.walkable(x, y))
        self._path = ()
        self._goal_key = None
        self._computed = False
        self._last_position = None
        self.recalculations = 0

    def _index(self, cell):
        col, row = cell
        return row * self.width + col

    def _inside(self, cell):
        col, row = cell
        return 0 <= col < self.width and 0 <= row < self.height

    def _world_xy(self, cell):
        col, row = cell
        return (self.bounds[0] + col * self.cell_size,
                self.bounds[2] + row * self.cell_size)

    def world_to_cell(self, x, y):
        """Convert a world coordinate to its nearest cached grid cell."""
        return (round((x - self.bounds[0]) / self.cell_size),
                round((y - self.bounds[2]) / self.cell_size))

    def cell_to_world(self, cell):
        """Convert a cached grid cell to its sampled world coordinate."""
        if not self._inside(cell):
            raise ValueError("cell is outside district bounds")
        return self._world_xy(cell)

    def is_walkable(self, x, y):
        cell = self.world_to_cell(x, y)
        return self._inside(cell) and bool(self._passable[self._index(cell)])

    def _nearest_open(self, cell, radius=12):
        if self._inside(cell) and self._passable[self._index(cell)]:
            return cell
        candidates = []
        for r in range(max(0, cell[1] - radius), min(self.height, cell[1] + radius + 1)):
            for c in range(max(0, cell[0] - radius), min(self.width, cell[0] + radius + 1)):
                p = (c, r)
                if self._passable[self._index(p)]:
                    candidates.append(((c-cell[0])**2 + (r-cell[1])**2, p))
        return min(candidates, default=(None, None))[1]

    def find_path(self, start, goal):
        """Return a tuple of world points from start toward goal; empty if disconnected."""
        start_cell = self._nearest_open(self.world_to_cell(*start))
        goal_cell = self._nearest_open(self.world_to_cell(*goal))
        if start_cell is None or goal_cell is None:
            return ()
        if start_cell == goal_cell:
            return (self._world_xy(start_cell),)
        frontier = []
        heappush(frontier, (0.0, start_cell))
        came_from = {start_cell: None}
        cost = {start_cell: 0.0}
        dirs = ((-1,0,1), (1,0,1), (0,-1,1), (0,1,1),
                (-1,-1,1.41421356237), (1,-1,1.41421356237),
                (-1,1,1.41421356237), (1,1,1.41421356237))
        found = False
        while frontier:
            _, current = heappop(frontier)
            if current == goal_cell:
                found = True
                break
            for dc, dr, step in dirs:
                nxt = (current[0] + dc, current[1] + dr)
                if not self._inside(nxt) or not self._passable[self._index(nxt)]:
                    continue
                # Prevent diagonal shortcuts through building and shoreline corners.
                if dc and dr and (not self.is_cell_open((current[0]+dc, current[1])) or
                                  not self.is_cell_open((current[0], current[1]+dr))):
                    continue
                new_cost = cost[current] + step
                if new_cost >= cost.get(nxt, float("inf")):
                    continue
                cost[nxt] = new_cost
                came_from[nxt] = current
                dx, dy = goal_cell[0]-nxt[0], goal_cell[1]-nxt[1]
                heappush(frontier, (new_cost + hypot(dx, dy), nxt))
        if not found:
            return ()
        cells = []
        cur = goal_cell
        while cur is not None:
            cells.append(cur)
            cur = came_from[cur]
        cells.reverse()
        return tuple(self._world_xy(p) for p in cells)

    def is_cell_open(self, cell):
        return self._inside(cell) and bool(self._passable[self._index(cell)])

    @staticmethod
    def _distance_to_path(point, path):
        if not path:
            return float("inf")
        return min(hypot(point[0] - x, point[1] - y) for x, y in path)

    def invalidate(self):
        """Re-sample walkability after geometry or closures change."""
        for row in range(self.height):
            for col in range(self.width):
                x, y = self._world_xy((col, row))
                self._passable[self._index((col, row))] = bool(self.world.walkable(x, y))
        self._goal_key = None
        self._path = ()
        self._computed = False
        self._last_position = None

    def update(self, position, objective, deviation=2.2):
        """Return the cached route, recalculating only for a changed goal/deviation."""
        goal_key = tuple(round(float(v), 2) for v in objective[:2])
        pos = (float(position[0]), float(position[1]))
        moved_off_route = (self._distance_to_path(pos, self._path) > deviation if self._path else
                           self._last_position is not None and
                           hypot(pos[0]-self._last_position[0], pos[1]-self._last_position[1]) > deviation)
        if goal_key != self._goal_key or not self._computed or moved_off_route:
            self._path = self.find_path(pos, goal_key)
            self._goal_key = goal_key
            self._computed = True
            self._last_position = pos
            self.recalculations += 1
        return self._path

    @property
    def route(self):
        return self._path

    @property
    def route_length(self):
        return sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(self._path, self._path[1:]))
