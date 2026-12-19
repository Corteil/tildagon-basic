"""Run on a PC: python3 tests/test_examples.py. Every example loads and runs without an error."""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_basic as tb                                  # noqa: E402  (fake badge modules)

EXAMPLES = os.path.join(tb.ROOT, "examples")
INPUTS = {"HELLO": ["BRIAN"], "GUESS": [str(n) for n in range(1, 101)]}


def run_example(name, frames=3000):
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
    assert not any(l.startswith("?") for l in text.split("\n")), (name, text)
    assert all(len(l) < 18 for l in text.split("\n") if "?" not in l), (name, text)
    return a, text.replace("\n", "")


def test_all():
    names = sorted(f[:-4] for f in os.listdir(EXAMPLES) if f.endswith(".bas"))
    assert names
    for name in names:
        a, text = run_example(name)
        print("ok", name, "|", text[:70])
    assert "NAIRB" in run_example("HELLO")[1]
    assert "GUESSES" in run_example("GUESS")[1]
    assert "DONE" in run_example("TUNE")[1]
    assert len(run_example("SPIRAL")[0].badge.shapes) == 120
    assert run_example("RAINBOW")[0].basic.running          # still going
    a = run_example("FLOWER")[0]
    assert not a.basic.running and a.badge.hidden and len(a.badge.shapes) == 12 * 18 + 1


if __name__ == "__main__":
    test_all()
