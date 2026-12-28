"""The hardware half of BASIC: the `host` the interpreter calls."""
import math
import time

from events.custom import CustomEvent
from system.eventbus import eventbus
from system.patterndisplay.events import PatternDisable, PatternEnable
from system.capabilities.utils import get_running_apps_by_capability
from tildagonos import tildagonos

from .basic import BasicError
from .sound import Sound

REGISTRY = "https://tildagon.badge.emfcamp.org/capabilities/registry/"
MAX_SHAPES = 400


def colour(r, g, b):
    return tuple(max(0, min(255, int(v))) for v in (r, g, b))


def size(strip):
    n = getattr(strip, "n", None)
    return len(strip) if n is None else n


class Badge:
    def __init__(self, app, terminal):
        self.app = app
        self.term = terminal
        self.sound = Sound()
        self.shapes = []             # graphics, redrawn every frame
        self.pen = (255, 255, 255)
        self.ring = False            # have we paused the LED pattern?
        self.devices = None
        self.widths = {}
        self.dirty = True
        self.start_speed = 0       # SETTINGS > TURTLE
        self._reset_turtle()

    # ---- program life ----------------------------------------------------

    def start(self):
        self.app.keys.clear()
        self.release_ring()
        self.release_devices()
        self.shapes = []
        self.pen = (255, 255, 255)
        self._reset_turtle()
        self.dirty = True

    def finish(self):
        self.release_devices()
        self.anim = None             # a stopped program's move ends where it is going
        self.dirty = True

    def new(self):
        self.start()
        self.term.clear()

    def quiet(self):
        self.sound.close()

    def close(self):
        self.quiet()
        self.release_ring()
        self.release_devices()

    def settings(self):
        self.app.open_settings()

    def exit(self):
        self.app.leaving = True

    def out(self, text):
        self.term.write(text)
        self.dirty = True

    def column(self):
        """Where the next character goes on its screen row (for TAB)."""
        return len(self.term.lines[-1]) % self.term.cols

    def ticks_after(self, ms):
        return time.ticks_add(time.ticks_ms(), ms)

    def ticks_left(self, when):
        return time.ticks_diff(when, time.ticks_ms())

    # ---- screen ----------------------------------------------------------

    def cls(self):
        self.term.clear()
        self.shapes = []
        self._reset_turtle()
        self.dirty = True

    def ink(self, r, g, b):
        self.pen = colour(r, g, b)

    def _shape(self, *shape):
        if len(self.shapes) >= MAX_SHAPES:
            self.shapes.pop(0)
        self.shapes.append((self.pen,) + shape)
        self.dirty = True

    def plot(self, x, y):
        self._shape("p", float(x), float(y))

    def line(self, x1, y1, x2, y2):
        self._shape("l", float(x1), float(y1), float(x2), float(y2))

    def circle(self, x, y, r):
        self._shape("c", float(x), float(y), abs(float(r)))

    # ---- turtle: x right, y down, heading in degrees clockwise from up ----
    # SPEED 1-10 animates each move (the program waits for it); 0 is instant.

    def _reset_turtle(self):
        self.tx = self.ty = self.heading = 0.0
        self.down = True
        self.turtle = False          # drawn once a turtle command is used
        self.hidden = False          # HIDETURTLE holds until SHOWTURTLE
        self.speed = self.start_speed
        self.anim = None

    def _turtle(self):
        self.turtle = self.dirty = True

    def _animate(self, ms, x0, y0, h0, shape):
        """Show the last move taking ms; the program waits that long."""
        if not self.speed or ms <= 0:
            self.anim = None
            return 0
        self.anim = (time.ticks_ms(), ms, x0, y0, h0, shape)
        return ms

    def _move(self, x, y):
        x0, y0 = self.tx, self.ty
        shape = None
        if self.down:
            self._shape("l", x0, y0, x, y)
            shape = self.shapes[-1]
        self.tx, self.ty = x, y
        self._turtle()
        d = math.sqrt((x - x0) ** 2 + (y - y0) ** 2)
        return self._animate(int(d * 1000 / (30 * self.speed or 1)), x0, y0, self.heading, shape)

    def forward(self, d):
        a = math.radians(self.heading)
        return self._move(self.tx + d * math.sin(a), self.ty - d * math.cos(a))

    def back(self, d):
        return self.forward(-d)

    def right(self, degrees):
        self.heading = (self.heading + degrees) % 360
        self._turtle()
        ms = int(abs(degrees) * 1000 / (90 * self.speed or 1))
        return self._animate(ms, self.tx, self.ty, self.heading - degrees, None)

    def left(self, degrees):
        return self.right(-degrees)

    def seth(self, degrees):
        return self.right((degrees - self.heading + 180) % 360 - 180)    # the short way

    def setxy(self, x, y):
        return self._move(float(x), float(y))

    def home(self):
        ms = self.setxy(0, 0)
        self.heading = 0.0
        return ms

    def penup(self):
        self.down = False

    def pendown(self):
        self.down = True

    def showturtle(self):
        self.hidden = False
        self._turtle()

    def hideturtle(self):
        self.hidden = True
        self.dirty = True

    def turtle_speed(self, n):
        n = int(n)
        if not 0 <= n <= 10:
            raise BasicError("SPEED IS 0 TO 10")
        self.speed = n

    def pose(self):
        """Where the turtle is drawn now: x, y, heading, the line still being
        drawn (or None) and how far along it is, 0 to 1."""
        if self.anim is not None:
            start, ms, x0, y0, h0, shape = self.anim
            t = time.ticks_diff(time.ticks_ms(), start) / ms
            if t < 1:
                return (x0 + (self.tx - x0) * t, y0 + (self.ty - y0) * t,
                        h0 + (self.heading - h0) * t, shape)
            self.anim = None
        return self.tx, self.ty, self.heading, None

    # ---- the badge's own LEDs --------------------------------------------

    def led(self, n, r, g, b):
        n = int(n)
        if not 0 <= n <= 12:
            raise BasicError("LED IS 0 TO 12")
        if not self.ring:
            eventbus.emit(PatternDisable())
            self.ring = True
        for i in (range(1, 13) if n == 0 else (n,)):
            tildagonos.leds[i] = colour(r, g, b)
        tildagonos.leds.write()

    def release_ring(self):
        if self.ring:
            self.ring = False
            eventbus.emit(PatternEnable())

    # ---- hexpansion LEDs (neopixels capability) ---------------------------

    def _devices(self):
        if self.devices is None:
            self.devices = [
                d for d in get_running_apps_by_capability(REGISTRY + "neopixels/")
                if d.led_owner is None or d.led_owner is self.app
            ]
        return self.devices

    def release_devices(self):
        for d in self.devices or ():
            if d.led_owner is self.app:
                d.led_owner = None
        self.devices = None

    def _device(self, d):
        devices = self._devices()
        d = int(d)
        if not 1 <= d <= len(devices):
            raise BasicError("NO DEVICE %d" % d)
        dev = devices[d - 1]
        if dev.led_owner not in (None, self.app):
            raise BasicError("DEVICE BUSY")
        return dev

    def hcount(self):
        self.release_devices()       # look again, for hot-plugged hexpansions
        return len(self._devices())

    def hsize(self, d):
        return size(self._device(d).leds)

    def hled(self, d, n, r, g, b):
        dev = self._device(d)
        n = int(n)
        if not 1 <= n <= size(dev.leds):
            raise BasicError("NO LED %d" % n)
        dev.led_owner = self.app
        dev.leds[n - 1] = colour(r, g, b)

    def hfill(self, d, r, g, b):
        dev = self._device(d)
        dev.led_owner = self.app
        dev.leds.fill(colour(r, g, b))

    def hwidth(self, d, w):
        self._device(d)
        if int(w) < 1:
            raise BasicError("BAD WIDTH")
        self.widths[int(d)] = int(w)

    def hplot(self, d, x, y, r, g, b):
        self._device(d)
        width = self.widths.get(int(d))
        if not width:
            raise BasicError("SET HWIDTH FIRST")
        x, y = int(x), int(y)
        if not 1 <= x <= width or y < 1:
            raise BasicError("OFF THE MATRIX")
        self.hled(d, (y - 1) * width + x, r, g, b)

    def hshow(self):
        for dev in self.devices or ():
            if dev.led_owner is self.app:
                dev.leds.write()

    # ---- sound -----------------------------------------------------------

    def _check_port(self, port):
        from system.hexpansion.app import _hexpansion_manager
        other = _hexpansion_manager.hexpansion_apps.get(port)
        if other is not None and other.__class__.__name__ == "KeyboardApp":
            raise BasicError("KEYBOARD IS ON PORT %d" % port)

    def _check_player(self):
        from system.scheduler import scheduler
        for a in scheduler.apps:
            player = getattr(a, "player", None)
            if a.__class__.__name__ == "AudioPlayerApp" and getattr(player, "i2s", None):
                raise BasicError("SOUND BUSY")

    def sound_busy(self):
        return self.sound.busy()

    def tone(self, freq, ms):
        self._check_port(self.sound.port)
        self._check_player()
        try:
            self.sound.tone(freq, ms)
        except Exception as e:
            print("basic: sound:", repr(e))
            self.sound.close()
            raise BasicError("NO SOUND")

    def volume(self, n):
        self.sound.volume = max(0, min(10, int(n)))

    def soundport(self, port):
        port = int(port)
        if not 1 <= port <= 6:
            raise BasicError("PORT IS 1 TO 6")
        self._check_port(port)
        self.sound.configure(port=port)

    def soundpins(self, bclk, ws, data):
        pins = (int(bclk), int(ws), int(data))
        if len(set(pins)) != 3 or not all(1 <= p <= 4 for p in pins):
            raise BasicError("PINS ARE 3 OF 1 TO 4")
        self.sound.configure(pins=pins)

    # ---- inputs, haptics, position ----------------------------------------

    def inkey(self):
        return self.app.keys.pop(0) if self.app.keys else ""

    def button(self, name):
        return 1 if str(name).upper() in self.app.held else 0

    def _tilt(self, axis):
        import imu
        return imu.acc_read()[axis]

    def tiltx(self):
        return self._tilt(0)

    def tilty(self):
        return self._tilt(1)

    def buzz(self, ms):
        data = {"effect": "click"}
        if ms is not None:
            data = {"effect": "continuous", "duration": max(0, min(int(ms), 5000))}
        eventbus.emit(CustomEvent("haptic", data))

    def _gps(self):
        for a in get_running_apps_by_capability(REGISTRY + "position/"):
            if a.position:
                return a
        return None

    def gpsfix(self):
        return 0 if self._gps() is None else 1

    def _position(self, attr, index=None):
        a = self._gps()
        value = None if a is None else getattr(a, attr)
        if value is None:
            raise BasicError("NO GPS DATA")
        return value if index is None else value[index]

    def lat(self):
        return self._position("position", 0)

    def lon(self):
        return self._position("position", 1)

    def speed_kn(self):
        return self._position("speed")

    def bearing(self):
        return self._position("bearing")
