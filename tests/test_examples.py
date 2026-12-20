"""Run on a PC: python3 tests/test_examples.py. Every example loads and runs without an error."""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_basic as tb                                  # noqa: E402  (fake badge modules)

EXAMPLES = os.path.join(tb.ROOT, "examples")
INPUTS = {"HELLO": ["BRIAN"], "GUESS": [str(n) for n in range(1, 101)],
          "ADVENTURE": ["help", "w", "get torch", "s", "w", "look", "take the fuse", "e", "s",
                        "w", "s", "get key", "i", "n", "go west", "use fuse"],
          "REACTION": ["Y", "N"], "MENU": ["1", "2", "3", "4", "0"],
          "NOTES": ["BUY MILK", "FEED CAT", ""]}


def run_example(name, frames=6000):
    a = tb.new()
    os.makedirs(a.basic.dir)
    shutil.copy(os.path.join(EXAMPLES, name + ".bas"), a.basic.dir)
    a.basic.enter("LOAD " + name)
    assert tb.out(a) == "LOADED", (name, tb.out(a))
    a.term.clear()
    a.basic.enter("RUN")
    answers = list(INPUTS.get(name, []))
    for _ in range(frames):
        if not a.basic.running:
            break
        if a.basic.waiting:
            a.basic.enter(answers.pop(0))
            continue
        a.update(10)
        tb.now[0] += 10
    text = tb.out(a)
    lines = text.split("\n")
    assert not any(l.startswith("?") and l[1:2] != " " for l in lines), (name, text)   # errors
    assert all(len(l) < 18 for l in lines if "? " not in l), (name, text)   # not input lines
    return a, text.replace("\n", "")


def test_all():
    names = sorted(f[:-4] for f in os.listdir(EXAMPLES) if f.endswith(".bas"))
    assert names
    for name in names:
        a, text = run_example(name)
        print("ok", name, "|", text[:70])
    assert "NAIRB" in run_example("HELLO")[1]
    assert "GUESSES" in run_example("GUESS")[1]
    a, text = run_example("ADVENTURE")
    assert "PITCH DARK" not in text and "SHED IS LOCKED" in text and text.endswith("WON IN 16 MOVES")
    assert not a.basic.running and a.badge.ring
    assert "DONE" in run_example("TUNE")[1]
    text = run_example("REACTION")[1]               # no keys pressed in the test
    assert text.count("TOO SLOW!") == 2 and "BEST" not in text, text
    text = run_example("MENU")[1]
    assert text.endswith("PICK? BYE!"), text        # after STAR clears the screen
    text = run_example("NOTES")[1]
    assert text.startswith("NO NOTES YET") and "1: BUY MILK2: FEED CAT" in text, text
    assert len(run_example("SPIRAL")[0].badge.shapes) == 120
    assert run_example("RAINBOW")[0].basic.running          # still going
    a = run_example("FLOWER")[0]
    assert not a.basic.running and a.badge.hidden and len(a.badge.shapes) == 12 * 18 + 1


if __name__ == "__main__":
    test_all()
