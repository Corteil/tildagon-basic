"""Run on a PC: python3 tests/test_basic.py"""
import os
import sys
import tempfile
import time
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---- fake badge modules --------------------------------------------------
now = [0]
def ticks():
    now[0] += 1
    return now[0]


time.ticks_ms = ticks
time.ticks_add = lambda a, b: a + b
time.ticks_diff = lambda a, b: a - b


def module(name, **items):
    m = types.ModuleType(name)
    m.__dict__.update(items)
    sys.modules[name] = m
    return m


events = []
devices = []


class Strip:
    def __init__(self, n):
        self.n, self.px, self.writes = n, [(0, 0, 0)] * n, 0

    def __setitem__(self, i, v):
        self.px[i] = v

    def fill(self, v):
        self.px = [v] * self.n

    def write(self):
        self.writes += 1


class Device:
    def __init__(self, n):
        self.leds, self.led_owner = Strip(n), None


class Ring(dict):
    def write(self):
        pass


class Btn:
    def __init__(self, name, group, parents=()):
        self.name, self.group, self.parents = name, group, list(parents)

    def __eq__(self, o):
        return (self.name, self.group) == (o.name, o.group)

    def __hash__(self):
        return hash((self.name, self.group))

    def __contains__(self, other):
        return other == self or any(other == p for p in self.parents)

    def find_parent_in_group(self, group):
        return self if self.group == group else None


TYPES = {n: Btn(n, "System") for n in ("UP", "DOWN", "LEFT", "RIGHT", "CANCEL", "CONFIRM")}


class Ev:
    def __init__(self, button=None, app=None):
        self.button, self.app = button, app


class App:
    def __init__(self):
        self.overlays = []

    def minimise(self):
        events.append("minimise")

    def draw_overlays(self, ctx):
        pass


class Bus:
    def on(self, *a):
        pass

    def emit(self, e):
        events.append(e)


class Custom:
    def __init__(self, type, data):
        self.type, self.data = type, data


manager = types.SimpleNamespace(hexpansion_apps={})
module("app", App=App)
module("events")
module("events.custom", CustomEvent=Custom)
module("events.input", BUTTON_TYPES=TYPES, ButtonDownEvent=Ev, ButtonUpEvent=Ev)
module("system")
module("system.eventbus", eventbus=Bus())
module("system.patterndisplay")
module("system.patterndisplay.events", PatternDisable=type("Off", (), {}),
       PatternEnable=type("On", (), {}))
module("system.scheduler", scheduler=types.SimpleNamespace(apps=[]))
module("system.scheduler.events", RequestForegroundPopEvent=Ev, RequestForegroundPushEvent=Ev)
module("system.capabilities")
module("system.capabilities.utils",
       get_running_apps_by_capability=lambda c: devices if "neopixels" in c else [])
module("system.hexpansion")
module("system.hexpansion.app", _hexpansion_manager=manager)
module("tildagonos", tildagonos=types.SimpleNamespace(leds=Ring()))
module("imu", acc_read=lambda: (1.5, -2.0, 9.8))

pkg = module("tb")
pkg.__path__ = [ROOT]
from tb.basic import Interpreter, note_freq          # noqa: E402
from tb.app import BasicApp                          # noqa: E402


class Amp:
    def __init__(self):
        self.bytes = 0

    def write(self, b):
        self.bytes += len(b)

    def deinit(self):
        pass


def new():
    a = BasicApp()
    a.basic.dir = tempfile.mkdtemp() + "/basic"
    a.badge.sound._open = lambda port, pins: Amp()
    a.term.clear()
    return a


def type_line(a, text):
    for c in text:
        name = {" ": "SPACE"}.get(c, c.upper())
        a._down(Ev(Btn(name, "Keyboard")))
        a._up(Ev(Btn(name, "Keyboard")))
    a._down(Ev(Btn("ENTER", "Keyboard", [TYPES["CONFIRM"]])))
    a._up(Ev(Btn("ENTER", "Keyboard", [TYPES["CONFIRM"]])))


def finish(a, limit=10000):
    for _ in range(limit):
        if not a.basic.running or a.basic.waiting:
            return
        a.update(10)
        now[0] += 10
    raise AssertionError("program did not stop")


def run(program, a=None):
    a = a or new()
    for row in program.strip().split("\n"):
        a.basic.enter(row.strip())
    a.term.clear()
    a.basic.enter("RUN")
    finish(a)
    return a


def out(a):
    return "\n".join(a.term.lines).strip()


def test_maths():
    for expr, want in (("7/2", "3.5"), ("8/2", "4"), ("2+3*4", "14"), ("-2^2", "-4"),
                       ("2^10", "1024"), ("10 MOD 3", "1"), ("INT(-1.5)", "-2"),
                       ("SQR(16)", "4"), ("PI", "3.14159"), ("(1<2) AND NOT 0", "1"),
                       ("0.1+0.2", "0.3")):
        assert out(run("10 PRINT " + expr)) == want, expr
    assert "MATHS" in out(run("10 PRINT 9^9^9"))
    assert "ZERO" in out(run("10 PRINT 1/0"))
    a = new()
    a.basic.enter("PRINT .")
    assert "BAD NUMBER" in out(a)


def test_flow():
    assert out(run('''
        10 score = 0 : FOR i = 1 TO 5
        20 GOSUB 100
        30 NEXT i
        40 PRINT "T="; Score
        50 END
        100 score = score + i : RETURN''')) == "T=15"
    assert out(run('''
        10 X=1
        20 IF X=2 THEN PRINT "NO" : PRINT "NO"
        30 IF X=1 THEN 50
        40 PRINT "NO"
        50 PRINT "YES"''')) == "YES"
    assert out(run("10 FOR I=5 TO 1\n20 PRINT I\n30 NEXT\n40 PRINT 9")) == "9"
    assert out(run("10 FOR X=0 TO 0.3 STEP 0.1\n20 N=N0\n30 NEXT", new())).startswith("?UNKNOWN N0")
    assert out(run("10 C=0\n20 FOR X=0 TO 0.3 STEP 0.1\n30 C=C+1\n40 NEXT\n50 PRINT C")) == "4"
    assert out(run("10 GOTO 99")) == "?NO LINE 99 IN 10"


