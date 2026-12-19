"""The SETTINGS menu: text size and colour, sound, and where programs are saved.

No badge imports: the app gives it `apply(name, value)`, which puts a
setting into effect or raises BasicError with a reason.
"""
from .basic import AUTO_DIR, BADGE_DIR, SD_DIR, BasicError

# name, font size, row height, columns, rows
SIZES = (("SMALL", 12, 14, 24, 11), ("MEDIUM", 16, 18, 18, 9), ("LARGE", 20, 22, 14, 7))
COLOURS = (("GREEN", (0.3, 1.0, 0.4)), ("AMBER", (1.0, 0.7, 0.1)),
           ("WHITE", (1.0, 1.0, 1.0)), ("CYAN", (0.3, 0.9, 1.0)))
PLACES = (("AUTO", AUTO_DIR), ("FLASH", BADGE_DIR), ("SD CARD", SD_DIR))   # AUTO: SD if in
PINS = tuple("%d,%d,%d" % (a, b, c) for a in range(1, 5) for b in range(1, 5)
             for c in range(1, 5) if len({a, b, c}) == 3)
DEFAULTS = {"size": "MEDIUM", "colour": "GREEN", "volume": 4, "port": 2,
            "pins": "1,2,3", "files": "AUTO", "speed": 0, "cursor": "LINE"}
CHOICES = {"size": [s[0] for s in SIZES], "colour": [c[0] for c in COLOURS],
           "volume": list(range(11)), "port": list(range(1, 7)),
           "pins": list(PINS), "files": [p[0] for p in PLACES],
           "speed": list(range(11)), "cursor": ["LINE", "BLOCK"]}
KEY = "tildabasic."

# page -> [(label, setting name or action)]
PAGES = {
    "SETTINGS": [("FONT", ">FONT"), ("SOUND", ">SOUND"), ("FILES", ">FILES"),
                 ("TURTLE", ">TURTLE"), ("DONE", "<")],
    "FONT": [("SIZE", "size"), ("COLOUR", "colour"), ("CURSOR", "cursor"), ("BACK", "<")],
    "SOUND": [("VOLUME", "volume"), ("PORT", "port"), ("PINS", "pins"),
              ("TEST", "!test"), ("BACK", "<")],
    "FILES": [("SAVE TO", "files"), ("BACK", "<")],
    "TURTLE": [("SPEED", "speed"), ("BACK", "<")],
}


def size(name):
    for s in SIZES:
        if s[0] == name:
            return s
    return SIZES[1]


def colour(name):
    for c in COLOURS:
        if c[0] == name:
            return c[1]
    return COLOURS[0][1]


def folder(name):
    for p in PLACES:
        if p[0] == name:
            return p[1]
    return PLACES[0][1]


class Prefs:
    """Settings kept in the badge's /settings.json, under tildabasic.*"""

    def __init__(self, store=None):
        if store is None:
            try:
                import settings as store
            except ImportError:
                store = None
        self.store = store
        self.values = {}
        for name, default in DEFAULTS.items():
            v = default
            if store is not None:
                try:
                    v = store.get(KEY + name, default)
                except Exception:
                    pass
            self.values[name] = v if v in CHOICES[name] else default

    def __getitem__(self, name):
        return self.values[name]

    def set(self, name, value):
        self.values[name] = value
        if self.store is not None:
            self.store.set(KEY + name, value)

    def save(self):
        if self.store is not None:
            try:
                self.store.save()
            except Exception as e:
                print("basic: settings:", repr(e))


class Menu:
    def __init__(self, prefs, apply):
        self.prefs = prefs
        self.apply = apply
        self.page = "SETTINGS"
        self.at = 0
        self.message = ""
        self.done = False

    def items(self):
        return PAGES[self.page]

    def rows(self):
        """[(label, value or None, selected)] for the current page."""
        out = []
        for i, (label, what) in enumerate(self.items()):
            value = None
            if what in DEFAULTS:
                value = str(self.prefs[what])
            out.append((label, value, i == self.at))
        return out

    def key(self, action):
        """UP, DOWN, LEFT, RIGHT, ENTER or BACK."""
        items = self.items()
        label, what = items[self.at]
        self.message = ""
        if action == "UP":
            self.at = (self.at - 1) % len(items)
        elif action == "DOWN":
            self.at = (self.at + 1) % len(items)
        elif action == "BACK":
            self._back()
        elif what in DEFAULTS:
            if action in ("RIGHT", "ENTER"):
                self._change(what, 1)
            elif action == "LEFT":
                self._change(what, -1)
        elif action in ("ENTER", "RIGHT"):
            if what == "<":
                self._back()
            elif what[0] == ">":
                self.page, self.at = what[1:], 0
            elif what == "!test":
                self._try("test", None)

    def _back(self):
        if self.page == "SETTINGS":
            self.done = True
            self.prefs.save()
        else:
            names = [w for _, w in PAGES["SETTINGS"]]
            self.at = names.index(">" + self.page)
            self.page = "SETTINGS"

    def _change(self, name, step):
        """Next choice that works; ones that can't be used are skipped, with the reason."""
        choices = CHOICES[name]
        at = choices.index(self.prefs[name])
        why = ""
        for k in range(1, len(choices)):
            new = choices[(at + k * step) % len(choices)]
            if self._try(name, new):
                self.prefs.set(name, new)
                self.message = why
                return
            why = self.message
        self.message = why

    def _try(self, name, value):
        try:
            self.apply(name, value)
            return True
        except BasicError as e:
            self.message = str(e)
            return False
