"""The menu on ESC (run, list, files, settings), and the SETTINGS menu: text size and
colour, sound, and where programs are saved.

No badge imports: the app gives it `apply(name, value)`, which puts a
setting into effect or raises BasicError with a reason.
"""
from .basic import AUTO_DIR, BADGE_DIR, SD_DIR, BasicError, WhichCard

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
ROWS = 5                     # lines of a page that are on the screen at once

# page -> [(label, setting name or action)]
PAGES = {
    "MENU": [("RUN", "=RUN"), ("LIST", "=LIST"), ("FILE", ">FILE"), ("SETTINGS", ">SETTINGS"),
             ("EXIT", "=EXIT")],
    "FILE": [("SAVE", "!save"), ("SAVE AS", "!save as"), ("LOAD", "!LOAD"), ("NEW", "!new"),
             ("DELETE", "!DELETE")],
    "SETTINGS": [("FONT", ">FONT"), ("SOUND", ">SOUND"), ("FILES", ">FILES"),
                 ("TURTLE", ">TURTLE"), ("DONE", "<")],
    "FONT": [("SIZE", "size"), ("COLOUR", "colour"), ("CURSOR", "cursor"), ("BACK", "<")],
    "SOUND": [("VOLUME", "volume"), ("PORT", "port"), ("PINS", "pins"),
              ("TEST", "!test"), ("BACK", "<")],
    "FILES": [("SAVE TO", "files"), ("BACK", "<")],
    "TURTLE": [("SPEED", "speed"), ("BACK", "<")],
}
PARENT = {"FILE": "MENU", "LOAD": "FILE", "DELETE": "FILE", "CARD": "FILES"}      # else SETTINGS
TITLES = {"MENU": "TILDABASIC", "LOAD": "SELECT FILE", "DELETE": "DELETE FILE", "CARD": "SELECT CARD"}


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
    def __init__(self, prefs, apply, choice=None, card_only=False, basic=None):
        """choice: the app's sdcards.Choice. card_only: just ask which card. basic: the
        interpreter, for the ESC menu; without, it is the SETTINGS menu."""
        self.prefs = prefs
        self.apply = apply
        self.choice = choice
        self.card_only = card_only
        self.chosen = False          # a card was picked on the CARD page
        self.basic = basic
        self.names = []              # on the LOAD and DELETE pages
        self.asking = None           # (page, question, command): are you sure?
        self.then = None             # the page to open once a card is chosen
        self.command = None          # what to do when done: ("enter" or "type", text)
        self.page = self.root = "MENU" if basic else "SETTINGS"
        self.at = 0
        self.message = ""
        self.done = False
        if card_only:
            self._card_page()

    def _cards(self):
        """(the SD cards, the one in use or None)"""
        return self.choice.look() if self.choice else ([], None)

    def _card_page(self):
        cards, card = self._cards()
        self.page, self.at = "CARD", cards.index(card) if card else 0

    def items(self):
        if self.page == "SURE":
            return [("NO", "<"), ("YES", "!sure")]
        if self.page in ("LOAD", "DELETE"):
            return [(n, "!pick") for n in self.names] + [("BACK", "<")]
        if self.page == "CARD":
            return [(c.title.upper(), c) for c in self._cards()[0]] + [("BACK", "<")]
        if self.page == "FILES" and len(self._cards()[0]) > 1:
            return PAGES["FILES"][:1] + [("CARD", ">CARD")] + PAGES["FILES"][1:]
        return PAGES[self.page]

    def go(self, page, label):
        """Straight to a line of the MENU or FILE page."""
        self.page, self.message = page, ""
        self.at = [name for name, _ in PAGES[page]].index(label)

    def title(self):
        return self.asking[1] if self.page == "SURE" else TITLES.get(self.page, self.page)

    def hint(self):
        if self.items()[self.at][1] in DEFAULTS:
            return "< > CHANGE  ESC BACK"
        return "ENTER PICK  ESC BACK"

    def footer(self):
        """The line under the list: a message, the program in memory, or the card in use."""
        if self.page in ("MENU", "FILE") and not self.message and self.basic.program:
            name = (self.basic.name or "NO NAME").split(":")[-1]
            return name + (": NOT SAVED" if self.basic.changed else "")
        if self.message or self.page != "CARD":
            return self.message
        card = self._cards()[1]
        return "IN USE: " + card.title.upper() if card else "NONE CHOSEN YET"

    def rows(self):
        """[(label, value or None, selected)] for the current page."""
        out = []
        items, card = self.items(), self._cards()[1]
        self.at = min(self.at, len(items) - 1)       # a card may have been taken out
        for i, (label, what) in enumerate(items):
            value = None
            if what == ">CARD":
                value = card.title.upper() if card else "CHOOSE"
            elif what is card and card:
                value = "IN USE"
            elif what in DEFAULTS:
                value = ("< %s >" if i == self.at else "%s") % self.prefs[what]
            out.append((label, value, i == self.at))
        return out

    def key(self, action):
        """UP, DOWN, LEFT, RIGHT, ENTER or BACK."""
        items = self.items()
        self.at = min(self.at, len(items) - 1)
        label, what = items[self.at]
        self.message = ""
        if action == "UP":
            self.at = (self.at - 1) % len(items)
        elif action == "DOWN":
            self.at = (self.at + 1) % len(items)
        elif action == "TRIANGLE":           # shape keys: a page up, a page down
            self.at = max(0, self.at - ROWS)
        elif action == "CROSS":
            self.at = min(len(items) - 1, self.at + ROWS)
        elif action == "BACK":
            self._back()
        elif self.page == "CARD" and what != "<":
            if action in ("ENTER", "RIGHT"):
                self.choice.use(what)
                self.chosen = True
                if self.then:
                    self._open_files(self.then)
                else:
                    self._back()
        elif what in DEFAULTS:
            if action in ("RIGHT", "ENTER"):
                self._change(what, 1)
            elif action == "LEFT":
                self._change(what, -1)
        elif action in ("ENTER", "RIGHT"):
            if what == "<":
                self._back()
            elif what == ">CARD":
                self._card_page()
            elif what[0] == ">":
                self.page, self.at = what[1:], 0
            elif what[0] == "=":
                self._finish("enter", what[1:])
            elif what == "!test":
                self._try("test", None)
            else:
                self._file(what[1:], label)

    # ---- the FILE page ---------------------------------------------------

    def _finish(self, how, text):
        self.command = (how, text)
        self.done = True

    def _sure(self, question, command):
        self.asking = (self.page, question, command)
        self.page, self.at = "SURE", 0

    def _file(self, what, label):
        basic = self.basic
        if what in ("LOAD", "DELETE"):
            self._open_files(what)
        elif what in ("save", "save as"):
            if not basic.program:
                self.message = "NOTHING TO SAVE"
            elif what == "save" and basic.name:
                self._finish("enter", "SAVE " + basic.name)
            else:
                self._finish("type", "SAVE ")            # the name is typed at the prompt
        elif what == "new" or what == "pick" and self.page == "LOAD":
            command = "NEW" if what == "new" else "LOAD " + label
            if basic.program and basic.changed:
                self._sure("LOSE CHANGES?", command)
            else:
                self._finish("enter", command)
        elif what == "pick":
            self._sure("DELETE %s?" % label, "DELETE " + label)
        elif what == "sure":
            self._finish("enter", self.asking[2])

    def _open_files(self, page):
        try:
            self.names = self.basic.names()
        except WhichCard:
            self._card_page()
            self.then = page                 # once there is an answer
            return
        except BasicError as e:
            self.page, self.at, self.message = "FILE", self._row("FILE", "!" + page), str(e)
            return
        self.then = None
        self.page, self.at = page, 0
        if not self.names:
            self.message = "NO PROGRAMS HERE"

    def _row(self, page, what):
        return [w for _, w in PAGES[page]].index(what)

    def _back(self):
        if self.card_only:
            self.done = True
            return
        was = self.page
        if was == "SETTINGS":
            self.prefs.save()
        if was == self.root:
            self.done = True
        elif was == "SURE":
            self.page, self.at = self.asking[0], 0
            what = self.asking[2]
            if self.page == "FILE":
                self.at = self._row("FILE", "!new")
            elif what.split(" ", 1)[-1] in self.names:
                self.at = self.names.index(what.split(" ", 1)[1])
        elif was == "CARD" and self.then:
            self.page, self.at, self.then = "FILE", self._row("FILE", "!" + self.then), None
        elif was == "CARD":
            self.page, self.at = "FILES", 1
        else:
            self.page = PARENT.get(was, "MENU" if was == "SETTINGS" else "SETTINGS")
            self.at = self._row(self.page, ("!" if was in ("LOAD", "DELETE") else ">") + was)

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