def test_input_and_break():
    a = run('10 INPUT "N"; N, M\n20 PRINT N*M')
    type_line(a, "6,x")
    type_line(a, "7")
    finish(a)
    assert out(a).endswith("42"), out(a)
    a = new()
    type_line(a, "10 goto 10")
    type_line(a, "run")
    for _ in range(3):
        a.update(10)
    assert a.basic.running
    a._down(Ev(Btn("ESCAPE", "Keyboard", [TYPES["CANCEL"]])))
    assert not a.basic.running and "BREAK IN 10" in out(a) and not a.leaving
    a._down(Ev(Btn("F", "Frontboard", [TYPES["CANCEL"]])))
    a.update(10)
    assert events[-1] == "minimise"


def test_files():
    a = new()
    for row in ('10 PRINT "HI"', "20 END", "SAVE DEMO", "NEW", "LOAD DEMO", "LIST", "DIR"):
        a.basic.enter(row)
    assert '10 PRINT "HI"' in out(a) and "DEMO" in out(a), out(a)
    a.basic.enter("LOAD ../X")
    assert out(a).endswith("?BAD NAME")


def test_delete():
    a = new()
    for row in ('10 PRINT "HI"', "SAVE GONE", "SAVE KEEP", "AUTORUN GONE"):
        a.basic.enter(row)
    a.term.clear()
    a.basic.enter("delete gone")
    assert out(a) == "DELETED" and a.basic.autorun_name() is None, out(a)
    assert a.basic.program                       # memory is left alone
    a.term.clear()
    for row in ("DIR", "DELETE GONE", "DELETE ../KEEP", "DELETE"):
        a.basic.enter(row)
    assert out(a) == "FLASH:\nKEEP\n?NOT FOUND\n?BAD NAME\n?BAD NAME", out(a)
    a.basic.enter("AUTORUN KEEP")
    a.basic.enter("SAVE OTHER")
    a.basic.enter("DELETE OTHER")
    assert a.basic.autorun_name() == "KEEP"      # only its own AUTORUN goes


def test_leds():
    devices[:] = [Device(64)]
    a = run('''
        10 PRINT HCOUNT; " "; HSIZE(1)
        20 HWIDTH 1,8
        30 HPLOT 1,2,3,255,0,300
        40 HSHOW
        50 LED 1,9,9,9''')
    assert out(a) == "1 64", out(a)
    assert devices[0].leds.px[17] == (255, 0, 255) and devices[0].leds.writes == 1
    assert devices[0].led_owner is None and a.badge.ring
    devices[0].led_owner = "someone else"
    assert out(run("10 PRINT HCOUNT")) == "0"
    devices[:] = []


def test_sound():
    assert round(note_freq("A4")) == 440 and round(note_freq("C#5")) == 554
    a = run('10 NOTE "C4",100\n20 TONE 440,100\n30 BEEP\n40 PRINT "OK"')
    assert out(a) == "OK"
    manager.hexpansion_apps[2] = type("KeyboardApp", (), {})()
    assert "KEYBOARD IS ON PORT 2" in out(run("10 BEEP")).replace("\n", "")
    assert out(run('10 SOUNDPORT 3\n20 SOUNDPINS 2,3,4\n30 BEEP\n40 PRINT "OK"')) == "OK"
    manager.hexpansion_apps.clear()
    assert "PINS" in out(run("10 SOUNDPINS 1,1,2"))


def test_extras():
    a = run('10 PRINT TILTX; " "; GPSFIX\n20 BUZZ 100\n30 INK 255,0,0\n40 LINE 0,0,10,10')
    assert out(a) == "1.5 0" and len(a.badge.shapes) == 1
    assert any(getattr(e, "type", "") == "haptic" for e in events)
    assert "NO GPS" in out(run("10 PRINT LAT"))
    assert "BAD VARIABLE" in out(run("10 LET LED = 1"))


def test_turtle():
    a = run("10 FOR I=1 TO 4\n20 FD 50\n30 RT 90\n40 NEXT")
    assert len(a.badge.shapes) == 4 and a.badge.turtle
    assert abs(a.badge.tx) < 1e-6 and abs(a.badge.ty) < 1e-6
    assert a.badge.heading == 0
    a = run("10 PENUP : SETXY 10,20 : PENDOWN : LT 90 : FD 5")
    assert len(a.badge.shapes) == 1 and round(a.badge.tx) == 5
    a.draw(Ctx())


def test_hide_turtle():
    a = run("10 HIDETURTLE\n20 FD 50 : RT 90 : SETXY 5,5 : HOME")
    assert a.badge.turtle and a.badge.hidden            # stays hidden while drawing
    a = run("10 HIDETURTLE : FD 5 : SHOWTURTLE : FD 5")
    assert not a.badge.hidden
    a = run("10 HIDETURTLE : FD 5 : CLS : FD 5")
    assert not a.badge.hidden                           # CLS starts afresh
    a.draw(Ctx())


def test_turtle_speed():
    a = new()
    a.basic.enter("10 SPEED 5 : FD 150 : RT 90")       # 150 px a second: 1000 ms
    a.basic.enter("RUN")
    a.basic.step(5)
    assert a.basic.running and a.badge.anim and a.basic.wake is not None
    x, y, h, growing = a.badge.pose()
    assert growing is a.badge.shapes[-1] and -150 < y <= 0, (x, y)
    assert a.update(10)                                 # redraws while it moves
    a.draw(Ctx())
    finish(a)
    assert round(a.badge.ty) == -150 and a.badge.heading == 90
    assert a.badge.pose()[3] is None                    # done
    a = run("10 SPEED 0 : FD 10")
    assert a.badge.anim is None
    assert "SPEED IS 0 TO 10" in out(run("10 SPEED 11"))
    assert a.badge.speed == 0 and out(run("10 PRINT SPEED_KN")) != ""


