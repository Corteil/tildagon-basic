"""TildaBASIC: a tiny BASIC for the Tildagon, typed on the Keebdexpansion."""
import asyncio
import math
import time

import app
from events.input import BUTTON_TYPES, ButtonDownEvent, ButtonUpEvent
from system.eventbus import eventbus
from system.scheduler.events import RequestForegroundPopEvent, RequestForegroundPushEvent

from .badge import Badge
from . import basic as language
from .basic import SD_DIR, BasicError, Interpreter, sd_mounted
from .terminal import Terminal
from . import setup_menu
try:
    from . import sdcards
except ImportError:                   # off the badge
    sdcards = None

RUN_MS = 30          # longest a program runs between frames
REDRAW_MS = 500      # repaint this often, e.g. after coming back to the app
MAX_TYPED = 250
REPEAT_MS = 400      # the same button again this soon, not let go: it is being held
TEXT_LEFT, TEXT_WIDTH = -80, 160      # the text area: cols cells across it
SCREEN_HALF = 120                     # px from the centre to the screen's edge
MONO_FILE, MONO_NAME = "fonts/cousine.ctxf", "Cousine Regular"
_mono = {}                            # the loaded font, kept for the whole badge session


def mono_font(ctx):
    """Load the monospaced font into ctx once (firmware with load_font_ctx);
    returns its name and its width per unit of font size, or None."""
    if "name" in _mono:
        return _mono["name"], _mono["ratio"]
    if "tried" in _mono or not hasattr(ctx, "load_font_ctx"):
        return None
    _mono["tried"] = True
    try:
        with open(__file__.rsplit("/", 1)[0] + "/" + MONO_FILE, "rb") as f:
            data = f.read()
        ctx.load_font_ctx(MONO_NAME, data)
        _mono["data"] = data          # ctx keeps a pointer to it: never freed
        ctx.save()
        ctx.font = MONO_NAME
        ctx.font_size = 100
        ratio = ctx.text_width("M") / 100
        ctx.restore()
        if ratio <= 0:
            return None
        _mono["name"], _mono["ratio"] = MONO_NAME, ratio
        return MONO_NAME, ratio
    except Exception as e:
        print("basic: no mono font:", e)
        return None
BLINK_MS = 500       # the cursor is on, then off, this long
NAMED_KEYS = ("ENTER", "BACKSPACE", "UP", "DOWN", "LEFT", "RIGHT")
PAGE_KEYS = ("TRIANGLE", "CROSS")     # keyboard shape keys: page up, page down
# other keyboards have F1 to F6 for the shape keys
SAME = {"F1": "SQUARE", "F2": "TRIANGLE", "F3": "CROSS", "F4": "CIRCLE", "F5": "CLOUD",
        "F6": "DIAMOND", "PAGEUP": "TRIANGLE", "PAGEDOWN": "CROSS"}
# the menu's page and line that a shape key goes straight to
SHORTCUTS = {"SQUARE": ("MENU", "RUN"), "CIRCLE": ("MENU", "LIST"), "CLOUD": ("FILE", "SAVE"),
             "SHIFT CLOUD": ("FILE", "LOAD")}
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT")
# examples copied into the programs folder on first start (the rest stay in examples/)
STARTERS = ("HELLO", "GUESS", "RAINBOW", "FLOWER", "ADVENTURE")
STARTERS_DONE = "tildabasic.examples"


