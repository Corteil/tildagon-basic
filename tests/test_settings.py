"""Run on a PC: python3 tests/test_settings.py. The SETTINGS menu."""
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_basic as tb                                  # noqa: E402  (fake badge modules)
from test_basic import Btn, Ev, TYPES, new, out, type_line   # noqa: E402
import tb.app as tb_app                                  # noqa: E402

tb_app.STARTERS = ()           # only test_examples_added copies examples

store = {}
saves = []
sys.modules["settings"] = types.SimpleNamespace(
    get=lambda k, d=None: store.get(k, d),
    set=lambda k, v: store.__setitem__(k, v),
    save=lambda: saves.append(dict(store)))


def key(a, name):
    a._down(Ev(Btn(name, "Keyboard")))
    a._up(Ev(Btn(name, "Keyboard")))


def badge_button(a, kind):
    a._down(Ev(Btn(kind, "Frontboard", [TYPES[kind]])))
    a._up(Ev(Btn(kind, "Frontboard", [TYPES[kind]])))


def fresh():
    store.clear()
    saves.clear()
    return new()


def test_open_and_restore():
    a = fresh()
    type_line(a, '10 PRINT "HI"')
    a.basic.enter("CIRCLE 0,0,50")
    tb.finish(a)
    lines, shapes = a.term.lines[:], a.badge.shapes[:]
    type_line(a, "settings")
    assert a.setup and a.setup.page == "SETTINGS"
    a.draw(tb.Ctx())
    key(a, "ENTER")                          # FONT
    assert a.setup.page == "FONT"
    a.draw(tb.Ctx())
    key(a, "ESCAPE")                         # back to SETTINGS
    assert a.setup.page == "SETTINGS" and a.setup.at == 0
    badge_button(a, "CANCEL")                # badge F leaves the menu
    assert a.setup is None and not a.leaving
    assert a.term.lines == lines[:-1] + ["> SETTINGS", ""] and a.badge.shapes == shapes
    assert out(a).startswith('> 10 PRINT "HI"')


def test_font():
    a = fresh()
    a.term.write("X" * 30 + "\n")
    a.open_settings()
    key(a, "ENTER")                          # FONT page
    key(a, "RIGHT")                          # SIZE MEDIUM -> LARGE
    assert a.font[0] == "LARGE" and a.term.cols == 14 and a.term.rows == 7
    key(a, "DOWN")
    key(a, "LEFT")                           # COLOUR GREEN -> CYAN (wraps round)
    assert a.ink == (0.3, 0.9, 1.0)
    key(a, "ESCAPE")
    key(a, "ESCAPE")
    assert a.setup is None
    assert store["tildabasic.size"] == "LARGE" and store["tildabasic.colour"] == "CYAN"
    assert saves, "not saved"
    assert a.term.view("", False)[-3:] == ["X" * 14, "X" * 14, "XX"]    # re-wrapped
    a.draw(tb.Ctx())
    b = new()                                # a new start uses what was saved
    assert b.font[0] == "LARGE" and b.ink == (0.3, 0.9, 1.0) and b.term.cols == 14


def test_sound():
    a = fresh()
    a.open_settings()
    key(a, "DOWN")
    key(a, "ENTER")                          # SOUND
    assert a.setup.page == "SOUND"
    key(a, "RIGHT")                          # VOLUME 4 -> 5
    assert a.badge.sound.volume == 5
    key(a, "DOWN")
    tb.manager.hexpansion_apps[3] = type("KeyboardApp", (), {})()
    key(a, "RIGHT")                          # PORT 2 -> 3 is the keyboard: skip to 4
    assert a.badge.sound.port == 4 and "PORT 3" in a.setup.message
    tb.manager.hexpansion_apps.clear()
    key(a, "DOWN")
    key(a, "RIGHT")                          # PINS 1,2,3 -> 1,2,4
    assert a.badge.sound.pins == (1, 2, 4)
    key(a, "DOWN")
    key(a, "ENTER")                          # TEST
    assert a.badge.sound.busy() and not a.setup.message
    key(a, "DOWN")
    key(a, "ENTER")                          # BACK
    assert a.setup.page == "SETTINGS" and a.setup.at == 1
    assert store["tildabasic.volume"] == 5 and store["tildabasic.port"] == 4