def test_speed_does_not_block():
    a = new()
    a.basic.enter("10 SPEED 1 : FD 1000")              # 30 px a second: about 33 s
    a.basic.enter("RUN")
    calls = []
    real = a.basic.step
    a.basic.step = lambda n: calls.append(n) or real(n)
    for _ in range(50):                                 # 50 frames, each one quick
        t0 = now[0]
        a.update(10)
        assert now[0] - t0 < 8, "update held the badge"     # fake clock: +1 a read
        now[0] += 10
    assert a.basic.running and a.basic.wake is not None and a.basic.pc == 2
    assert len(calls) <= 51                             # one look per frame, no spinning
    a._down(Ev(Btn("ESCAPE", "Keyboard", [TYPES["CANCEL"]])))
    assert not a.basic.running and a.badge.anim is None


def test_strings():
    a = run('10 A$ = "BRI" + "AN"\n20 A = LEN(A$)\n30 B$ = LEFT$(A$,2) + MID$(A$,3,2) + RIGHT$(A$,1)\n'
            '40 IF B$ = A$ THEN C$ = "SAME"\n50 NOTE "A4", 10')
    v = a.basic.vars
    assert v["A$"] == "BRIAN" and v["A"] == 5 and v["B$"] == "BRIAN" and v["C$"] == "SAME"
    a.basic.waiting = [("N", None), ("S$", None)]
    a.basic.enter("3, HI, THERE")
    assert a.basic.vars["N"] == 3 and a.basic.vars["S$"] == "HI, THERE"
    for bad in ('A = "X"', 'A$ = 1', 'PRINT "A" * 3', 'PRINT "A" + 1', 'PRINT 1 = "1"',
                'IF "A" THEN END', 'PRINT -"A"', 'PRINT 2 ^ "A"', 'CLS : PLOT "1",2'):
        a = run("10 " + bad)
        assert "MISMATCH" in out(a), (bad, out(a))


def test_conversions():
    a = run('10 A$ = "N" + STR$(2.5)\n20 B = VAL("-12") + VAL(" 1.5 ") + VAL("CAT") + VAL("")\n30 C$ = STR$(8/2)')
    v = a.basic.vars
    assert v["A$"] == "N2.5" and v["B"] == -10.5 and v["C$"] == "4", v
    assert "MISMATCH" in out(run('10 PRINT STR$("1")'))
    assert "MISMATCH" in out(run('10 PRINT VAL(1)'))


def test_data():
    a = run('10 READ A$, N, M\n20 DATA "CAVE", 3, -2.5\n30 DIM R$(2)\n40 READ R$(1), R$(2)\n'
            '50 DATA "HALL", "A:B"')
    v = a.basic.vars
    assert v["A$"] == "CAVE" and v["N"] == 3 and v["M"] == -2.5, v
    assert a.basic.arrays["R$"][1][1:] == ["HALL", "A:B"], a.basic.arrays["R$"]
    a = run("10 FOR I=1 TO 3 : READ X : PRINT X; : NEXT\n20 RESTORE : READ Y : RESTORE 50 : READ Z\n"
            "30 PRINT Y; Z\n40 DATA 1,2\n50 DATA 9")
    assert out(a) == "12919", out(a)
    for bad, msg in (("10 READ A, B\n20 DATA 1", "?OUT OF DATA IN 10"),
                     ("10 READ A\n20 DATA 1,", "?BAD DATA IN 20"),
                     ("10 READ A\n20 DATA X", "?BAD DATA IN 20"),
                     ("10 READ A\n20 DATA -\"T\"", "?BAD DATA IN 20"),
                     ('10 READ A\n20 DATA "T"', "?TYPE MISMATCH IN 10"),
                     ("10 RESTORE 99", "?NO LINE 99 IN 10")):
        assert out(run(bad)) == msg, (bad, out(run(bad)))


def test_case_and_instr():
    a = run('10 PRINT INSTR("GET LAMP", " "); INSTR(4, "ABCABC", "C"); INSTR("AB", "Z");'
            ' INSTR(9, "AB", "A")\n20 PRINT UPPER$("go North"); LOWER$("LAMP")')
    assert out(a) == "4600\nGO NORTHlamp", out(a)
    assert "BAD POSITION" in out(run('10 PRINT INSTR(0, "A", "A")'))
    assert "MISMATCH" in out(run('10 PRINT UPPER$(1)'))


def test_limits():
    a = new()
    for n in range(1, 2001):
        a.basic.enter("%d X=%d" % (n, n))
    assert len(a.basic.program) == 2000 and "PROGRAM FULL" not in out(a)
    a.basic.enter("2001 END")
    assert out(a).endswith("?PROGRAM FULL"), out(a)[-40:]
    import tb.basic as tbb
    real = tbb.tokenize
    def full(text):
        raise MemoryError
    tbb.tokenize = full
    try:
        a.term.clear()
        a.basic.enter("RUN")
    finally:
        tbb.tokenize = real
    assert out(a) == "?OUT OF MEMORY" and not a.basic.running, out(a)


