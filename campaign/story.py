"""Persistent field notebook. Credits are fictional scenario units."""
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import math
import os

SITES = [(6,-3), (-6,22), (7,52)]
KEYS = ["drain", "road", "garden"]
COST = [35, 40, 30]
TITLES = ["Before the storm", "The city under water", "Rebuilding Bengaluru"]
PEOPLE = ["Meera  /  flower seller", "Joseph  /  bus conductor", "Leela  /  lake steward"]
LINES = ["Every June I lift the jasmine baskets onto that ledge. See the leaves caught in the grate?",
         "The first bus carries the night-shift nurses. Walk down to the crossing and see where the water sits.",
         "My father used to bring me to these steps. Can this bank hold some of the next storm?"]
WORKS = ["Clear the inlet", "Retrofit the crossing", "Plant a retention garden"]
SAVE = Path(os.environ.get("LOCALAPPDATA", ".")) / "EngineeredBengaluru" / "district.json"

@dataclass
class Story:
    chapter: int = 0
    stage: int = 0
    choices: list = field(default_factory=list)
    position: list = field(default_factory=lambda:[7,-32])
    @property
    def actions(self):
        return [key for key, funded in zip(KEYS,self.choices) if funded]
    @property
    def budget(self):
        return 80 - sum(c for c, funded in zip(COST,self.choices) if funded)
    def decide(self, fund):
        if self.chapter >= 3 or self.stage != 3 or fund and self.budget < COST[self.chapter]:
            return False
        self.choices.append(bool(fund))
        self.chapter += 1
        self.stage = 0
        return True
    def write(self, path=SAVE):
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(version=1, **asdict(self))), encoding="utf8")
        tmp.replace(path)
    @classmethod
    def read(cls,path=SAVE):
        try:
            data=json.loads(path.read_text(encoding="utf8"))
            s=cls(**{k:data[k] for k in ("chapter","stage","choices","position")})
            assert data["version"]==1 and type(s.chapter) is int and 0<=s.chapter<=3
            assert type(s.stage) is int and 0<=s.stage<=3 and len(s.choices)==s.chapter
            assert all(type(v) is bool for v in s.choices) and s.budget>=0
            assert len(s.position)==2 and all(math.isfinite(v) for v in s.position)
            return s
        except (OSError,ValueError,TypeError,KeyError,AssertionError):
            return None