def test_files():
    import tb.basic as tbb
    card = [False]                           # is an SD card in?
    real = tbb.sd_root
    tbb.sd_root = lambda: "/sdcard" if card[0] else None
    try:
        a = fresh()
        assert a.prefs["files"] == "AUTO"
        a.basic.dir = tbb.AUTO_DIR               # as on the badge
        assert a.basic.dir == "/basic"           # AUTO, no card: the badge
        card[0] = True
        assert a.basic.dir == "/sdcard/basic"    # AUTO, card in: the SD card
        card[0] = False
        a.open_settings()
        key(a, "UP")                             # wraps to DONE
        assert a.setup.rows()[-1][2]
        key(a, "UP")                             # TURTLE
        key(a, "UP")
        assert a.setup.rows()[a.setup.at][0] == "FILES"
        key(a, "ENTER")                          # FILES
        key(a, "RIGHT")                          # AUTO -> FLASH
        assert a.basic.dir == "/basic" and store["tildabasic.files"] == "FLASH"
        card[0] = True
        assert a.basic.dir == "/basic"           # FLASH stays on the badge
        card[0] = False
        key(a, "RIGHT")                          # SD CARD refused: on round to AUTO
        assert a.setup.message == "NO SD CARD" and store["tildabasic.files"] == "AUTO"
        card[0] = True
        key(a, "LEFT")                           # AUTO -> SD CARD (wraps), card in
        assert a.basic.dir == "/sdcard/basic" and store["tildabasic.files"] == "SD CARD"
        card[0] = False
        key(a, "ESCAPE")
        key(a, "ESCAPE")
        a.term.clear()
        a.basic.enter("DIR")
        assert out(a) == "?NO SD CARD", out(a)   # SD CARD chosen, card gone
    finally:
        tbb.sd_root = real


def test_dir_places():
    import tempfile
    import tb.basic as tbb
    card = [True]
    saved = tbb.sd_root, tbb.SD_PREFIX, tbb.BADGE_DIR
    root = tempfile.mkdtemp()
    os.makedirs(root + "/sdcard")                # the card's mount point
    tbb.SD_PREFIX, tbb.BADGE_DIR = root + "/sdcard", root + "/basic"
    tbb.sd_root = lambda: tbb.SD_PREFIX if card[0] else None
    try:
        a = fresh()
        a.basic.dir = root + "/basic"            # programs normally on flash
        for row in ('10 PRINT "HI"', "SAVE HOME", "SAVE SD:AWAY", "NEW", "LOAD SD:AWAY"):
            a.basic.enter(row)
        assert a.basic.program == {10: 'PRINT "HI"'}
        assert sorted(os.listdir(root + "/sdcard/basic")) == ["AWAY.bas"]
        a.term.clear()
        for row in ("DIR", "DIR FLASH", "DELETE SD:AWAY", "DIR SD", "DIR DISK", "LOAD USB:X"):
            a.basic.enter(row)
        assert out(a) == ("FLASH:\nHOME\nFLASH:\nHOME\nDELETED\nSD CARD:\n"
                          "?DIR SD OR FLASH\n?BAD NAME"), out(a)
        # AUTORUN from either place; the choice is kept on flash
        a.basic.enter('SAVE SD:AWAY')
        a.basic.enter("AUTORUN SD:AWAY")
        assert open(root + "/basic/autorun.txt").read() == "SD:AWAY"
        a.basic.enter("AUTORUN HOME")             # plain name: where it is now
        assert a.basic.autorun_name() == "FLASH:HOME"
        a.basic.enter("AUTORUN SD:AWAY")
        a.term.clear()
        a.basic.start_autorun(a.basic.autorun_name())
        tb.finish(a)
        assert out(a) == "HI", out(a)            # ran AWAY from the card
        card[0] = False
        a.term.clear()
        a.basic.start_autorun("SD:AWAY")
        assert out(a) == "?NO SD CARD", out(a)   # card gone: says so
        card[0] = True
        a.basic.enter("DELETE FLASH:HOME")       # not the autorun one: kept
        assert a.basic.autorun_name() == "SD:AWAY"
        a.basic.enter("DELETE SD:AWAY")          # the autorun one: off
        assert a.basic.autorun_name() is None
    except BaseException:
        tbb.sd_root, tbb.SD_PREFIX, tbb.BADGE_DIR = saved
        raise
    try:                                         # no card in
        card[0] = False
        a.term.clear()
        for row in ("DIR SD", "SAVE SD:X", "LOAD SD:X", "DELETE SD:X", "AUTORUN SD:X"):
            a.basic.enter(row)
        assert out(a) == "\n".join(["?NO SD CARD"] * 5), out(a)
    finally:
        tbb.sd_root, tbb.SD_PREFIX, tbb.BADGE_DIR = saved


