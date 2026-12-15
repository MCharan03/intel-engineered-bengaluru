"""Focused unit checks for B5 cinematic timing, subtitles and local audio mixer."""
import unittest

import audio
import cinema
from panda3d.core import NodePath,Vec3


class FakeSound:
    def __init__(self):self.volume=0.0;self.loop=False;self.play_count=0;self.stop_count=0;self.playing=False
    def setVolume(self,value):self.volume=value
    def setLoop(self,value):self.loop=value
    def play(self):self.play_count+=1;self.playing=True
    def stop(self):self.stop_count+=1;self.playing=False
    def status(self):return 2 if self.playing else 1


class FakeCamera:
    def __init__(self):self.pos=None;self.target=None
    def setPos(self,*p):self.pos=p
    def lookAt(self,*p):self.target=p


class FakeUI:
    def __init__(self):self.values={};self.root=NodePath("ui")
    def change(self,key,value):self.values[key]=value


class FakeTask:
    done="done"


class FakeTaskMgr:
    def __init__(self):self.tasks={}
    def remove(self,name):self.tasks.pop(name,None)
    def doMethodLater(self,delay,callback,name):self.tasks[name]=(delay,callback)


class FakeGame:
    def __init__(self):
        self.scene_time=0;self.shot=-1;self.camera=FakeCamera();self.ui=FakeUI();self.voices=[];self.menu_count=0;self.taskMgr=FakeTaskMgr()
        self.aspect2d=NodePath("fake aspect2d")
    def voice(self,name):self.voices.append(name)
    def menu(self):self.menu_count+=1


class CinematicTests(unittest.TestCase):
    def test_opening_is_twenty_seconds_and_hands_off(self):
        game=FakeGame()
        for seconds in (0,4,8,12,16):
            game.scene_time=seconds
            cinema.opening_camera(game)
            self.assertEqual(game.shot,seconds//4)
            self.assertIsNotNone(game.camera.pos)
        self.assertEqual(game.voices,["opening","arrival"])
        self.assertEqual(cinema.OPENING_SECONDS,20)
        game.scene_time=20
        cinema.opening_camera(game)
        self.assertEqual(game.menu_count,1)

    def test_opening_skip_hands_off_immediately(self):
        game=FakeGame()
        cinema.skip_opening(game)
        self.assertEqual(game.menu_count,1)

    def test_subtitle_helpers_use_existing_dialogue_and_contact_lines(self):
        game=FakeGame()
        self.assertEqual(cinema.dialogue(game,"Meera","The grate is blocked."),"MEERA    /    The grate is blocked.")
        box=game.subtitle_box
        self.assertTrue(box.visible)
        self.assertEqual(box.name.getText(),"MEERA")
        self.assertEqual(box.body.getText(),"The grate is blocked.")
        self.assertIn("b9 subtitle expiry",game.taskMgr.tasks)
        self.assertEqual(cinema.story_transition(game,"Review the crossing."),"NADI    /    Review the crossing.")
        self.assertEqual(box.name.getText(),"NADI")
        self.assertEqual(box.body.getText(),"Review the crossing.")
        self.assertEqual(cinema.temporary_subtitle(game,"NADI","   "),"")
        self.assertFalse(box.visible)
        speaker,line=cinema.contact_dialogue(0)
        self.assertIn("Meera",speaker)
        self.assertIn("jasmine",line)


class MixerTests(unittest.TestCase):
    def test_category_and_master_gains_compose(self):
        sound=FakeSound();m=audio.Mixer(master=.5)
        m.add("score",sound,"Music",loop=True)
        m.set_volumes(music=.4)
        self.assertAlmostEqual(sound.volume,.2)
        self.assertTrue(m.play("score"));self.assertTrue(sound.loop)

    def test_spatial_attenuation_and_silence_outside_range(self):
        sound=FakeSound();m=audio.Mixer()
        m.add("horn",sound,"SFX",max_distance=10)
        m.set_listener((0,0,0))
        self.assertTrue(m.play("horn",position=(5,0,0)))
        self.assertAlmostEqual(sound.volume,.25)
        m.set_listener((15,0,0))
        self.assertAlmostEqual(sound.volume,0.0)

    def test_spatial_source_moves_without_restarting_playback(self):
        sound=FakeSound();m=audio.Mixer()
        m.add("engine",sound,"Environment",loop=True,max_distance=20)
        m.set_listener((0,0,0));self.assertTrue(m.play("engine",position=(5,0,0)))
        before=sound.play_count
        self.assertTrue(m.move("engine",(15,0,0)))
        self.assertEqual(sound.play_count,before)
        self.assertAlmostEqual(sound.volume,.0625)

    def test_panda_vectors_are_valid_spatial_positions(self):
        sound=FakeSound();m=audio.Mixer()
        m.add("engine",sound,"Environment",loop=True)
        m.set_listener(Vec3(0,0,0))
        self.assertTrue(m.play("engine",position=Vec3(1,2,3)))
        self.assertTrue(m.move("engine",Vec3(4,5,6)))
        self.assertEqual(m.sources["engine"].position,(4.0,5.0,6.0))

    def test_global_and_category_caps_release_finished_sources(self):
        first,second,third=FakeSound(),FakeSound(),FakeSound()
        m=audio.Mixer(source_cap=2,category_caps={"SFX":1})
        m.add("a",first,"SFX");m.add("b",second,"SFX");m.add("c",third,"Dialogue")
        self.assertTrue(m.play("a"))
        self.assertFalse(m.play("b"))
        self.assertTrue(m.play("c"))
        self.assertFalse(m.play("b"))
        first.playing=False
        m.update()
        self.assertTrue(m.play("b"))

    def test_unknown_categories_are_rejected(self):
        with self.assertRaises(ValueError):audio.Mixer().add("x",FakeSound(),"Ambience")


if __name__=="__main__":unittest.main()
