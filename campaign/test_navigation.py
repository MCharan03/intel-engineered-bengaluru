"""Unit coverage for district routing and map-view coordinate behavior."""
import unittest

from navigation import DistrictNavigation
from interface import MapViewController
from minimap import DistrictMap
from panda3d.core import (Geom, GeomNode, GeomTriangles, GeomVertexData,
                          GeomVertexFormat, GeomVertexWriter, NodePath)


class GridWorld:
    def __init__(self, blocked=()):
        self.blocked = tuple(blocked)

    def walkable(self, x, y):
        return -3 <= x <= 3 and -3 <= y <= 3 and not any(
            x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in self.blocked)


class NavigationTests(unittest.TestCase):
    def test_astar_routes_around_blocked_cells(self):
        nav = DistrictNavigation(GridWorld([(-.2, -2.0, .2, 2.0)]),
                                 bounds=(-3, 3, -3, 3), cell_size=1)
        path = nav.find_path((-2, 0), (2, 0))
        self.assertTrue(path)
        self.assertTrue(all(nav.is_walkable(x, y) for x, y in path))
        self.assertGreater(max(abs(y) for _, y in path), 0)

    def test_cache_recalculates_on_goal_and_deviation_only(self):
        nav = DistrictNavigation(GridWorld(), bounds=(-3, 3, -3, 3), cell_size=1)
        first = nav.update((-2, 0), (2, 0))
        self.assertTrue(first)
        self.assertEqual(nav.recalculations, 1)
        self.assertEqual(nav.update((-1, 0), (2, 0)), first)
        self.assertEqual(nav.recalculations, 1)
        nav.update((-1, 3), (2, 0))
        self.assertEqual(nav.recalculations, 2)
        nav.update((-1, 3), (2, 1))
        self.assertEqual(nav.recalculations, 3)

    def test_invalidate_resamples_world_and_clears_path(self):
        world = GridWorld()
        nav = DistrictNavigation(world, bounds=(-3, 3, -3, 3), cell_size=1)
        self.assertTrue(nav.find_path((-2, 0), (2, 0)))
        world.blocked = ((-3, -3, 3, 3),)
        nav.invalidate()
        self.assertEqual(nav.route, ())
        self.assertEqual(nav.find_path((-2, 0), (2, 0)), ())

    def test_unreachable_objective_is_cached_until_player_moves(self):
        nav = DistrictNavigation(GridWorld([(-3,-3,3,3)]),
                                 bounds=(-3,3,-3,3), cell_size=1)
        self.assertEqual(nav.update((-2,0),(2,0)), ())
        self.assertEqual(nav.update((-2,0),(2,0)), ())
        self.assertEqual(nav.recalculations, 1)
        nav.update((1,0),(2,0))
        self.assertEqual(nav.recalculations, 2)


class MapViewTests(unittest.TestCase):
    class MapStub:
        bounds = (-10, 10, -20, 20)

        @staticmethod
        def project(point, center=None, scale=None):
            return (.5 + (point[0]-center[0])/scale,
                    .5 + (point[1]-center[1])/scale)

    def test_pan_zoom_and_close_state(self):
        view = MapViewController(self.MapStub(), (1, 2))
        self.assertTrue(view.movement_paused)
        view.pan(2, -2)
        view.zoom_by(2)
        self.assertEqual(view.center, [3, 0])
        self.assertEqual(view.zoom, 2)
        self.assertEqual(view.project((3, 0)), (.5, .5))
        view.close()
        self.assertFalse(view.movement_paused)

    def test_map_rasterizes_authoritative_mesh_and_preserves_world_aspect(self):
        render = NodePath("render")
        district = render.attachNewNode("district")
        data = GeomVertexData("surface", GeomVertexFormat.getV3(), Geom.UHStatic)
        writer = GeomVertexWriter(data, "vertex")
        for point in ((-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)):
            writer.addData3(*point)
        triangles = GeomTriangles(Geom.UHStatic)
        triangles.addVertices(0,1,2);triangles.addVertices(0,2,3)
        geom = Geom(data);geom.addPrimitive(triangles)
        node = GeomNode("asphalt");node.addGeom(geom)
        district.attachNewNode(node)
        world = type("WorldStub", (), {"district":district,"render":render})()
        raster = DistrictMap(world, size=64, bounds=(-2,2,-2,2))
        self.assertEqual((raster.texture.getXSize(), raster.texture.getYSize()), (64,64))
        self.assertEqual(raster.project((0,0)), (.5,.5))
        self.assertAlmostEqual(raster.bounds[1]-raster.bounds[0],
                               raster.bounds[3]-raster.bounds[2])
        self.assertEqual(len(raster.texture.getRamImage()), 64*64*4)
        full=bytes(raster.full_texture.getRamImage())
        circle=bytes(raster.texture.getRamImage())
        self.assertNotEqual(full,circle)
        self.assertTrue(all(full[i] == 255 for i in range(3,len(full),4)))
        self.assertTrue(any(circle[i] == 0 for i in range(3,len(circle),4)))

    def test_heading_up_projection_keeps_forward_up_and_rotates_north(self):
        project=DistrictMap.project_heading
        north_ahead=project((0,10),(0,0),0,10)
        east_ahead=project((10,0),(0,0),90,10)
        north_when_facing_east=project((0,10),(0,0),90,10)
        self.assertAlmostEqual(north_ahead[0],.5)
        self.assertAlmostEqual(north_ahead[1],1.0)
        self.assertAlmostEqual(east_ahead[0],.5)
        self.assertAlmostEqual(east_ahead[1],1.0)
        self.assertAlmostEqual(north_when_facing_east[0],0.0)
        self.assertAlmostEqual(north_when_facing_east[1],.5)


if __name__ == "__main__":
    unittest.main()
