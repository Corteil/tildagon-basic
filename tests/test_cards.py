"""Run on a PC: python3 tests/test_cards.py. Two SD cards in: asking which, and using it."""
import os
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_settings as ts                               # noqa: E402  (fake settings)
from test_settings import tb, key, badge_button, store   # noqa: E402
from test_basic import out, type_line                    # noqa: E402

points = []                    # the mounted cards
names = {}                     # path -> the card's name
sys.modules["vfs"] = types.SimpleNamespace(mount=lambda: [(None, p) for p in ["/"] + points])
import tb.app as tb_app                                  # noqa: E402
import tb.basic as language                              # noqa: E402
import tb.label as label                                 # noqa: E402
import tb.sdcards as sdcards                             # noqa: E402

ROOT = tempfile.mkdtemp()
SD = ROOT + "/sdcard"
language.SD_PREFIX = label.SD_PREFIX = SD
language.BADGE_DIR = ROOT + "/basic"
label.device = lambda path, apps: path
label.read = lambda dev: names.get(dev, "")
tb_app.sdcards = sdcards
KEY = "basic_card"


def put(**cards):
    """put(_1="RED", _2=""): the cards that are in, by place, with their names."""
    points[:] = [SD + p for p in cards]
    names.clear()
    for p, name in cards.items():
        names[SD + p] = name
        os.makedirs(SD + p, exist_ok=True)


def files(place):
    try:
        return sorted(os.listdir(SD + place + "/basic"))
    except OSError:
        return []


def fresh(keep=False):
    if not keep:
        store.clear()
        for place in ("", "_1", "_2", "_3"):
            for f in files(place):
                os.remove(SD + place + "/basic/" + f)
    a = tb_app.BasicApp()
    a.basic.dir = language.AUTO_DIR
    a.term.clear()
    a.update(10)
    return a


def test_one_card_never_asks():
    put(_1="RED")
    a = fresh()
    type_line(a, "10 PRINT 1")
    type_line(a, "SAVE ONE")
    a.update(10)
    assert a.setup is None and files("_1") == ["ONE.bas"] and KEY not in store


def test_asks_then_saves():
    put(_1="RED", _2="BLUE")
    a = fresh()
    assert a.setup is None, "asked at the start, before it was needed"
    type_line(a, "10 PRINT 1")
    type_line(a, "SAVE TWO")
    assert "?CHOOSE A CARD" in out(a) and not files("_1") and not files("_2")
    a.update(10)
    assert a.setup.page == "CARD" and a.setup.footer() == "NONE CHOSEN YET"
    a.draw(tb.Ctx())
    assert [r[0] for r in a.setup.rows()] == ["RED (1)", "BLUE (2)", "BACK"]
    key(a, "DOWN")
    key(a, "ENTER")
    assert a.setup is None and files("_2") == ["TWO.bas"] and not files("_1")
    assert out(a).endswith("SAVED") and store[KEY] == "BLUE@" + SD + "_2"
    a.update(10)
    assert a.setup is None
    type_line(a, "SAVE THREE")               # not asked again
    a.update(10)
    assert a.setup is None and files("_2") == ["THREE.bas", "TWO.bas"]


def test_back_saves_nothing():
    put(_1="RED", _2="BLUE")
    a = fresh()
    type_line(a, "10 PRINT 1")
    type_line(a, "SAVE TWO")
    a.update(10)
    badge_button(a, "CANCEL")
    a.update(10)
    assert a.setup is None and not a.leaving
    assert not files("_1") and not files("_2") and KEY not in store
    assert a.basic.program == {10: "PRINT 1"}


