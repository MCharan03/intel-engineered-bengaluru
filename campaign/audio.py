"""Small local mixer for Panda3D AudioSound objects.

Audio playback stays local. Callers load only bundled files and register each
sound with a category before playing it. Spatial attenuation is applied in
software so the mixer also works with Panda's non-3D SFX interface.
"""
from dataclasses import dataclass
import math

CATEGORIES=("Music","Environment","SFX","Dialogue")
DEFAULT_CAPS={"Music":2,"Environment":3,"SFX":6,"Dialogue":1}

def _unit(value):
    try:return max(0.0,min(1.0,float(value)))
    except (TypeError,ValueError):return 0.0

def _xyz(position):
    return tuple(float(position[index]) for index in range(3))

@dataclass
class _Source:
    sound: object
    category: str
    loop: bool=False
    max_distance: float=32.0
    position: tuple|None=None
    active: bool=False

class Mixer:
    """Category mixer with an overall source cap and distance attenuation.

    ``add(name, sound, category, loop=False, max_distance=32)`` registers an
    already loaded local sound. ``play(name, position=None)`` returns False
    when a source cap prevents playback. Positions and listener are XYZ tuples.
    """
    def __init__(self, master=1.0, *, source_cap=12, category_caps=None):
        self.volumes={"Master":_unit(master),**{name:1.0 for name in CATEGORIES}}
        self.source_cap=max(1,int(source_cap))
        self.category_caps=dict(DEFAULT_CAPS)
        if category_caps:self.category_caps.update(category_caps)
        self.sources={}
        self.listener=(0.0,0.0,0.0)

    def add(self,name,sound,category,loop=False,max_distance=32.0):
        if category not in CATEGORIES:raise ValueError(f"Unknown audio category: {category}")
        self.sources[str(name)]=_Source(sound,category,bool(loop),max(0.01,float(max_distance)))
        self._apply(str(name))

    def set_volumes(self, *, master=None, music=None, environment=None, sfx=None, dialogue=None):
        values={"Master":master,"Music":music,"Environment":environment,"SFX":sfx,"Dialogue":dialogue}
        for name,value in values.items():
            if value is not None:self.volumes[name]=_unit(value)
        for name in self.sources:self._apply(name)

    def volume(self,category):
        if category not in CATEGORIES:raise ValueError(f"Unknown audio category: {category}")
        return self.volumes["Master"]*self.volumes[category]

    def set_listener(self,position):
        self.listener=_xyz(position)
        for name,source in self.sources.items():
            if source.active and source.position is not None:self._apply(name)

    def move(self,name,position):
        """Move an active spatial source without restarting its audio stream."""
        source=self.sources.get(str(name))
        if source is None or not source.active:return False
        source.position=_xyz(position)
        self._apply(str(name))
        return True

    def play(self,name,position=None,loop=None):
        source=self.sources.get(str(name))
        if source is None:return False
        if source.active:self.stop(name)
        if self._active_count()>=self.source_cap:return False
        if self._category_count(source.category)>=int(self.category_caps.get(source.category,self.source_cap)):
            return False
        source.position=_xyz(position) if position is not None else None
        should_loop=source.loop if loop is None else bool(loop)
        source.sound.setLoop(should_loop)
        self._apply(str(name))
        source.sound.play();source.active=True
        return True

    def stop(self,name):
        source=self.sources.get(str(name))
        if source is None:return False
        source.sound.stop();source.active=False;source.position=None
        return True

    def stop_all(self,category=None):
        for name,source in self.sources.items():
            if category is None or source.category==category:self.stop(name)

    def update(self):
        """Release source slots when one-shot sounds finish playing."""
        for source in self.sources.values():
            if not source.active or source.loop:continue
            is_playing=getattr(source.sound,"status",None)
            if callable(is_playing):
                try:
                    # Panda AudioSound.READY is 1; PLAYING is 2.
                    if is_playing()!=2:source.active=False
                except Exception:pass

    def _active_count(self):return sum(1 for s in self.sources.values() if s.active)
    def _category_count(self,category):return sum(1 for s in self.sources.values() if s.active and s.category==category)

    def _apply(self,name):
        source=self.sources.get(name)
        if source is None:return
        gain=self.volume(source.category)
        if source.position is not None:
            distance=math.sqrt(sum((a-b)**2 for a,b in zip(source.position,self.listener)))
            gain*=max(0.0,1.0-distance/source.max_distance)**2
        source.sound.setVolume(_unit(gain))