def test_edit_and_cursor():
    a = new()
    a.basic.enter('20 PRINT "HELO"')
    for c in "EDIT 20":
        a._key("SPACE" if c == " " else c)
    a._key("ENTER")
    assert a.typed == '20 PRINT "HELO"' and a.pos == len(a.typed)
    a._key("LEFT")
    a._key("LEFT")                               # cursor before the O
    a._key("L")                                  # typed in the middle
    assert a.typed == '20 PRINT "HELLO"' and a.pos == 14
    a._key("LEFT")
    a._key("LEFT")                               # cursor just after the E
    a._key("BACKSPACE")                          # deletes the E before the cursor
    assert a.typed == '20 PRINT "HLLO"' and a.pos == 11
    for _ in range(30):
        a._key("RIGHT")                          # stops at the end
    assert a.pos == len(a.typed)
    a._key("ENTER")
    assert a.basic.program[20] == 'PRINT "HLLO"'
    a.term.clear()
    a.basic.enter("EDIT 99")
    assert out(a) == "?NO LINE 99"
    a.basic.enter("EDIT 20")
    a._set_typed(a.basic.prefill())
    a._key("ESCAPE")                             # ESC: line left as it was
    assert a.typed == "" and a.basic.program[20] == 'PRINT "HLLO"'

    # where the cursor shows, including on a wrapped line
    t = a.term
    t.clear()
    t.write("> X\n")
    rows = t.view("ABCDEFGHIJKLMNOPQRSTUV", True, 20)       # 18 columns: wraps
    assert rows[-2:] == ["ABCDEFGHIJKLMNOPQR", "STUV "] and t.cursor_at == (len(rows) - 1, 2)
    t.view("AB", True)
    assert t.cursor_at[1] == 2                              # at the end by default
    t.view("AB", False)
    assert t.cursor_at is None                              # not at a prompt


def test_cursor_flash():
    a = new()
    a.update(10)
    assert a.blink == 0
    now[0] += 600                                # half a second on: hidden
    assert a.update(10) and a.blink == 1
    a.draw(Ctx())
    a._key("A")                                  # typing shows it again
    assert a.blink == 0
    a.cursor = "BLOCK"
    a.draw(Ctx())
    a.basic.enter("10 GOTO 10")
    a.basic.enter("RUN")
    a.update(10)
    now[0] += 600
    a.update(10)
    assert not a._prompt()                       # running: no cursor to flash


def test_monospaced():
    a = new()
    a.term.clear()
    a.basic.enter('PRINT "IWIW"')
    finish(a)
    a._set_typed("MI")
    a.pos = 1                                    # cursor on the I
    a.cursor = "BLOCK"
    a.blink = 0
    d = DrawLog()
    a.draw(d)
    cols = a.font[3]
    cell = 160 / cols
    rows = {}
    for x, y, ch in d.texts:
        rows.setdefault(y, []).append((x, ch))
    by_text = {"".join(ch for _x, ch in sorted(r)): sorted(r) for r in rows.values()}
    row = by_text["IWIW"]
    xs = [x for x, _ch in row]
    assert all(abs((xs[k + 1] - xs[k]) - cell) < 1e-9 for k in range(3)), xs
    assert abs(xs[0] - (-80 + cell / 2)) < 1e-9          # first column centred in its cell
    block = [r for r in d.rects if r[2] == cell]
    assert len(block) == 1                                 # one cell wide, whatever the letter
    typed = [r for k, r in by_text.items() if k.startswith("M")][0]   # the line being typed
    m_x = [x for x, ch in typed if ch == "M"][0]
    assert abs(block[0][0] - (m_x + cell / 2)) < 1e-9    # the cell after M: on the I
    a.cursor = "LINE"
    a._set_typed("W")
    d = DrawLog()
    a.draw(d)
    assert [r for r in d.rects if r[3] == 2][0][2] == cell


def prog(lines):
    a = new()
    for line in lines:
        a.basic.enter(line)
    a.term.clear()
    a.basic.enter("RUN")
    finish(a)
    return a


def test_tab_spc():
    a = prog(['10 PRINT "A";TAB(5);"B"', '20 PRINT SPC(3);"C"',
              '30 PRINT "ABCDEFG";TAB(2);"D"', '40 PRINT TAB(4)', '50 PRINT "E"'])
    assert out(a) == "A    B\n   C\nABCDEFG\n  D\n    \nE", repr(out(a))
    a = prog(["10 PRINT TAB(-1)"])
    assert "BAD TAB" in out(a)
    a = prog(["10 X = TAB(3)"])
    assert "SYNTAX ERROR" in out(a)                     # only in PRINT


def test_renum():
    a = new()
    for line in ['5 REM GOTO 7', '7 IF X THEN 30 ELSE 12', '12 GOSUB 30 : RESTORE 31',
                 '30 PRINT "GOTO 7" : GOTO 999', '31 DATA 1']:
        a.basic.enter(line)
    a.term.clear()
    a.basic.enter("RENUM")
    assert out(a) == "RENUMBERED"
    assert a.basic.listing() == ['10 REM GOTO 7', '20 IF X THEN 40 ELSE 30',
                                 '30 GOSUB 40 : RESTORE 50',
                                 '40 PRINT "GOTO 7" : GOTO 999', '50 DATA 1'], a.basic.listing()
    a.basic.enter("RENUM 100, 5")
    assert sorted(a.basic.program) == [100, 105, 110, 115, 120]
    assert a.basic.program[105] == "IF X THEN 115 ELSE 110"
    a.term.clear()
    a.basic.enter("RENUM 99990, 10")
    assert out(a) == "?BAD RENUM" and 100 in a.basic.program


