"""Minimal typographic field interface in aspect-correct screen coordinates."""
from panda3d.core import CardMaker, Filename, TextNode, TransparencyAttrib
from direct.gui.OnscreenText import OnscreenText

INK=(.028,.062,.072,1.0)
WHITE=(.97,.96,.9,1)
MINT=(.52,.93,.78,1)
GOLD=(1,.79,.48,1)

EXPLORING="play"
MODAL_MODES=("choice","map","tech","pause","settings","repair","ending","menu","intro")


def hud_policy(mode,vision,subtitle_visible):
    """Return which screen furniture a given state is allowed to show.

    Exploration keeps objective, budget, prompt and minimap. Engineering
    Vision and every modal screen hide the minimap and the interaction prompt.
    A live subtitle also hides the prompt so the two never overlap.
    """
    exploring=mode==EXPLORING
    return {
        "minimap":exploring and not vision,
        "prompt":exploring and not vision and not subtitle_visible,
        "subtitle":exploring,
    }

class Interface:
    def __init__(self, app):
        self.app=app
        self.root=app.aspect2d.attachNewNode("field interface")
        self.font=app.loader.loadFont(Filename.fromOsSpecific("C:/Windows/Fonts/segoeui.ttf").getFullpath())
        self.bold=app.loader.loadFont(Filename.fromOsSpecific("C:/Windows/Fonts/bahnschrift.ttf").getFullpath())
        self.labels={}
    def reset(self):
        self.root.node().removeAllChildren()
        self.labels={}
    def panel(self,x,z,w,h,color=INK):
        cm=CardMaker("backplate");cm.setFrame(0,w,-h,0)
        card=self.root.attachNewNode(cm.generate());card.setPos(x,0,z)
        card.setColor(color);card.setTransparency(TransparencyAttrib.MAlpha)
        card.setBin("fixed",1)
        # Without this the shared depth buffer lets characters and buildings
        # punch through the plate, so panels read as washed out or empty.
        card.setDepthTest(False);card.setDepthWrite(False)
        return card
    def label(self,key,value,x,z,size=.042,color=WHITE,bold=False,wrap=None):
        label=OnscreenText(parent=self.root,text=value,pos=(x,z),scale=size,
            align=TextNode.ALeft,fg=color,font=self.bold if bold else self.font,
            mayChange=True,wordwrap=wrap)
        label.setBin("fixed",2)
        label.setDepthTest(False);label.setDepthWrite(False)
        self.labels[key]=label
        return label
    def change(self,key,value):
        if key in self.labels and self.labels[key].getText()!=value:self.labels[key].setText(value)

    def create_map_view(self, district_map, player_xy):
        """Create reusable full-map view state; caller draws ``project()`` outputs.

        Entering the view pauses world movement at the application layer. The
        controller stores pan/zoom state and leaves gameplay ownership to App.
        """
        return MapViewController(district_map, player_xy)


class MapViewController:
    """Pan/zoom and world-to-screen state for a fullscreen map overlay."""

    def __init__(self, district_map, player_xy):
        self.map = district_map
        self.center = [float(player_xy[0]), float(player_xy[1])]
        self.zoom = 1.0
        self.open = True

    @property
    def movement_paused(self):
        return self.open

    def close(self):
        self.open = False

    def pan(self, dx, dy):
        """Pan in world meters; screen handlers may scale deltas by zoom."""
        self.center[0] += float(dx) / self.zoom
        self.center[1] += float(dy) / self.zoom

    def zoom_by(self, factor):
        """Apply bounded multiplicative zoom around the current map center."""
        self.zoom = min(8.0, max(.65, self.zoom * float(factor)))

    def project(self, world_xy):
        """Return normalized UV relative to the current pan and zoom state."""
        min_span = max(self.map.bounds[1]-self.map.bounds[0], self.map.bounds[3]-self.map.bounds[2])
        span = min_span / self.zoom
        return self.map.project(world_xy, center=self.center, scale=span)