def test_sd_names():
    import tb.basic as tbb
    points = []
    sys.modules["vfs"] = types.SimpleNamespace(mount=lambda: [(None, p) for p in points])
    try:
        points[:] = ["/", "/hexpansion_2"]
        assert tbb.sd_root() is None and tbb.place_dir("SD") == "/sdcard/basic"
        points[:] = ["/", "/hexpansion_2", "/sdcard_1"]        # dual micro-SD hexpansion
        assert tbb.sd_root() == "/sdcard_1" and tbb.place_dir("SD") == "/sdcard_1/basic"
        a = fresh()
        a.basic.dir = tbb.AUTO_DIR
        assert a.basic.dir == "/sdcard_1/basic"
        assert a.basic._place_name("/sdcard_1/basic/GAME.bas") == "SD:GAME"
        points[:] = ["/sdcard_1", "/sdcard"]                    # SD hexpansion first
        assert tbb.sd_root() == "/sdcard"
        points[:] = ["/sdcardx"]                                # not an SD card name
        assert tbb.sd_root() is None
    finally:
        del sys.modules["vfs"]


def test_turtle_speed():
    a = fresh()
    a.open_settings()
    for k in ("UP", "UP", "ENTER", "RIGHT", "RIGHT", "RIGHT", "ESCAPE", "ESCAPE"):
        key(a, k)                            # TURTLE > SPEED 0 -> 3
    assert a.setup is None and store["tildabasic.speed"] == 3 and a.badge.speed == 3
    a = tb.run("10 FD 90", new())            # a new start: speed 3 = 90 pixels a second
    assert a.badge.speed == 3
    assert new().badge.start_speed == 3


def test_examples_added():
    import tempfile
    from tb.basic import Interpreter
    store.clear()
    folder = tempfile.mkdtemp() + "/basic"
    os.makedirs(folder)
    with open(folder + "/GUESS.bas", "w") as f:
        f.write("10 REM MINE\n")                # a program of the same name: kept
    old = Interpreter.__init__.__defaults__
    Interpreter.__init__.__defaults__ = (folder,)
    tb_app.STARTERS = ("HELLO", "GUESS", "ADVENTURE", "MISSING")
    try:
        a = tb_app.BasicApp()
        assert sorted(os.listdir(folder)) == ["ADVENTURE.bas", "GUESS.bas", "HELLO.bas"]
        assert open(folder + "/GUESS.bas").read() == "10 REM MINE\n"
        assert "EXAMPLES ADDED:" in out(a) and store["tildabasic.examples"] is True
        os.remove(folder + "/HELLO.bas")         # deleted by the user
        b = tb_app.BasicApp()                        # second start: nothing again
        assert "HELLO.bas" not in os.listdir(folder) and "EXAMPLES" not in out(b)
        store.clear()
        Interpreter.__init__.__defaults__ = ("/sdcard/basic",)
        real = os.stat
        os.stat = lambda p: (_ for _ in ()).throw(OSError(2)) if p == "/sdcard" else real(p)
        try:
            c = tb_app.BasicApp()                    # SD card missing: try next start
        finally:
            os.stat = real
        assert "tildabasic.examples" not in store and "EXAMPLES" not in out(c)
    finally:
        Interpreter.__init__.__defaults__ = old
        tb_app.STARTERS = ()


def test_cursor_setting():
    a = fresh()
    a.open_settings()
    for k in ("ENTER", "DOWN", "DOWN", "RIGHT", "ESCAPE", "ESCAPE"):
        key(a, k)                            # FONT > CURSOR: LINE -> BLOCK
    assert a.cursor == "BLOCK" and store["tildabasic.cursor"] == "BLOCK"
    assert new().cursor == "BLOCK"           # kept for next time


def test_bad_store():
    store.clear()
    store["tildabasic.size"] = "HUGE"
    store["tildabasic.volume"] = 99
    a = new()
    assert a.font[0] == "MEDIUM" and a.prefs["volume"] == 4


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