def test_procs():
    a = prog(['10 PROC HELLO', '20 PROC HELLO', '30 END',
              '40 DEF PROC HELLO', '50 PRINT "HI"', '60 ENDPROC'])
    assert out(a) == "HI\nHI", repr(out(a))
    a = prog(['10 DEF PROC A : PRINT "A" : PROC B : ENDPROC',      # one line, nested
              '20 DEF PROC B', '30 PRINT "B"', '40 ENDPROC',
              '50 PROC A', '60 PRINT "END"'])
    assert out(a) == "A\nB\nEND", repr(out(a))                     # DEFs are gone round
    a = prog(['10 PROC NOPE'])
    assert "NO PROC NOPE" in out(a)
    a = prog(['10 ENDPROC'])
    assert "ENDPROC WITHOUT PROC" in out(a)
    a = prog(['10 GOSUB 30', '20 END', '30 ENDPROC'])
    assert "ENDPROC WITHOUT PROC" in out(a)
    a = prog(['10 DEF PROC X', '20 PRINT 1'])
    assert "NO ENDPROC" in out(a)
    a = prog(['10 DEF PROC X : ENDPROC', '20 DEF PROC X : ENDPROC'])
    assert "TWICE" in out(a)
    a = prog(['10 DEF PROC R', '20 PROC R', '30 ENDPROC', '40 PROC R'])
    assert "PROC TOO DEEP IN 20" in out(a)
    a = prog(['10 DEF X', '20 END'])
    assert "BAD DEF" in out(a)


def test_rows_past_window():
    a = new()
    t = a.term
    t.clear()
    for k in range(30):
        t.write("L%d\n" % k)
    rows = t.view("", True, None, 3)                 # at the bottom: 3 extra above only
    assert t.window_at == 3 and len(rows) == t.rows + 3
    assert rows[t.window_at] == "L%d" % (31 - t.rows)
    t.scroll = 5                                     # paged back: rows below come too
    rows = t.view("", True, None, 3)
    assert t.window_at == 3 and len(rows) == t.rows + 6
    t.scroll = 0
    assert t.view("", True, None, 0) == t.view("", True)   # extra 0: as before
    a.term.clear()
    a.term.write("ONE\n")                            # short screen: nothing above
    rows = t.view("", True, None, 3)
    assert t.window_at == 0 and rows[0] == "ONE"
    # drawn: the window stays put, extra rows go on past it
    for k in range(30):
        t.write("R%d\n" % k)
    d = DrawLog()
    a.draw(d)
    _, size, step, cols, nrows = a.font
    top = -(nrows - 1) * step / 2
    ys = sorted({y for x, y, ch in d.texts})
    assert min(ys) < top - step / 2                  # rows above the window
    assert any(abs(y - top) < 1e-9 for y in ys)      # the window's first row in place
    assert min(ys) > -120 - step                     # but not far off the screen


def test_scroll_and_pick():
    a = new()
    for n in range(10, 310, 10):
        a.basic.enter('%d PRINT "LINE %d"' % (n, n))
    a.term.clear()
    a.basic.enter("LIST")
    finish(a)
    t = a.term
    half = t.rows // 2
    a._key("TRIANGLE")                               # page up: half a window
    assert t.scroll == half
    a._key("UP")                                     # scrolled: UP is a line, not recall
    assert t.scroll == half + 1 and a.typed == ""
    a._key("DOWN")
    a._key("CROSS")                                  # page down
    assert t.scroll == 0
    a._key("TRIANGLE")
    picked = t.selected()
    n = int(picked.split()[0])
    d = DrawLog()
    a.draw(d)                                        # the picked row is highlighted
    assert any(r[2] == 164 for r in d.rects)
    a._key("ENTER")                                  # ENTER: that line to change
    assert t.scroll == 0 and a.typed == '%d PRINT "LINE %d"' % (n, n)
    a._set_typed("")
    t.write("> RUN\nHELLO\n")
    a._key("TRIANGLE")
    while t.selected() and t.selected()[:1].isdigit():
        a._key("DOWN")
    a._key("ENTER")                                  # not a program line: nothing to pick
    assert a.typed == ""
    a._key("X")                                      # typing goes back to the bottom
    assert t.scroll == 0 and a.typed == "X"
    a._set_typed("")
    a._key("UP")                                     # at the bottom: UP recalls again
    assert a.typed == a.last


def test_scroll_ends():
    a = new()
    for n in range(1, 151):
        a.basic.enter("%d REM %d" % (n, n))
    a.term.clear()
    a.basic.enter("LIST")
    finish(a)
    t = a.term
    assert "1 REM 1" in t.lines and "150 REM 150" in t.lines, t.lines[:3]   # nothing lost
    for _ in range(200):
        a._key("TRIANGLE")
        if t.selected() == "1 REM 1":
            break
    assert t.selected() == "1 REM 1"                 # the first line can be picked
    first = t.lines[0]
    for _ in range(5):                               # up to the very first line
        if t.selected() == first:
            break
        a._key("UP")
    assert t.selected() == first
    a._key("UP")                                     # past the top: round to the bottom
    assert t.scroll == 0
    a._key("DOWN")                                   # past the bottom: round to the top
    assert t.selected() == first
    for _ in range(5):
        if t.selected() == "1 REM 1":
            break
        a._key("DOWN")
    assert t.selected() == "1 REM 1"
    a._key("ENTER")
    assert a.typed == "1 REM 1"


def test_scroll_program_ends():
    a = new()
    t = a.term
    for k in range(40):                              # older text above the listing
        t.write("OLD %d\n" % k)
    for n in range(10, 610, 10):
        a.basic.enter("%d REM LINE %d" % (n, n))
    t.write("> LIST\n")
    a.basic.enter("LIST")
    finish(a)
    t.write("> LIST\n")                              # listed twice: the last one counts
    a.basic.enter("LIST")
    finish(a)
    last = len(t.lines) - 1 - t.lines[::-1].index("10 REM LINE 10")
    a._key("DOWN")                                   # bottom: straight to the first line
    assert t.selected() == "10 REM LINE 10" and t.selected_index() == last
    a._key("UP")                                     # past the first line: the bottom
    assert t.scroll == 0
    for _ in range(100):                             # paging up stops on the first line
        a._key("TRIANGLE")
        if t.selected() == "10 REM LINE 10":
            break
    assert t.selected_index() == last
    a._key("TRIANGLE")                               # and then goes round
    assert t.scroll == 0
    a._key("CROSS")
    assert t.selected_index() == last
    a._key("ENTER")
    assert a.typed == "10 REM LINE 10"


