"""B3 checks for render presets, material setup, weather blending and asset fallback."""
import unittest
from types import SimpleNamespace
from panda3d.core import NodePath
from gameplay import vehicle
from materials import PRESETS, make_material
import main

class RenderingChecks(unittest.TestCase):
    def test_all_reusable_material_families_construct(self):
        required={"asphalt","wet_asphalt","concrete","weathered_plaster","brick","glass",
                  "vehicle_paint","rubber","fabric","vegetation","soil","water"}
        self.assertTrue(required.issubset(PRESETS))
        for name in required:self.assertIsNotNone(make_material(name))
        dry=make_material("asphalt",0);wet=make_material("asphalt",1)
        self.assertGreater(wet.getShininess(),dry.getShininess())

    def test_quality_presets_change_actual_render_budgets(self):
        self.assertEqual(len(main.SIZES),3)
        self.assertEqual(len(set(main.QUALITY_SHADOWS)),3)
        self.assertEqual(len(set(main.QUALITY_RAIN_COUNTS)),3)
        self.assertEqual(len(set(main.QUALITY_FAR_CLIPS)),3)
        self.assertEqual(main.SIZES[1],(1600,900))

    def test_missing_optional_glb_uses_procedural_vehicle(self):
        parent=NodePath("asset fallback test")
        result=vehicle(parent,False,"e3e0da",loader=None,kind="sedan")
        self.assertFalse(result.isEmpty())
        self.assertGreater(result.getNumChildren(),0)

    def test_weather_state_changes_are_smooth_and_visual_only(self):
        class Light:
            def __init__(self,color):self.color=SimpleNamespace(x=color[0],y=color[1],z=color[2])
            def getColor(self):return self.color
            def setColor(self,color):self.color=SimpleNamespace(x=color[0],y=color[1],z=color[2])
        class Sky:
            def setColorScale(self,*value):self.color=value
            def setTexture(self,*value):self.texture=value
        class Fog:
            def setColor(self,*value):self.color=value
            def setExpDensity(self,value):self.density=value
        class Road:
            def isEmpty(self):return False
            def setColorScale(self,*value):self.color=value
        class Asphalt:
            def setSpecular(self,value):self.specular=value
            def setShininess(self,value):self.shininess=value
        from world import World
        world=World.__new__(World);world.wet=-1;world.restored=False;world.weather_time=0
        world.sun=Light((1,.9,.75));world.fill=Light((.5,.55,.65));world.sky=Sky()
        world.clear_sky="dawn";world.storm_sky="storm";world.fog=Fog()
        world.road=Road();world.road_material=Asphalt()
        world.update(.1,.5,False)
        self.assertGreater(world.weather_time,0)
        self.assertAlmostEqual(world.sun.color.x,1+(.725-1)*(1-__import__('math').exp(-.165)),places=5)
        self.assertGreater(world.road_material.shininess,20)
        storm_density=world.fog.density
        world.update(.1,0,True)
        self.assertLess(world.fog.density,storm_density)
        self.assertTrue(world.restored)

if __name__=="__main__":unittest.main(verbosity=2)
