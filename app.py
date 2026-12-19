"""TildaBASIC: a tiny BASIC for the Tildagon, typed on the Keebdexpansion."""
import asyncio
import math
import time

import app
from events.input import BUTTON_TYPES, ButtonDownEvent, ButtonUpEvent
from system.eventbus import eventbus
from system.scheduler.events import RequestForegroundPopEvent

from .badge import Badge
from .basic import Interpreter
from .terminal import Terminal

RUN_MS = 30          # longest a program runs between frames
REDRAW_MS = 500      # repaint this often, e.g. after coming back to the app
MAX_TYPED = 100
NAMED_KEYS = ("ENTER", "BACKSPACE", "UP", "DOWN", "LEFT", "RIGHT")
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT")


class BasicApp(app.App):
    def __init__(self):
        super().__init__()
        self.term = Terminal()
        self.badge = Badge(self, self.term)
        self.basic = Interpreter(self.badge)
        self.typed = ""
        self.last = ""
        self.held = set()
        self.keys = []               # presses waiting for INKEY$
        self.leaving = False
        self.idle = 0
        self.menu = self.basic.autorun_name()    # start screen choice
        self.term.write("TILDAGON BASIC\n")
        if self.menu:
            self.term.write("\nENTER: RUN\n %s\nESC: PROMPT\n" % self.menu)
        else:
            self.term.write("READY\n")
        eventbus.on(ButtonDownEvent, self._down, self)
        eventbus.on(ButtonUpEvent, self._up, self)
        eventbus.on(RequestForegroundPopEvent, self._popped, self)

    # ---- input -----------------------------------------------------------

    def _names(self, button):
        names = [button.name]
        for d in DIRECTIONS:
            if BUTTON_TYPES[d] in button:
                names.append(d)
        return names

    def _up(self, event):
        for n in self._names(event.button):
            self.held.discard(n)

    def _down(self, event):
        button = event.button
        self.held.update(self._names(button))
        self.badge.dirty = True
        if self.menu:
            self._choose(button)
        elif button.find_parent_in_group("Keyboard") is not None:
            self._key(button.name)
        elif BUTTON_TYPES["CANCEL"] in button:
            if self.basic.running:
                self.basic.brk()
            elif self.basic.auto:
                self.basic.auto = None
                self.typed = ""
            else:
                self.leaving = True
        elif not self.basic.running:
            if BUTTON_TYPES["UP"] in button:
                self.term.page(True)
            elif BUTTON_TYPES["DOWN"] in button:
                self.term.page(False)

    def _choose(self, button):
        """The start screen: run the autorun program, or go to the prompt."""
        keyboard = button.find_parent_in_group("Keyboard") is not None
        name = button.name if keyboard else None
        if name == "ENTER" or (not keyboard and BUTTON_TYPES["CONFIRM"] in button):
            program, self.menu = self.menu, None
            self.term.clear()
            self.basic.start_autorun(program)
        elif name == "ESCAPE" or (not keyboard and BUTTON_TYPES["CANCEL"] in button):
            self.menu = None
            self.term.clear()
            self.term.write("READY\n")
        elif name and (len(name) == 1):
            self.menu = None                     # just start typing
            self.term.clear()
            self.term.write("READY\n")
            self._type(name)

    def _key(self, name):
        basic = self.basic
        if name == "ESCAPE":
            if basic.running:
                basic.brk()
            basic.auto = None
            self.typed = ""
            return
        if basic.running and basic.waiting is None:
            if name == "SPACE":      # keys are for INKEY$ while running
                name = " "
            if (len(name) == 1 or name in NAMED_KEYS) and len(self.keys) < 16:
                self.keys.append(name)
            return
        if name == "ENTER":
            text, self.typed = self.typed, ""
            self.term.write((text if basic.waiting else "> " + text) + "\n")
            if basic.waiting is None and text:
                self.last = text
            basic.enter(text)
            self.typed = basic.prefill()
        elif name == "BACKSPACE":
            self.typed = self.typed[:-1]
        elif name == "UP":
            self.typed = self.last
        elif name == "SPACE":
            self._type(" ")
        elif len(name) == 1:
            self._type(name)

    def _type(self, c):
        if len(self.typed) < MAX_TYPED:
            self.typed += c
            self.term.scroll = 0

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
        self.badge.sound.pump()
        self.idle += delta
        dirty, self.badge.dirty = self.badge.dirty, False
        if dirty or self.idle >= REDRAW_MS:
            self.idle = 0
            return True
        return False

    # ---- drawing ---------------------------------------------------------

    def _draw_turtle(self, ctx):
        t = self.badge
        a = math.radians(t.heading)
        fx, fy = math.sin(a), -math.cos(a)          # the way it faces
        ctx.rgb(1, 1, 0).begin_path()
        ctx.move_to(t.tx + 8 * fx, t.ty + 8 * fy)
        ctx.line_to(t.tx - 5 * fx - 5 * fy, t.ty - 5 * fy + 5 * fx)
        ctx.line_to(t.tx - 5 * fx + 5 * fy, t.ty - 5 * fy - 5 * fx)
        ctx.close_path().fill()

    def draw(self, ctx):
        ctx.save()
        ctx.rgb(0, 0, 0).rectangle(-120, -120, 240, 240).fill()
        for shape in self.badge.shapes:
            r, g, b = shape[0]
            ctx.rgb(r / 255, g / 255, b / 255)
            kind = shape[1]
            if kind == "p":
                ctx.rectangle(shape[2] - 1, shape[3] - 1, 3, 3).fill()
            elif kind == "l":
                ctx.begin_path()
                ctx.move_to(shape[2], shape[3]).line_to(shape[4], shape[5]).stroke()
            else:
                ctx.begin_path()
                ctx.arc(shape[2], shape[3], shape[4], 0, 6.2832, False).stroke()
        if self.badge.turtle:
            self._draw_turtle(ctx)
        ctx.font_size = 16
        ctx.text_align = ctx.LEFT
        ctx.text_baseline = ctx.MIDDLE
        ctx.rgb(0.3, 1.0, 0.4)
        basic = self.basic
        prompt = not self.menu and (
            not basic.running or basic.waiting is not None)
        rows = self.term.view(self.typed, prompt)
        for i, row in enumerate(rows):
            ctx.move_to(-80, -72 + i * 18).text(row)
        ctx.restore()
        self.draw_overlays(ctx)


__app_export__ = BasicApp