def test_repeat_while():
    assert out(prog(["10 I=0", "20 REPEAT", "30 I=I+1 : PRINT I;",
                     "40 UNTIL I=3"])) == "123"
    assert out(prog(["10 REPEAT : PRINT \"A\"; : UNTIL TRUE"])) == "A"   # runs once
    assert out(prog(["10 I=0", "20 WHILE I<3", "30 PRINT I;", "40 I=I+1",
                     "50 WEND", "60 PRINT \"E\""])) == "012E"
    assert out(prog(["10 WHILE FALSE", "20 PRINT \"NO\"", "30 WHILE 1",
                     "40 WEND", "50 WEND", "60 PRINT \"E\""])) == "E"    # skips nested
    assert out(prog(["10 I=0 : WHILE I<2 : J=0 : REPEAT : PRINT I;J; : J=J+1",
                     "20 UNTIL J=2 : I=I+1 : WEND"])) == "00011011"
    # GOTO back to the top of a loop many times: no stack build-up
    assert out(prog(["10 N=0", "20 REPEAT", "30 N=N+1", "40 IF N<50 THEN 20",
                     "50 UNTIL TRUE : PRINT N"])) == "50"
    assert out(prog(["10 UNTIL 1"])) == "?UNTIL WITHOUT REPEAT IN 10"
    assert out(prog(["10 WEND"])) == "?WEND WITHOUT WHILE IN 10"
    assert out(prog(["10 WHILE 0", "20 PRINT 1"])) == "?WHILE WITHOUT WEND IN 10"
    assert out(prog(["10 REPEAT : GOSUB 20", "20 REPEAT : GOTO 10"])).startswith("?")


def test_on_goto():
    assert out(prog(["10 FOR I=0 TO 4", "20 ON I GOTO 100, 200,300", "30 PRINT \"-\";",
                     "40 NEXT : END", "100 PRINT \"A\"; : GOTO 40",
                     "200 PRINT \"B\"; : GOTO 40", "300 PRINT \"C\"; : GOTO 40"])) \
        == "-ABC-"                                   # 0 and 4: carry on
    assert out(prog(["10 ON 2 GOSUB 100,200", "20 PRINT \"E\" : END",
                     "100 PRINT \"A\" : RETURN", "200 PRINT \"B\"; : RETURN"])) == "BE"
    assert out(prog(["10 ON 1 PRINT 1"])).startswith("?ON n GOTO OR GOSUB")
    assert out(prog(["10 ON 1 GOTO 99"])) == "?NO LINE 99 IN 10"
    a = new()                                        # RENUM changes every number
    for row in ("1 ON X GOTO 5, 7,9", "5 END", "7 END", "9 ON X GOSUB 5 , 7"):
        a.basic.enter(row)
    a.basic.renum()
    assert a.basic.program[10] == "ON X GOTO 20, 30,40", a.basic.program
    assert a.basic.program[40] == "ON X GOSUB 20 , 30"


def test_time():
    a = new()
    t0 = now[0]
    a.basic.enter("TIME = 0")
    now[0] += 1234
    a.term.clear()
    a.basic.enter("PRINT TIME")
    finish(a)
    assert out(a) == "123", out(a)                   # hundredths
    a.term.clear()
    a.basic.enter("TIME = 500 : PRINT TIME")
    finish(a)
    assert out(a) == "500"
    a = prog(["10 T=TIME : WAIT 300 : PRINT TIME-T >= 30"])
    assert out(a) == "1"
    a = new()
    a.basic.enter("10 TIME = 1")
    a.basic.enter("20 PRINT TIME")
    a.basic.enter("RUN")
    finish(a)
    assert out(a).endswith("1")
    a.term.clear()
    a.basic.enter("TIME = 1 : TIME = 2 : LET TIME = 3")
    finish(a)
    assert out(a).startswith("?"), out(a)            # not a variable


def test_exit():
    a = new()
    type_line(a, "EXIT")                             # at the prompt
    finish(a)
    assert a.leaving
    del events[:]
    a.update(10)
    assert events[-1] == "minimise" and not a.leaving
    a = new()                                        # in a program, after its output
    a.basic.enter('10 PRINT "BYE"')
    a.basic.enter("20 EXIT")
    a.basic.enter('30 PRINT "NO"')
    a.basic.enter("RUN")
    a.update(10)
    assert a.leaving and not a.basic.running and "NO" not in out(a)
    a = new()
    a.basic.enter("EXIT 1")
    finish(a)
    assert not a.leaving and "SYNTAX" in out(a)


def test_find():
    a = new()
    for row in ('10 PRINT "A TORCH"', "20 T=1", '30 PRINT "torch here"', "40 END"):
        a.basic.enter(row)
    a.term.clear()
    a.basic.enter('FIND "TORCH"')                    # any case
    assert out(a) == '10 PRINT "A TORCH"\n30 PRINT "torch here"', out(a)
    a.term.clear()
    a.basic.enter('FIND "LAMP"')
    assert out(a) == "NOT FOUND"
    for bad in ("FIND", "FIND TORCH", 'FIND ""', 'FIND "A" 1'):
        a.term.clear()
        a.basic.enter(bad)
        assert out(a).startswith("?"), bad
    # the found lines are the scroll ends, and can be picked
    a.term.clear()
    type_line(a, 'FIND "TORCH"')
    a._key("DOWN")
    assert a.term.selected() == '10 PRINT "A TORCH"'
    a._key("DOWN")
    a._key("ENTER")
    assert a.typed == '30 PRINT "torch here"'


