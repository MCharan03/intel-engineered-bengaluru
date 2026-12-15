"""M4 patch: hotbar equipment states, F3 interaction diagnostics, new-campaign
reset that archives (never deletes) the player save, and drain-rate tuning so
clearing a drain visibly lowers the water."""
from pathlib import Path

# --------------------------------------------------------------- water rates
p = Path(__file__).with_name("gameplay_water.py")
src = p.read_text(encoding="utf8")
src = src.replace("DRAIN_RATE = 0.0022", "DRAIN_RATE = 0.0034")
src = src.replace("RAIN_RATE = 0.004", "RAIN_RATE = 0.0030")
p.write_text(src, encoding="utf8")

# ---------------------------------------------------------------------- main
p = Path(__file__).with_name("main.py")
src = p.read_text(encoding="utf8")

# --- hotbar: locked / collected / equipped / in use
src = src.replace('''        owned = set(cg._available_tools())
        sel = cg.current_tool
        from campaign_core import TOOLS as _TOOLS, TOOL_LABELS as _TL
        for i, tool in enumerate(_TOOLS):
            short = _TL[tool].split(" ", 1)[-1] if " " in _TL[tool] else _TL[tool]
            if tool not in owned:
                text = "%d %s" % (i + 1, "—")
            elif tool == sel:
                text = "%d %s" % (i + 1, short)
            else:
                text = "%d %s" % (i + 1, short)
            self.ui.change("slot%d" % i, text)''',
'''        owned = set(cg._available_tools())
        sel = cg.current_tool
        using = bool(cg.controller.active
                     or getattr(cg, "_thrown_bag", None) is not None)
        from campaign_core import TOOLS as _TOOLS, TOOL_LABELS as _TL
        for i, tool in enumerate(_TOOLS):
            short = _TL[tool].split(" ", 1)[-1] if " " in _TL[tool] else _TL[tool]
            if tool not in owned:
                text = "%d  —" % (i + 1)                 # unavailable
            elif tool == sel and using:
                text = "%d  %s  ·" % (i + 1, short)      # in use
            elif tool == sel:
                text = "%d  %s  *" % (i + 1, short)      # equipped
            else:
                text = "%d  %s" % (i + 1, short)         # collected
            self.ui.change("slot%d" % i, text)''')

# --- diagnostics overlay, created lazily and only shown when toggled
src = src.replace('''        self.show_vision_info()''',
'''        if getattr(self, "diagnostics", False):
            diag = self.ui.labels.get("diag")
            if diag is None:
                diag = self.ui.label("diag", "", -1.70, -.55, .030, wrap=46)
            diag.show()
            self.ui.change("diag", cg.diagnostics_text())
        else:
            diag = self.ui.labels.get("diag")
            if diag is not None:
                diag.hide()
        self.show_vision_info()''')

# --- F3 toggle and new-campaign key
src = src.replace('''        self.campaign_game = CampaignGame(self)''',
'''        self.diagnostics = False
        self.campaign_game = CampaignGame(self)''')

src = src.replace('''    def number(self, n):''',
'''    def toggle_diagnostics(self):
        """F3: interaction diagnostic readout. Off by default in release."""
        self.diagnostics = not self.diagnostics
        self.show_message("Interaction diagnostics " +
                          ("ON" if self.diagnostics else "OFF"))

    def new_campaign(self):
        """Start a genuinely fresh campaign. The previous save is archived,
        never deleted, unless the player confirms removal."""
        if self.mode not in ("menu", "pause", "results", "ending", "play"):
            return
        from campaign_core import SAVE as SAVE_PATH
        archived = None
        try:
            if SAVE_PATH.exists():
                stamp = time.strftime("%Y%m%d-%H%M%S")
                target = SAVE_PATH.with_name("campaign-%s.json" % stamp)
                SAVE_PATH.replace(target)
                archived = target.name
        except OSError:
            archived = None
        fresh = CampaignSave()
        self.campaign = Campaign(fresh)
        self.campaign_game.campaign = self.campaign
        self.campaign_game.save()
        self.campaign_game.mission_started = False
        self.ui.reset()
        self.menu()
        self.show_message("New campaign started." +
                          ("  Previous save archived as %s." % archived
                           if archived else "  No previous save found."))

    def number(self, n):''')

# menu line + hint
src = src.replace('''        u.label("settings", "6     Settings", -1.54, -.72, .048)''',
'''        u.label("settings", "6     Settings          N   New campaign", -1.54, -.72, .048)''')
src = src.replace('''        u.label("exit", "7     Exit", -1.54, -.85, .048)''',
'''        u.label("exit", "7     Exit", -1.54, -.85, .048)''')

src = src.replace('''        self.accept("tab", self.tech)''', '''        self.accept("tab", self.tech)
        self.accept("f3", self.toggle_diagnostics)
        self.accept("n", self.new_campaign)''')
p.write_text(src, encoding="utf8")
print("patched main.py, gameplay_water.py")