def test_follows_the_card():
    put(_1="RED", _2="BLUE")
    a = fresh()
    store[KEY] = "BLUE@" + SD + "_2"
    put(_1="BLUE", _2="RED")                 # swapped over
    type_line(a, "10 PRINT 1")
    type_line(a, "SAVE MOVED")
    assert files("_1") == ["MOVED.bas"] and not files("_2")
    names[SD + "_1"] = "GREEN"               # another card in the same place
    type_line(a, "SAVE LOST")
    a.update(10)
    assert a.setup and files("_1") == ["MOVED.bas"], "saved to a card nobody chose"


def test_flash_needs_no_card():
    put(_1="RED", _2="BLUE")
    a = fresh()
    type_line(a, "10 PRINT 1")
    a.basic.enter("SAVE FLASH:HERE")
    a.basic.enter("DIR FLASH")
    a.basic.enter("LOAD FLASH:HERE")
    a.update(10)
    assert a.setup is None and "CHOOSE" not in out(a), out(a)
    a.basic.dir = language.BADGE_DIR
    a.basic.enter("DIR")
    a.update(10)
    assert a.setup is None


def test_settings_page():
    put(_1="RED", _2="")
    a = fresh()
    store[KEY] = "RED@" + SD + "_1"
    a.open_settings()
    for k in ("DOWN", "DOWN", "ENTER", "DOWN"):
        key(a, k)
    assert a.setup.rows()[1] == ("CARD", "RED (1)", True)
    a.draw(tb.Ctx())
    key(a, "ENTER")
    assert a.setup.page == "CARD" and a.setup.footer() == "IN USE: RED (1)"
    assert a.setup.rows()[0] == ("RED (1)", "IN USE", True)
    key(a, "DOWN")
    key(a, "ENTER")
    assert a.setup.page == "FILES" and a.setup.rows()[1][1] == "CARD 2"
    assert store[KEY] == "@" + SD + "_2"
    put(_1="RED")                            # one taken out: no CARD line
    assert [r[0] for r in a.setup.rows()] == ["SAVE TO", "BACK"]
    a.draw(tb.Ctx())
    key(a, "ESCAPE")
    key(a, "ESCAPE")
    assert a.setup is None


def test_cards_go_while_asking():
    put(_1="RED", _2="BLUE", _3="GREEN")
    a = fresh()
    type_line(a, "DIR")
    a.update(10)
    key(a, "UP")                             # BACK
    put()
    a.draw(tb.Ctx())
    key(a, "ENTER")
    assert a.setup is None


def test_autorun_asks_then_runs():
    put(_1="RED", _2="BLUE")
    a = fresh()
    store[KEY] = "BLUE@" + SD + "_2"
    type_line(a, "10 PRINT 77")
    type_line(a, "SAVE GO")
    type_line(a, "AUTORUN GO")
    del store[KEY]
    b = tb_app.BasicApp()
    assert b.menu == "SD:GO"
    key(b, "ENTER")
    b.update(10)
    assert b.setup and b.setup.page == "CARD"
    key(b, "DOWN")
    key(b, "ENTER")
    tb.finish(b)
    assert "77" in out(b), out(b)
    a.basic.enter("AUTORUN OFF")


def test_program_data_file():
    put(_1="RED", _2="BLUE")
    a = fresh()
    type_line(a, '10 f = OPENOUT "NOTES"')
    type_line(a, "RUN")
    tb.finish(a)
    a.update(10)
    assert a.setup and a.setup.page == "CARD", out(a)
    key(a, "ENTER")
    assert a.setup is None and store[KEY].startswith("RED@")
    assert not a.basic.running               # not run again by itself


def test_first_start_examples_wait():
    put(_1="RED", _2="BLUE")
    tb_app.STARTERS = ("HELLO",)
    try:
        store.clear()
        a = tb_app.BasicApp()
        a.update(10)
        assert a.setup is None
        assert not files("_1") and "tildabasic.examples" not in store
    finally:
        tb_app.STARTERS = ()


if __name__ == "__main__":
    bad = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("ok", name)
            except Exception:
                import traceback
                traceback.print_exc()
                bad += 1
    sys.exit(bad)