def test_enter_after_error():
    a = prog(["10 X=1", "20 Y=X/0", "30 END"])
    assert out(a) == "?DIVIDE BY ZERO IN 20"
    a._key("ENTER")                                  # ENTER: the line to fix
    assert a.typed == "20 Y=X/0"
    a._set_typed("")
    a._key("ENTER")                                  # only once
    assert a.typed == ""
    a = prog(["10 X=1", "20 Y=X/0"])
    type_line(a, "PRINT 1")                          # anything else forgets it
    a._key("ENTER")
    assert a.typed == ""
    a = new()                                        # BREAK IN n too
    a.basic.enter("10 GOTO 10")
    a.basic.enter("RUN")
    a.update(10)
    a._key("ESCAPE")
    a._key("ENTER")
    assert a.typed == "10 GOTO 10", (out(a), a.typed)
    a = new()                                        # errors found at RUN
    a.basic.enter("10 DEF PROC")
    a.basic.enter("RUN")
    assert "IN 10" in out(a)
    a._key("ENTER")
    assert a.typed == "10 DEF PROC"
    a = new()
    a.basic.enter("PRINT 1/0")                       # typed, no line: plain ENTER
    finish(a)
    a._key("ENTER")
    assert a.typed == ""


def test_mono_font():
    import tb.app as tb_app
    tb_app._mono.clear()
    loaded = []
    class Mono(DrawLog):
        def load_font_ctx(self, name, data):
            loaded.append((name, len(data)))
            return self
        def text_width(self, s):
            return 0.53 * 100 * len(s)               # at font_size 100, as measured
    a = new()
    a.basic.enter('PRINT "MWI"')
    finish(a)
    d = Mono()
    a.draw(d)
    assert loaded == [("Cousine Regular", 44622)], loaded
    assert any(t[2].startswith("MWI") and t[0] == -80 for t in d.texts), d.texts[:4]
    a.draw(Mono())
    assert len(loaded) == 1                          # loaded once for the session
    assert tb_app.mono_font(Ctx()) == ("Cousine Regular", 0.53)
    tb_app._mono.clear()
    assert tb_app.mono_font(Ctx()) is None           # firmware without load_font_ctx
    tb_app._mono.clear()


def test_wait():
    a = new()
    a.basic.enter("10 WAIT 500 : PRINT 1")
    a.basic.enter("RUN")
    a.basic.step(5)
    assert a.basic.running and a.basic.wake is not None     # returned, not stuck
    finish(a)
    assert not a.basic.running


def test_booleans():
    a = run("10 D = FALSE\n20 IF NOT D THEN D = TRUE\n30 PRINT D; TRUE + TRUE; 1 = 1 AND TRUE")
    assert out(a) == "121", out(a)
    assert "BAD VARIABLE" in out(run("10 LET TRUE = 0")) or "SYNTAX" in out(run("10 TRUE = 0"))


def test_else():
    for x, want in ((1, "A1"), (2, "B1"), (3, "B2")):
        a = run('10 X = %d\n20 IF X = 1 THEN PRINT "A1" ELSE IF X = 2 THEN PRINT "B1" ELSE PRINT "B2"' % x)
        assert out(a) == want, (x, out(a))
    a = run('10 IF 0 THEN 40 ELSE 30\n20 PRINT 1\n30 PRINT 3 : END\n40 PRINT 4')
    assert out(a) == "3", out(a)
    a = run('10 IF 1 THEN GOSUB 100 ELSE PRINT "NO"\n20 END\n100 PRINT "SUB" : RETURN')
    assert out(a) == "SUB", out(a)


def test_arrays():
    a = run('10 DIM A(10), N$(2), M(3,3)\n20 FOR I=0 TO 10 : A(I)=I*I : NEXT\n'
            '30 N$(1)="HI" : M(2,3)=7 : A=5\n40 PRINT A(3); N$(1); M(2,3); A; A(A)')
    assert out(a) == "9HI7525", out(a)
    for bad, msg in (("DIM A(3) : A(4)=1", "BAD INDEX"), ("B(1)=1", "NO ARRAY"),
                     ("DIM A(2000)", "TOO BIG"), ('DIM A(3) : A(1)="X"', "MISMATCH")):
        assert msg in out(run("10 " + bad)).replace("\n", ""), (bad, out(run("10 " + bad)))


def test_inkey():
    a = new()
    a.basic.enter('10 K$=INKEY$ : IF K$="" THEN 10')
    a.basic.enter("20 A$=INKEY$")
    a.basic.enter("RUN")
    a.basic.step(5)
    a._key("SHIFT")
    a._key("SPACE")
    finish(a)
    assert a.basic.vars["K$"] == " " and a.basic.vars["A$"] == "", a.basic.vars


def test_auto():
    a = new()

    def enter():
        a._key("ENTER")

    a.basic.enter("20 PRINT 2")
    for c in "AUTO":
        a._key(c)
    enter()
    assert a.typed == "10 "
    a.typed += "PRINT 1"
    enter()
    assert a.typed == "20 PRINT 2", a.typed      # existing line offered
    enter()
    assert a.typed == "30 "
    enter()                                      # empty line ends AUTO
    assert a.typed == "" and a.basic.auto is None
    assert a.basic.listing() == ["10 PRINT 1", "20 PRINT 2"]
    a.basic.enter("AUTO 100,5")
    a.basic.enter("100 END")
    assert a.basic.prefill() == "105 "
    a.basic.enter("RUN")
    assert a.basic.auto is None


