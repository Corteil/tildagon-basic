"""Run on a PC: python3 tests/test_menu.py. The menu on ESC: run, list, files, settings."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_cards as tc                                          # noqa: E402  (fake cards)
from test_cards import KEY, SD, put, files, fresh, language       # noqa: E402
from test_settings import tb, key, badge_button, store            # noqa: E402
from test_basic import Btn, Ev, TYPES, now, out, type_line        # noqa: E402


def pick(a, *labels):
    """Move to each label in turn and press ENTER."""
    for label in labels:
        names = [r[0] for r in a.setup.rows()]
        while a.setup.rows()[a.setup.at][0] != label:
            assert label in names, (label, names)
            key(a, "DOWN")
        a.draw(tb.Ctx())
        key(a, "ENTER")


def start(*programs):
    put(_1="RED")
    a = fresh()
    for name in programs:
        type_line(a, '10 PRINT "%s"' % name)
        type_line(a, "SAVE " + name)
    type_line(a, "NEW")
    a.update(10)
    return a


def test_escape_opens_and_closes():
    a = start()
    type_line(a, "10 PRINT 5")
    before = a.term.lines[:]
    key(a, "ESCAPE")
    assert a.setup.page == "MENU" and [r[0] for r in a.setup.rows()] == [
        "RUN", "LIST", "FILE", "SETTINGS", "EXIT"]
    assert a.setup.footer() == "NO NAME: NOT SAVED"
    a.draw(tb.Ctx())
    key(a, "ESCAPE")
    assert a.setup is None and a.term.lines == before and not a.leaving


def test_escape_still_does_its_other_jobs():
    a = start()
    key(a, "P")
    key(a, "ESCAPE")                          # clears what is typed
    assert a.setup is None and a.typed == ""
    type_line(a, "AUTO")
    key(a, "ESCAPE")                          # ends AUTO
    assert a.setup is None and a.basic.auto is None
    type_line(a, "10 GOTO 10")
    type_line(a, "RUN")
    a.update(10)
    key(a, "ESCAPE")                          # stops a program
    a.update(10)
    assert a.setup is None and not a.basic.running and "BREAK" in out(a)


def test_held_down_does_one_thing():
    a = start()
    type_line(a, "10 GOTO 10")
    type_line(a, "RUN")
    a.update(10)
    for _ in range(6):                        # held: again and again, no release
        a._down(Ev(Btn("ESCAPE", "Keyboard", [TYPES["CANCEL"]])))
        now[0] += 200
    assert a.setup is None, "holding ESC to stop a program opened the menu"
    a._up(Ev(Btn("ESCAPE", "Keyboard")))
    for _ in range(3):
        a._down(Ev(Btn("C", "Frontboard", [TYPES["CONFIRM"]])))
        now[0] += 200
    assert a.setup.page == "MENU" and a.setup.at == 0, "holding C went on into the menu"
    now[0] += 1000                            # its release was missed: a new press still counts
    a._down(Ev(Btn("C", "Frontboard", [TYPES["CONFIRM"]])))
    assert a.setup is None and a.basic.running
    a.basic.brk()


def test_badge_buttons():
    a = start()
    type_line(a, "10 PRINT 5")
    badge_button(a, "CONFIRM")
    assert a.setup.page == "MENU"
    badge_button(a, "CANCEL")
    assert a.setup is None and not a.leaving
    badge_button(a, "CANCEL")                 # F at the prompt still leaves
    assert a.leaving


def test_run_list_exit():
    a = start()
    type_line(a, "10 PRINT 1234")
    key(a, "ESCAPE")
    pick(a, "RUN")
    tb.finish(a)
    assert a.setup is None and out(a).endswith("> RUN\n1234"), out(a)
    key(a, "ESCAPE")
    pick(a, "LIST")
    assert out(a).endswith("> LIST\n10 PRINT 1234")
    key(a, "ESCAPE")
    pick(a, "EXIT")
    tb.finish(a)
    assert a.leaving


def test_save():
    a = start()
    key(a, "ESCAPE")
    pick(a, "FILE", "SAVE")
    assert a.setup.message == "NOTHING TO SAVE"
    key(a, "ESCAPE")
    assert a.setup.page == "MENU" and a.setup.rows()[a.setup.at][0] == "FILE"
    key(a, "ESCAPE")
    type_line(a, "10 PRINT 1")
    key(a, "ESCAPE")
    pick(a, "FILE", "SAVE")                   # no name yet: typed at the prompt
    assert a.setup is None and a.typed == "SAVE " and not files("_1")
    type_line(a, "GAME")
    assert files("_1") == ["GAME.bas"]
    key(a, "ESCAPE")
    assert a.setup.footer() == "GAME"
    key(a, "ESCAPE")
    type_line(a, "20 PRINT 2")
    key(a, "ESCAPE")
    assert a.setup.footer() == "GAME: NOT SAVED"
    pick(a, "FILE", "SAVE")                   # now it has one
    assert out(a).endswith("> SAVE SD:GAME\nSAVED")
    assert "20 PRINT 2" in open(SD + "_1/basic/GAME.bas").read()
    key(a, "ESCAPE")
    pick(a, "FILE", "SAVE AS")
    assert a.typed == "SAVE "


def test_load():
    a = start("ONE", "TWO")
    key(a, "ESCAPE")
    pick(a, "FILE", "LOAD")
    assert [r[0] for r in a.setup.rows()] == ["ONE", "TWO", "BACK"]
    pick(a, "TWO")
    assert a.setup is None and a.basic.program == {10: 'PRINT "TWO"'}
    type_line(a, "20 PRINT 2")                # changed: asked first, and NO comes first
    key(a, "ESCAPE")
    pick(a, "FILE", "LOAD", "ONE")
    assert a.setup.title() == "LOSE CHANGES?" and a.setup.rows()[0] == ("NO", None, True)
    pick(a, "NO")
    assert a.setup.page == "LOAD" and len(a.basic.program) == 2
    pick(a, "ONE", "YES")
    assert a.setup is None and a.basic.program == {10: 'PRINT "ONE"'}


def test_new():
    a = start("ONE")
    type_line(a, "LOAD ONE")
    key(a, "ESCAPE")
    pick(a, "FILE", "NEW")                    # saved: no question
    assert a.setup is None and not a.basic.program and a.basic.name is None
    type_line(a, "10 PRINT 1")
    key(a, "ESCAPE")
    pick(a, "FILE", "NEW", "NO")
    assert a.setup.page == "FILE" and a.basic.program
    pick(a, "NEW", "YES")
    assert a.setup is None and not a.basic.program


def test_delete():
    a = start("ONE", "TWO")
    type_line(a, "LOAD ONE")
    key(a, "ESCAPE")
    pick(a, "FILE", "DELETE", "ONE")
    assert a.setup.title() == "DELETE ONE?"
    key(a, "ESCAPE")
    assert a.setup.page == "DELETE" and files("_1") == ["ONE.bas", "TWO.bas"]
    pick(a, "ONE", "YES")
    assert files("_1") == ["TWO.bas"] and out(a).endswith("DELETED")
    assert a.basic.program and a.basic.changed and a.basic.name is None


def test_settings_from_the_menu():
    a = start()
    key(a, "ESCAPE")
    pick(a, "SETTINGS", "FONT")
    key(a, "RIGHT")
    assert a.setup.hint().startswith("< >") and a.font[0] == "LARGE"
    key(a, "ESCAPE")
    assert a.setup.page == "SETTINGS" and a.setup.hint().startswith("ENTER")
    pick(a, "DONE")
    assert a.setup.page == "MENU" and a.setup.rows()[a.setup.at][0] == "SETTINGS"
    key(a, "ESCAPE")
    assert a.setup is None and store["tildabasic.size"] == "LARGE"


def test_load_asks_which_card():
    a = start("ONE")
    put(_1="RED", _2="BLUE")
    key(a, "ESCAPE")
    pick(a, "FILE", "LOAD")
    assert a.setup.page == "CARD"
    key(a, "ESCAPE")
    assert a.setup.page == "FILE" and KEY not in store
    pick(a, "LOAD", "RED (1)")
    assert a.setup.page == "LOAD" and store[KEY].startswith("RED@")
    pick(a, "ONE")
    a.update(10)
    assert a.setup is None and a.basic.program, "asked again"


def test_no_card_and_no_programs():
    a = start()
    key(a, "ESCAPE")
    pick(a, "FILE", "LOAD")
    assert a.setup.message == "NO PROGRAMS HERE" and a.setup.rows()[0][0] == "BACK"
    key(a, "ENTER")
    assert a.setup.page == "FILE"
    a.basic.dir = language.SD_DIR
    put()
    pick(a, "LOAD")
    assert a.setup.page == "FILE" and a.setup.message == "NO SD CARD"


def test_failed_load_keeps_the_program():
    a = start()
    type_line(a, "10 PRINT 1")
    os.makedirs(SD + "_1/basic", exist_ok=True)
    with open(SD + "_1/basic/BAD.bas", "w") as f:
        f.write("HELLO\n")
    type_line(a, "LOAD BAD")
    assert "BAD FILE" in out(a) and a.basic.program == {10: "PRINT 1"} and a.basic.changed


def test_shape_keys():
    a = start("ONE", "TWO")
    type_line(a, "10 PRINT 1234")
    key(a, "SQUARE")
    tb.finish(a)
    assert a.setup is None and out(a).endswith("> RUN\n1234"), out(a)
    key(a, "F4")                              # CIRCLE on another keyboard
    assert out(a).endswith("> LIST\n10 PRINT 1234")
    key(a, "CLOUD")                           # no name yet
    assert a.setup is None and a.typed == "SAVE "
    key(a, "SQUARE")                          # something typed: kept
    assert a.typed == "SAVE " and not a.basic.running
    type_line(a, "THREE")
    type_line(a, "20 PRINT 2")
    key(a, "F5")
    assert out(a).endswith("> SAVE SD:THREE\nSAVED")
    a._down(Ev(Btn("LSHIFT", "Keyboard")))
    key(a, "CLOUD")
    a._up(Ev(Btn("LSHIFT", "Keyboard")))
    assert a.setup.page == "LOAD"
    pick(a, "TWO")
    assert a.basic.program == {10: 'PRINT "TWO"'}
    key(a, "DIAMOND")
    assert a.typed == 'FIND "'
    type_line(a, 'TWO')
    assert out(a).endswith('> FIND "TWO\n10 PRINT "TWO"'), out(a)
    type_line(a, 'FIND "TWO"')
    assert out(a).endswith('> FIND "TWO"\n10 PRINT "TWO"'), out(a)
    type_line(a, "FIND TWO")
    assert out(a).endswith('?FIND "TEXT"'), out(a)


def test_shape_keys_in_the_menu():
    a = start("A1", "A2", "A3", "A4", "A5", "A6", "A7")
    key(a, "CLOUD")
    assert a.setup.page == "FILE" and a.setup.message == "NOTHING TO SAVE"
    pick(a, "LOAD")
    key(a, "CROSS")
    assert a.setup.at == 5
    key(a, "F3")
    assert a.setup.at == 7                    # stops at the end: BACK
    a.draw(tb.Ctx())
    key(a, "TRIANGLE")
    key(a, "PAGEUP")
    assert a.setup.at == 0
    key(a, "SQUARE")                          # in a list of files: nothing
    assert a.setup.page == "LOAD"
    pick(a, "A1")
    key(a, "ESCAPE")
    key(a, "SQUARE")
    tb.finish(a)
    assert a.setup is None and out(a).endswith("A1")


def test_shape_keys_leave_a_program_alone():
    a = start()
    type_line(a, "10 INPUT N")
    type_line(a, "20 PRINT N")
    type_line(a, "RUN")
    a.update(10)
    key(a, "SQUARE")
    key(a, "DIAMOND")
    assert a.basic.waiting and a.setup is None and a.typed == ""
    a.basic.brk()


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