class BasicApp(app.App):
    def __init__(self):
        super().__init__()
        self.term = Terminal()
        self.badge = Badge(self, self.term)
        self.basic = Interpreter(self.badge)
        self.typed = ""
        self.pos = 0                 # cursor position in typed
        self.cursor = "LINE"         # or BLOCK (SETTINGS > FONT > CURSOR)
        self.blink_from = time.ticks_ms()
        self.blink = 0               # 0 = cursor showing, 1 = hidden
        self.last = ""
        self.held = set()
        self.pressed = (None, 0)     # the last button pressed and when, until one is let go
        self.keys = []               # presses waiting for INKEY$
        self.leaving = False
        self.idle = 0
        self.setup = None            # the SETTINGS menu while it is open
        self.saved = None            # the screen it covers
        self.again = None            # what to do again once a card is chosen
        language.choice = sdcards.Choice("basic_card") if sdcards else None
        self.font = setup_menu.size("MEDIUM")
        self.ink = setup_menu.colour("GREEN")
        self.prefs = setup_menu.Prefs()
        for name, default in setup_menu.DEFAULTS.items():
            if self.prefs[name] == default:
                continue                 # as it starts anyway
            try:
                self._apply(name, self.prefs[name])
            except BasicError as e:
                print("basic: setting", name, e)
        added = self._add_examples()
        language.wanted[0] = False       # not at the start: when something is saved or loaded
        self.menu = self.basic.autorun_name()    # start screen choice
        self.menu_saved = None                   # the screen under a re-offer
        self.term.write("TILDABASIC\n")
        if added:
            self.term.write("EXAMPLES ADDED:\nTYPE DIR\n")
        if self.menu:
            self.term.write("\nENTER: RUN\n %s\nESC: PROMPT\n" % self.menu)
        else:
            self.term.write("READY\n")
        eventbus.on(ButtonDownEvent, self._down, self)
        eventbus.on(ButtonUpEvent, self._up, self)
        eventbus.on(RequestForegroundPopEvent, self._popped, self)
        eventbus.on(RequestForegroundPushEvent, self._pushed, self)

    # ---- input -----------------------------------------------------------

    def _names(self, button):
        names = [button.name]
        for d in DIRECTIONS:
            if BUTTON_TYPES[d] in button:
                names.append(d)
        return names

    def _up(self, event):
        self.pressed = (None, 0)
        for n in self._names(event.button):
            self.held.discard(n)

    def _down(self, event):
        button = event.button
        self.held.update(self._names(button))
        self.badge.dirty = True
        if self._repeat(button):
            return
        if self.setup:
            self._setup_button(button)
        elif self.menu:
            self._choose(button)
        elif button.find_parent_in_group("Keyboard") is not None:
            self._key(button.name)
        elif BUTTON_TYPES["CANCEL"] in button:
            if self.basic.running:
                self.basic.brk()
            elif self.basic.auto:
                self.basic.auto = None
                self._set_typed("")
            else:
                self.leaving = True
        elif not self.basic.running:
            if BUTTON_TYPES["CONFIRM"] in button and not self.typed and not self.basic.auto:
                self.open_settings(menu=True)
            elif BUTTON_TYPES["UP"] in button:
                self._scroll(True, 4)
            elif BUTTON_TYPES["DOWN"] in button:
                self._scroll(False, 4)

    def _choose(self, button):
        """The start screen: run the autorun program, or go to the prompt."""
        keyboard = button.find_parent_in_group("Keyboard") is not None
        name = button.name if keyboard else None
        if name == "ENTER" or (not keyboard and BUTTON_TYPES["CONFIRM"] in button):
            program, self.menu, self.menu_saved = self.menu, None, None
            self.term.clear()
            self._autorun(program)
        elif name == "ESCAPE" or (not keyboard and BUTTON_TYPES["CANCEL"] in button):
            self._leave_menu()
        elif name and (len(name) == 1):
            self._leave_menu()                   # just start typing
            self._type(name)

    def _autorun(self, program):
        self._look_at_cards()
        self.again = lambda: self._autorun(program)
        self.basic.start_autorun(program)

    def _look_at_cards(self):
        """Another card may be in the same place now: read their names again."""
        if language.choice and len(language.choice.look()[0]) > 1:
            language.choice.look(True)
        language.wanted[0] = False

    def _enter(self, text):
        self._look_at_cards()
        word = text.split()[0].upper() if text.split() else ""
        files = self.basic.waiting is None and word in ("SAVE", "LOAD", "DELETE", "DIR", "AUTORUN")
        self.again = (lambda: self._enter(text)) if files else None
        self.basic.enter(text)
        self._set_typed(self.basic.prefill())

    def _ask_card(self):
        """Several cards are in and none is chosen: ask, then do it again."""
        language.wanted[0] = False
        if len(language.choice.look()[0]) > 1:
            self.open_settings(card_only=True)

    def _add_examples(self):
        """First start: copy STARTERS from the app's examples/ into the programs
        folder. Done once (remembered in settings); existing files are kept.
        Returns how many were copied."""
        store = self.prefs.store
        try:
            if not STARTERS or store is None or store.get(STARTERS_DONE):
                return 0
            import os
            here = __file__.rsplit("/", 1)[0]
            if not here.startswith("/"):
                here = "/" + here        # the badge gives apps/... without the /
            source = here + "/examples"
            try:
                os.stat(source)
            except OSError:
                return 0                 # installed without examples
            self.basic._check_dir()      # SD card chosen but not there: try next time
            try:
                os.mkdir(self.basic.dir)
            except OSError:
                pass
            added = 0
            for name in STARTERS:
                src = "%s/%s.bas" % (source, name)
                dst = "%s/%s.bas" % (self.basic.dir, name)
                try:
                    os.stat(src)
                except OSError:
                    continue
                try:
                    os.stat(dst)
                    continue             # never replace a program
                except OSError:
                    pass
                with open(src) as f:
                    text = f.read()
                with open(dst, "w") as f:
                    f.write(text)
                added += 1
            store.set(STARTERS_DONE, True)
            store.save()
            return added
        except Exception as e:           # never stop the app starting
            print("basic: examples:", repr(e))
            return 0

    # ---- the SETTINGS menu -----------------------------------------------

    def open_settings(self, card_only=False, menu=False):
        b = self.badge
        self.saved = (self.term.lines[:], self.term.scroll, self.term.cols, self.typed,
                      b.shapes[:], b.pen, (b.tx, b.ty, b.heading, b.down, b.turtle, b.hidden))
        self.setup = setup_menu.Menu(self.prefs, self._apply, language.choice, card_only,
                                     self.basic if menu else None)
        b.dirty = True

    def close_settings(self):
        b = self.badge
        lines, scroll, cols, typed, b.shapes, b.pen, turtle = self.saved
        self._set_typed(typed)
        b.tx, b.ty, b.heading, b.down, b.turtle, b.hidden = turtle
        self.term.lines = lines
        self.term.scroll = scroll if cols == self.term.cols else 0   # re-wrapped: bottom
        self.setup = self.saved = None
        b.dirty = True

    def _setup_button(self, button):
        if button.find_parent_in_group("Keyboard") is not None:
            action = SAME.get(button.name, button.name)
            action = {"ESCAPE": "BACK", "BACKSPACE": "BACK"}.get(action, action)
            if self.setup.page in ("MENU", "FILE") and self._shortcut(action):
                return
        else:
            action = None
            for kind, act in (("CANCEL", "BACK"), ("CONFIRM", "ENTER"), ("UP", "UP"),
                              ("DOWN", "DOWN"), ("LEFT", "LEFT"), ("RIGHT", "RIGHT")):
                if BUTTON_TYPES[kind] in button:
                    action = act
                    break
        if action in ("UP", "DOWN", "LEFT", "RIGHT", "ENTER", "BACK") + PAGE_KEYS:
            self._setup_key(action)

    def _setup_key(self, action):
        self.setup.key(action)
        if self.setup.done:
            again = self.again if self.setup.card_only and self.setup.chosen else None
            command = self.setup.command
            self.close_settings()
            if command:
                self._command(*command)
            if again:
                again()

    def _shortcut(self, name):
        """SQUARE run, CIRCLE list, CLOUD save, shift and CLOUD load, DIAMOND find: as if picked
        from the menu, at an empty prompt or with the menu open. True if it was one of them."""
        if name == "CLOUD" and any(n in self.held for n in ("SHIFT", "LSHIFT", "RSHIFT")):
            name = "SHIFT CLOUD"
        if name != "DIAMOND" and name not in SHORTCUTS:
            return False
        if name == "DIAMOND":
            if self.setup:
                self.close_settings()
            self._command("type", 'FIND "')
            return True
        if not self.setup:
            self.open_settings(menu=True)
        self.setup.go(*SHORTCUTS[name])
        self._setup_key("ENTER")
        return True

    def _command(self, how, text):
        """From the menu: put it on the prompt, and press ENTER or leave that to the user."""
        self.term.scroll = 0
        self._set_typed(text)
        if how == "enter":
            self._key("ENTER")

    def _repeat(self, button):
        """Is this the last button still held down, sending itself again? One press of ESC,
        ENTER, badge C or F does one thing: it doesn't go on through the next page."""
        keyboard = button.find_parent_in_group("Keyboard") is not None
        now = time.ticks_ms()
        was, at = self.pressed
        this = (keyboard, button.name)
        self.pressed = (this, now)
        return this == was and time.ticks_diff(now, at) < REPEAT_MS and (
            button.name in ("ESCAPE", "ENTER") if keyboard else
            BUTTON_TYPES["CONFIRM"] in button or BUTTON_TYPES["CANCEL"] in button)

    def _apply(self, name, value):
        """Put one setting into effect; BasicError says why it can't be."""
        b = self.badge
        if name == "size":
            self.font = setup_menu.size(value)
            self.term.resize(self.font[3], self.font[4])
        elif name == "colour":
            self.ink = setup_menu.colour(value)
        elif name == "volume":
            b.volume(value)
        elif name == "port":
            b.soundport(value)
        elif name == "pins":
            b.soundpins(*[int(p) for p in value.split(",")])
        elif name == "files":
            path = setup_menu.folder(value)
            if path == SD_DIR and not sd_mounted():
                raise BasicError("NO SD CARD")
            self.basic.dir = path
        elif name == "speed":
            b.start_speed = b.speed = value
        elif name == "cursor":
            self.cursor = value
        elif name == "test":
            b.tone(523, 150)

    def _set_typed(self, text):
        self.typed = text
        self.pos = len(text)

    def _key(self, name):
        basic = self.basic
        self.blink_from = time.ticks_ms()        # show the cursor while typing
        self.blink = 0
        name = SAME.get(name, name)
        if not (basic.running or basic.auto or self.typed) and self._shortcut(name):
            return
        if name == "ESCAPE":
            if not (basic.running or basic.auto or basic.pending or self.typed):
                self.open_settings(menu=True)
                return
            if basic.running:
                basic.brk()
            basic.auto = None
            basic.pending = None
            self._set_typed("")
            return
        if basic.running and basic.waiting is None:
            if name == "SPACE":      # keys are for INKEY$ while running
                name = " "
            if (len(name) == 1 or name in NAMED_KEYS) and len(self.keys) < 16:
                self.keys.append(name)
            return
        if name == "ENTER" and not self.typed and basic.waiting is None and self._pick():
            return
        if (name == "ENTER" and not self.typed and basic.waiting is None
                and basic.error_line in basic.program):
            n, basic.error_line = basic.error_line, None   # after an error: fix it
            self._set_typed("%d %s" % (n, basic.program[n]))
            return
        if name == "ENTER":
            text = self.typed
            self._set_typed("")
            self.term.write((text if basic.waiting else "> " + text) + "\n")
            if basic.waiting is None and text:
                self.last = text
            self._enter(text)
        elif name == "BACKSPACE":
            if self.pos:
                self.typed = self.typed[:self.pos - 1] + self.typed[self.pos:]
                self.pos -= 1
        elif name == "LEFT":
            self.pos = max(0, self.pos - 1)
        elif name == "RIGHT":
            self.pos = min(len(self.typed), self.pos + 1)
        elif name == "UP" and self.term.scroll:
            self._scroll(True, 1)                # scrolled back: a line at a time
        elif name == "DOWN" and (self.term.scroll or not self.typed):
            self._scroll(False, 1)
        elif name == "UP":
            self._set_typed(self.last)
        elif name in PAGE_KEYS:                  # shape keys: half a window
            self._scroll(name == PAGE_KEYS[0], max(1, self.term.rows // 2))
        elif name == "SPACE":
            self._type(" ")
        elif len(name) == 1:
            self._type(name)

    def _program_start(self):
        """Index in the screen's lines of the first line of the last LIST or
        FIND, else of the program's first line as last listed; None when
        neither is on the screen."""
        program = self.basic.program
        if not program:
            return None
        lines = self.term.lines
        for i in range(len(lines) - 2, -1, -1):
            head = lines[i][:6].upper()
            if head in ("> LIST", "> FIND"):
                if i + 1 < len(lines) - 1 and lines[i + 1][:1].isdigit():
                    return i + 1
                break
        first = min(program)
        text = "%d %s" % (first, program[first])
        lines = self.term.lines
        for i in range(len(lines) - 1, -1, -1):
            if lines[i] == text:
                return i
        return None

    def _scroll(self, up, n):
        """Scroll the screen. The listed program's first line and the bottom
        are the ends: past one carries on from the other."""
        t = self.term
        start = self._program_start()
        if start is None:
            t.page(up, n)
        elif up:
            at = t.selected_index()
            if at is not None and at <= start:
                t.scroll = 0                     # past the first line: to the bottom
            else:
                t.page(True, n)
                at = t.selected_index()
                if at is not None and at < start:
                    t.scroll_to(start)           # stop on the first line
        elif t.scroll == 0:
            t.scroll_to(start)                   # past the bottom: to the first line
        else:
            t.page(False, n)

    def _pick(self):
        """ENTER while scrolled back on a program line: put it on the prompt to
        change (as EDIT does). True if it did."""
        line = self.term.selected()
        if not line:
            return False
        text = line[2:] if line.startswith("> ") else line
        digits = ""
        for ch in text:
            if not ch.isdigit():
                break
            digits += ch
        if not digits or int(digits) not in self.basic.program:
            return False
        n = int(digits)
        self.term.scroll = 0
        self._set_typed("%d %s" % (n, self.basic.program[n]))
        return True

    def _type(self, c):
        if len(self.typed) < MAX_TYPED:
            self.typed = self.typed[:self.pos] + c + self.typed[self.pos:]
            self.pos += 1
            self.term.scroll = 0

    def _leave_menu(self):
        """Off the start screen to the prompt: the screen from before a
        re-offer comes back; at the first start, a READY screen."""
        self.menu = None
        if self.menu_saved:
            self.term.lines, self.term.scroll, typed, pos = self.menu_saved
            self.menu_saved = None
            self._set_typed(typed)
            self.pos = pos
        else:
            self.term.clear()
            self.term.write("READY\n")

    def _pushed(self, event):
        """Opened again from the launcher: offer the autorun program again,
        unless a program is running or a menu is already up."""
        if event.app is not self or self.menu or self.setup or self.basic.running:
            return
        name = self.basic.autorun_name()
        if not name:
            return
        self.menu_saved = (self.term.lines[:], self.term.scroll, self.typed, self.pos)
        self.menu = name
        self._set_typed("")
        self.term.write("\nENTER: RUN\n %s\nESC: PROMPT\n" % name)
        self.term.scroll = 0
        self.badge.dirty = True

    def _popped(self, event):
        if event.app is self:
            self.held.clear()

    # ---- running ---------------------------------------------------------

    def background_update(self, delta):
        self.badge.sound.pump()

    def update(self, delta):
        if self.leaving:
            self.leaving = False
            self.basic.stop()
            self.badge.close()
            self.minimise()
            return True
        start = time.ticks_ms()
        basic = self.basic
        while basic.running and basic.waiting is None:
            pc = basic.pc
            basic.step(5)
            if basic.wake is not None or (basic.pc == pc and self.badge.sound_busy()):
                break
            if time.ticks_diff(time.ticks_ms(), start) >= RUN_MS:
                break
        if language.wanted[0] and not basic.running and not self.setup:
            self._ask_card()
        self.badge.sound.pump()
        self.idle += delta
        dirty, self.badge.dirty = self.badge.dirty, False
        dirty = dirty or self.badge.anim is not None
        blink = (time.ticks_diff(time.ticks_ms(), self.blink_from) // BLINK_MS) % 2
        if blink != self.blink:
            self.blink = blink
            dirty = dirty or self._prompt()
        if dirty or self.idle >= REDRAW_MS:
            self.idle = 0
            return True
        return False

    # ---- drawing ---------------------------------------------------------

    def _draw_turtle(self, ctx, x, y, heading):
        a = math.radians(heading)
        fx, fy = math.sin(a), -math.cos(a)          # the way it faces
        ctx.rgb(1, 1, 0).begin_path()
        ctx.move_to(x + 8 * fx, y + 8 * fy)
        ctx.line_to(x - 5 * fx - 5 * fy, y - 5 * fy + 5 * fx)
        ctx.line_to(x - 5 * fx + 5 * fy, y - 5 * fy - 5 * fx)
        ctx.close_path().fill()

    def draw(self, ctx):
        ctx.save()
        ctx.rgb(0, 0, 0).rectangle(-120, -120, 240, 240).fill()
        if self.setup:
            self._draw_setup(ctx)
            ctx.restore()
            self.draw_overlays(ctx)
            return
        tx, ty, heading, growing = self.badge.pose()
        for shape in self.badge.shapes:
            r, g, b = shape[0]
            ctx.rgb(r / 255, g / 255, b / 255)
            kind = shape[1]
            if kind == "p":
                ctx.rectangle(shape[2] - 1, shape[3] - 1, 3, 3).fill()
            elif kind == "l":
                x2, y2 = (tx, ty) if shape is growing else (shape[4], shape[5])
                ctx.begin_path()
                ctx.move_to(shape[2], shape[3]).line_to(x2, y2).stroke()
            else:
                ctx.begin_path()
                ctx.arc(shape[2], shape[3], shape[4], 0, 6.2832, False).stroke()
        if self.badge.turtle and not self.badge.hidden:
            self._draw_turtle(ctx, tx, ty, heading)
        _, font_size, step, cols, rows = self.font
        cell = TEXT_WIDTH / cols                   # monospaced: one cell a character
        mono = mono_font(ctx)
        if mono:                                   # a real mono font, sized to fit
            ctx.font = mono[0]
            font_size = min(cell / mono[1], step * 1.1)
        ctx.font_size = font_size
        ctx.text_align = ctx.CENTER
        ctx.text_baseline = ctx.MIDDLE
        ctx.rgb(*self.ink)
        prompt = self._prompt()
        top = -(rows - 1) * step / 2
        # rows above and below the window carry on to the screen's edge
        extra = int((SCREEN_HALF - rows * step / 2) // step) + 1
        view = self.term.view(self.typed, prompt, self.pos, extra)
        if self.term.scroll and self.term.row_lines:   # scrolled back: the picked row
            y = top + (len(self.term.row_lines) - 1) * step
            ctx.rgb(*(v * 0.3 for v in self.ink))
            ctx.rectangle(TEXT_LEFT - 2, y - step / 2, TEXT_WIDTH + 4, step).fill()
            ctx.rgb(*self.ink)
        top -= self.term.window_at * step          # the list starts above the window
        if mono:                                   # each row in one go
            ctx.text_align = ctx.LEFT
            for i, row in enumerate(view):
                ctx.move_to(TEXT_LEFT, top + i * step).text(row)
            ctx.text_align = ctx.CENTER
        else:                                      # badge font: centre each in its cell
            for i, row in enumerate(view):
                y = top + i * step
                for c, ch in enumerate(row):
                    if ch != " ":
                        ctx.move_to(TEXT_LEFT + (c + 0.5) * cell, y).text(ch)
        top += self.term.window_at * step          # back to the window's first row
        if self.term.cursor_at and not self.blink:
            r, c = self.term.cursor_at
            row = view[r]
            ch = row[c] if c < len(row) else " "
            x = TEXT_LEFT + c * cell
            y = top + r * step
            if self.cursor == "BLOCK":
                ctx.rectangle(x, y - font_size / 2, cell, font_size).fill()
                if ch != " ":                                # the letter shows through
                    ctx.rgb(0, 0, 0).move_to(x + cell / 2, y).text(ch)
            else:
                ctx.rectangle(x, y + font_size * 0.4, cell, 2).fill()
        ctx.restore()
        self.draw_overlays(ctx)

    def _prompt(self):
        """Is the line being typed on screen?"""
        basic = self.basic
        return not self.menu and not self.setup and (
            not basic.running or basic.waiting is not None)

    def _draw_setup(self, ctx):
        menu = self.setup
        ink = self.ink
        ctx.text_baseline = ctx.MIDDLE
        ctx.text_align = ctx.CENTER
        ctx.font_size = 18
        rows = menu.rows()                             # puts menu.at right too
        wide = ctx.text_width(menu.title())
        if wide > 150:
            ctx.font_size = 18 * 150 / wide
        ctx.rgb(*ink).move_to(0, -80).text(menu.title())
        ctx.font_size = 16
        y = -50
        top = max(0, min(menu.at - 2, len(rows) - setup_menu.ROWS))
        for more, y1, y2 in ((top > 0, -66, -72), (top + setup_menu.ROWS < len(rows), 60, 66)):
            if more:                                   # there are rows above, or below
                ctx.begin_path()
                ctx.move_to(-6, y1).line_to(6, y1).line_to(0, y2).close_path().fill()
        for label, value, selected in rows[top:top + setup_menu.ROWS]:
            if selected:
                ctx.rgb(*ink).rectangle(-95, y - 11, 190, 22).fill()
                ctx.rgb(0, 0, 0)
            else:
                ctx.rgb(*ink)
            room = 176 if value != "IN USE" else 116
            wide = ctx.text_width(label)
            if menu.page in ("CARD", "LOAD", "DELETE") and wide > room:         # a long name: smaller
                ctx.font_size = 16 * room / wide
            ctx.text_align = ctx.LEFT
            ctx.move_to(-88, y).text(label)
            ctx.font_size = 16
            if value is not None:
                ctx.text_align = ctx.RIGHT
                while len(value) > 8 and ctx.text_width(label + "  " + value) > 176:
                    value = value[:-3] + ".."
                ctx.move_to(88, y).text(value)
            y += 24
        ctx.text_align = ctx.CENTER
        if menu.page == "FONT":
            ctx.font_size = self.font[1]
            ctx.rgb(*ink).move_to(0, y + 10).text("READY 10 PRINT")
        if menu.footer():
            ctx.font_size = 14
            wide = ctx.text_width(menu.footer())
            if wide > 170:
                ctx.font_size = 14 * 170 / wide
            ctx.rgb(*((1.0, 0.4, 0.3) if menu.message else ink)).move_to(0, 74).text(menu.footer())
        ctx.font_size = 12
        ctx.rgb(0.5, 0.5, 0.5).move_to(0, 92).text(menu.hint())


__app_export__ = BasicApp