def test_start_screen():
    folder = tempfile.mkdtemp() + "/basic"
    a = new()
    a.basic.dir = folder
    a.basic.enter('10 PRINT "HI"')
    a.basic.enter("SAVE GAME")
    a.basic.enter("AUTORUN GAME")
    a.term.clear()
    a.basic.enter("AUTORUN NOPE")
    assert "NOT FOUND" in out(a)
    old = a.basic.__class__.__init__.__defaults__
    a.basic.__class__.__init__.__defaults__ = (folder,)
    try:
        b, c = BasicApp(), BasicApp()
    finally:
        a.basic.__class__.__init__.__defaults__ = old
    assert b.menu == "GAME" and "ENTER: RUN" in out(b)
    b._choose(Btn("ENTER", "Keyboard"))
    finish(b)
    assert out(b) == "HI", out(b)
    c._choose(Btn("ESCAPE", "Keyboard"))
    assert c.menu is None and out(c) == "READY" and not c.basic.program

    # opened again from the launcher: offered every time
    pushed = types.SimpleNamespace(app=a)
    a.basic.enter("AUTORUN GAME")
    a.term.clear()
    a.term.write("MY WORK\n")
    a._set_typed("10 REM")
    a.pos = 3
    a._pushed(pushed)
    assert a.menu == "GAME" and "ENTER: RUN" in out(a) and a.typed == ""
    a._choose(Btn("ESCAPE", "Keyboard"))                  # ESC: screen as it was
    assert a.menu is None and out(a) == "MY WORK" and a.typed == "10 REM" and a.pos == 3
    a._pushed(pushed)
    a._choose(Btn("X", "Keyboard"))                       # typing: back, with the letter
    assert out(a) == "MY WORK" and a.typed == "10 XREM"
    a._pushed(pushed)
    a._choose(Btn("ENTER", "Keyboard"))                   # ENTER: runs it
    finish(a)
    assert out(a) == "HI", out(a)
    a.basic.enter("10 GOTO 10")
    a.basic.enter("RUN")
    a._pushed(pushed)
    assert a.menu is None                                  # running: left alone
    a.basic.brk()
    a._pushed(types.SimpleNamespace(app=b))                # another app: nothing
    assert a.menu is None
    a.basic.enter("AUTORUN OFF")
    assert a.basic.autorun_name() is None
    a._pushed(pushed)
    assert a.menu is None                                  # no autorun: nothing


class Ctx:
    LEFT = MIDDLE = CENTER = 0

    def __getattr__(self, name):
        if name == "load_font_ctx":          # only where a test gives one
            raise AttributeError(name)
        return lambda *args: self

    def text_width(self, s):
        return 8.0 * len(s)


class DrawLog(Ctx):
    """Records where each character and rectangle is drawn."""

    def __init__(self):
        self.texts, self.rects, self.at = [], [], (0, 0)

    def move_to(self, x, y):
        self.at = (x, y)
        return self

    def text(self, s):
        self.texts.append((self.at[0], self.at[1], s))
        return self

    def rectangle(self, x, y, w, h):
        self.rects.append((x, y, w, h))
        return self


def test_data_files():
    a = run("""
10 F = OPENOUT "SCORES"
20 PRINT #F, "ANN", 120
30 PRINT #F, "BOB, JR"; 95.5
40 CLOSE #F
50 F = OPENIN "SCORES"
60 REPEAT
70 INPUT #F, N$, S
80 PRINT N$; "="; S
90 UNTIL EOF#F
100 CLOSE #F
""")
    assert "ANN=120" in out(a) and "BOB, JR=95.5" in out(a), out(a)
    assert os.path.exists(a.basic.dir + "/SCORES.txt")
    a.basic.enter("DIR")
    assert out(a).rstrip().endswith("#SCORES"), out(a)


def test_data_append_and_eof():
    a = new()
    run("""
10 F = OPENUP "LOG"
20 PRINT #F, TIME > -1
30 CLOSE
""", a)
    a.basic.enter("RUN")
    finish(a)
    a.basic.enter("NEW")
    run("""
10 F = OPENIN "LOG"
20 N = 0
30 WHILE NOT EOF(F)
40 INPUT #F, X
50 N = N + X
60 WEND
70 PRINT "LINES"; N
""", a)
    assert out(a).rstrip().endswith("LINES2"), out(a)


def test_data_file_errors():
    a = run('10 F = OPENIN "NOPE"\n20 PRINT F')
    assert out(a).rstrip().endswith("0"), out(a)          # 0 = not there
    a = run('10 F = OPENIN "NOPE"\n20 INPUT #F, A')
    assert "?FILE NOT OPEN IN 20" in out(a), out(a)
    a = run('10 F = OPENOUT "X"\n20 INPUT #F, A')
    assert "?FILE IS FOR WRITING IN 20" in out(a), out(a)
    a = run('10 F = OPENOUT "X"\n20 PRINT #F, "WORD"\n30 CLOSE #F\n40 F = OPENIN "X"\n50 INPUT #F, A')
    assert "?NOT A NUMBER IN FILE IN 50" in out(a), out(a)
    a = run('10 F = OPENOUT "X"\n20 CLOSE #F\n30 F = OPENIN "X"\n40 INPUT #F, A$')
    assert "?END OF FILE IN 40" in out(a), out(a)
    a = run('10 F = OPENOUT "../X"')
    assert "?BAD NAME IN 10" in out(a), out(a)
    a = run('10 FOR I = 1 TO 5\n20 F = OPENOUT("F" + STR$(I))\n30 NEXT')
    assert "?TOO MANY FILES IN 20" in out(a), out(a)


def test_data_closed_by_stop():
    a = run('10 F = OPENOUT "KEPT"\n20 PRINT #F, 42\n30 STOP')
    assert not a.basic.files
    with open(a.basic.dir + "/KEPT.txt") as f:
        assert f.read() == "42\n"
    a.basic.enter("DELETE #KEPT")
    assert out(a).rstrip().endswith("DELETED")
    assert not os.path.exists(a.basic.dir + "/KEPT.txt")
    a.basic.enter("DELETE #KEPT")
    assert out(a).rstrip().endswith("?NOT FOUND")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
