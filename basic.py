"""TildaBASIC interpreter. No badge imports: hardware goes through `host`."""
import math

try:
    import random
except ImportError:
    import urandom as random


class BasicError(Exception):
    pass


class WhichCard(BasicError):
    """Several SD cards are in, and none of them has been chosen."""


OPS2 = ("<=", ">=", "<>")
OPS1 = "+-*/^()=<>,;:#"
DIGITS = "0123456789"
MAX_LINES = 2000             # about 330 bytes each after RUN: 2000 leaves ~1 MB free
MAX_TEXT = 255
MAX_CELLS = 1000             # in all arrays together
MAX_FILES = 4                # data files open at once


AUTO_DIR = "auto"            # programs on the SD card if one is in, else the badge
SD_DIR = "sd"                # programs on the SD card, wherever it is mounted
BADGE_DIR = "/basic"         # programs on the badge's flash
SD_PREFIX = "/sdcard"        # SD hexpansion: /sdcard; dual micro-SD: /sdcard_1, ...
PLACES = ("SD", "FLASH")     # DIR SD, LOAD FLASH:NAME, ...
choice = None                # the app's sdcards.Choice: which card, when several are in
wanted = [False]             # something needed a card to be chosen: the app asks which


def sd_root():
    """Where the SD card is mounted: /sdcard, /sdcard_1, ...; None if there is none. With
    several in, the chosen one. (An empty /sdcard folder on flash does not count.)"""
    if choice is not None:
        cards, card = choice.look()
        if cards and not card:
            wanted[0] = True
            raise WhichCard("CHOOSE A CARD")
        return card.path if card else None
    try:
        import vfs
    except ImportError:
        vfs = None
    if vfs is not None:
        try:
            points = sorted(p for _fs, p in vfs.mount()
                            if p == SD_PREFIX or p.startswith(SD_PREFIX + "_"))
            return points[0] if points else None
        except Exception:
            pass
    import os
    try:
        os.stat(SD_PREFIX)
        return SD_PREFIX
    except OSError:
        return None


def sd_mounted():
    was = wanted[0]
    try:
        return sd_root() is not None
    except WhichCard:
        wanted[0] = was          # there is a card: which one doesn't matter here
        return True


def place_dir(where):
    """The programs folder for SD or FLASH."""
    if where == "SD":
        return (sd_root() or SD_PREFIX) + "/basic"
    return BADGE_DIR


def on_sd(path):
    return path.startswith(SD_PREFIX)


def is_alpha(c):
    return "A" <= c <= "Z" or "a" <= c <= "z"


def tokenize(text):
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t":
            i += 1
        elif c == '"':
            j = text.find('"', i + 1)
            if j < 0:
                raise BasicError("MISSING QUOTE")
            out.append(("str", text[i + 1:j]))
            i = j + 1
        elif c in DIGITS or c == ".":
            j = i
            while j < n and (text[j] in DIGITS or text[j] == "."):
                j += 1
            s = text[i:j]
            try:
                if s.strip(".") == "":
                    raise ValueError
                out.append(("num", float(s) if "." in s else int(s)))
            except ValueError:
                raise BasicError("BAD NUMBER")
            i = j
        elif is_alpha(c):
            j = i
            while j < n and (is_alpha(text[j]) or text[j] in DIGITS or text[j] == "_"):
                j += 1
            if j < n and text[j] == "$":     # a text variable or function
                j += 1
            word = text[i:j].upper()
            if word == "REM":
                out.append(("id", "REM"))
                break
            if len(word) > 32:
                raise BasicError("NAME TOO LONG")
            out.append(("id", word))
            i = j
        elif text[i:i + 2] in OPS2:
            out.append(("op", text[i:i + 2]))
            i += 2
        elif c in OPS1:
            out.append(("op", c))
            i += 1
        else:
            raise BasicError("BAD CHARACTER " + c)
    return out


def split_statements(tokens):
    """Split at ':'. THEN also ends a statement, so IF skips the rest of a line."""
    out, cur = [], []
    for t in tokens:
        if t == ("op", ":"):
            if cur:
                out.append(cur)
            cur = []
        elif t == ("id", "ELSE"):
            if cur:
                out.append(cur)
            out.append([t])
            cur = []
        elif t == ("id", "THEN"):
            cur.append(t)
            out.append(cur)
            cur = []
        else:
            if (not cur and out and t[0] == "num"
                    and out[-1][-1] in (("id", "THEN"), ("id", "ELSE"))):
                cur.append(("id", "GOTO"))
            cur.append(t)
    if cur:
        out.append(cur)
    return out


def fmt(v):
    if isinstance(v, float):
        return "%.6g" % v
    return str(v)


def num(v):
    """v must be a number, not text."""
    if isinstance(v, str):
        raise BasicError("TYPE MISMATCH")
    return v


def txt(v):
    """v must be text."""
    if not isinstance(v, str):
        raise BasicError("TYPE MISMATCH")
    return v


def number(v):
    """Keep numbers sane: huge integers become floats, so maths can't hang."""
    if isinstance(v, complex):
        raise BasicError("MATHS ERROR")
    if isinstance(v, int) and not -10 ** 15 < v < 10 ** 15:
        return float(v)
    if isinstance(v, float) and (v != v or abs(v) == float("inf")):
        raise BasicError("MATHS ERROR")    # MicroPython gives inf, not an error
    return v


def parse_number(s):
    """Typed text to a number; raises ValueError or BasicError if it isn't one."""
    s = s.strip()
    return number(float(s) if ("." in s or "E" in s.upper()) else int(s))


# statement name -> (host method, number of arguments)
HOST_STATEMENTS = {
    "LED": ("led", 4), "HLED": ("hled", 5), "HFILL": ("hfill", 4),
    "HWIDTH": ("hwidth", 2), "HPLOT": ("hplot", 6), "HSHOW": ("hshow", 0),
    "VOLUME": ("volume", 1), "SOUNDPORT": ("soundport", 1),
    "SOUNDPINS": ("soundpins", 3),
    "CLS": ("cls", 0), "INK": ("ink", 3), "PLOT": ("plot", 2),
    "LINE": ("line", 4), "CIRCLE": ("circle", 3),
    "FD": ("forward", 1), "BK": ("back", 1), "LT": ("left", 1),
    "RT": ("right", 1), "PENUP": ("penup", 0), "PENDOWN": ("pendown", 0),
    "HOME": ("home", 0), "SETXY": ("setxy", 2), "SETH": ("seth", 1),
    "SHOWTURTLE": ("showturtle", 0), "HIDETURTLE": ("hideturtle", 0),
    "SPEED": ("turtle_speed", 1),
}
# function name -> (host method, number of arguments)
HOST_FUNCTIONS = {
    "HCOUNT": ("hcount", 0), "HSIZE": ("hsize", 1), "BUTTON": ("button", 1),
    "INKEY$": ("inkey", 0), "TILTX": ("tiltx", 0), "TILTY": ("tilty", 0),
    "GPSFIX": ("gpsfix", 0), "LAT": ("lat", 0), "LON": ("lon", 0),
    "SPEED_KN": ("speed_kn", 0), "BEARING": ("bearing", 0),
}
MATHS = ("INT", "ABS", "SQR", "SIN", "COS", "ATN", "RND")
TEXT_FUNCTIONS = ("LEN", "LEFT$", "MID$", "RIGHT$", "STR$", "VAL",
                  "INSTR", "UPPER$", "LOWER$")
STATEMENTS = ("PRINT", "LET", "INPUT", "IF", "GOTO", "GOSUB", "RETURN", "REM",
              "END", "STOP", "FOR", "NEXT", "PAUSE", "BEEP", "TONE", "NOTE",
              "BUZZ", "WAIT", "ELSE", "DIM", "DATA", "READ", "RESTORE",
              "DEF", "PROC", "ENDPROC", "REPEAT", "UNTIL", "WHILE", "WEND", "ON", "EXIT",
              "CLOSE")
FILE_FUNCTIONS = ("OPENIN", "OPENOUT", "OPENUP", "EOF")
COMMANDS = ("RUN", "LIST", "NEW", "SAVE", "LOAD", "DIR", "HELP",
            "AUTO", "AUTORUN", "SETTINGS", "DELETE", "EDIT", "RENUM", "FIND")
PRINT_ONLY = ("TAB", "SPC")
LINE_REFS = ("GOTO", "GOSUB", "THEN", "ELSE", "RESTORE")    # words RENUM follows
MAX_DEPTH = 50                   # GOSUBs and PROCs waiting to return
RESERVED = set(STATEMENTS + COMMANDS + MATHS + tuple(HOST_STATEMENTS)
               + tuple(HOST_FUNCTIONS) + TEXT_FUNCTIONS + PRINT_ONLY + FILE_FUNCTIONS
               + ("THEN", "TO", "STEP", "AND", "OR", "NOT", "MOD", "PI", "TRUE", "FALSE",
                  "TIME"))
MAX_LOOPS = 20                   # REPEATs and WHILEs open at once


def renumber_refs(text, new):
    """Line numbers after GOTO, GOSUB, THEN, ELSE and RESTORE in a line's
    source, mapped through `new` (old -> new). Strings and REM are left alone;
    numbers with no line stay as they are."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = text.find('"', i + 1)
            j = n if j < 0 else j + 1
            out.append(text[i:j])
            i = j
        elif is_alpha(c):
            j = i
            while j < n and (is_alpha(text[j]) or text[j] in DIGITS or text[j] in "_$"):
                j += 1
            word = text[i:j].upper()
            out.append(text[i:j])
            i = j
            if word == "REM":
                out.append(text[i:])
                break
            if word in LINE_REFS:
                while i < n and text[i] == " ":
                    out.append(" ")
                    i += 1
                j = i
                while j < n and text[j] in DIGITS:
                    j += 1
                while j > i:
                    old = int(text[i:j])
                    out.append(str(new.get(old, old)))
                    i = j
                    if word not in ("GOTO", "GOSUB"):
                        break
                    k = i                        # ON n GOTO a, b, c: the rest too
                    while k < n and text[k] == " ":
                        k += 1
                    if k >= n or text[k] != ",":
                        break
                    k += 1
                    while k < n and text[k] == " ":
                        k += 1
                    j = k
                    while j < n and text[j] in DIGITS:
                        j += 1
                    if j == k:
                        break
                    out.append(text[i:k])
                    i = k
        else:
            out.append(c)
            i += 1
    return "".join(out)

SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_freq(name):
    """'A4' -> 440, 'C#5', 'BB3' (B flat). Octaves 0 to 8."""
    s = name.upper().strip()
    if not s or s[0] not in SEMITONES:
        raise BasicError("BAD NOTE")
    semi, s = SEMITONES[s[0]], s[1:]
    if s[:1] == "#":
        semi, s = semi + 1, s[1:]
    elif s[:1] == "B":
        semi, s = semi - 1, s[1:]
    if not s:
        s = "4"
    if len(s) != 1 or s not in "012345678":
        raise BasicError("BAD NOTE")
    midi = 12 * (int(s) + 1) + semi
    return 440.0 * 2 ** ((midi - 69) / 12)


class Line:
    """A cursor over one statement's tokens."""

    def __init__(self, tokens):
        self.t = tokens
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def accept(self, value):
        kind, v = self.peek()
        if kind in ("op", "id") and v == value:
            self.i += 1
            return True
        return False

    def expect(self, value):
        if not self.accept(value):
            raise BasicError("EXPECTED " + value)

    def done(self):
        return self.i >= len(self.t)


class Interpreter:
    def __init__(self, host, directory=AUTO_DIR):
        self.host = host
        self.dir = directory     # a folder, or AUTO_DIR
        self.program = {}        # line number -> source text
        self.name = None         # where it was last saved or loaded, as SD:NAME
        self.changed = False     # since then
        self.vars = {}
        self.arrays = {}
        self.auto = None         # [next line number, step] during AUTO
        self.pending = None      # a line EDIT puts on the prompt
        self.error_line = None   # the line the last error (or BREAK) was in
        self.running = False
        self.waiting = None      # variable names INPUT is still waiting for
        self.clock = host.ticks_after(0)   # TIME counts from here; TIME = n moves it
        self.files = {}          # channel -> [file, "r" or "w", lines read ahead]
        self._reset([], {})

    def _reset(self, code, index):
        self.code = code         # [(line number or None, tokens)]
        self.index = index       # line number -> position in code
        self.pc = 0
        self.gosubs = []         # where RETURN and ENDPROC go back to
        self.procs = {}          # PROC name -> position of its first statement
        self.proc_end = {}       # position of a DEF PROC -> just after its ENDPROC
        self.fors = []           # [name, limit, step, position after FOR]
        self.loops = []          # ("R", after REPEAT) or ("W", the WHILE)
        self.wake = None
        self.data = []           # every DATA item, in line order
        self.data_at = []        # [(line number, first item)] for RESTORE n
        self.data_pos = 0

    # ---- the prompt ------------------------------------------------------

    def enter(self, text):
        """A line typed at the prompt."""
        if self.waiting is not None:
            self._input(text)
            return
        text = text.strip()
        self.error_line = None
        if self.auto and (not text or text.isdigit()):
            self.auto = None             # nothing after the number: finished
            return
        if not text:
            return
        if self.auto and text[0] not in DIGITS:
            self.auto = None             # a command instead of a line
        try:
            if text[0] in DIGITS:
                self._store(text)
                if self.auto:
                    n = 0
                    for c in text:
                        if c not in DIGITS:
                            break
                        n = n * 10 + int(c)
                    self.auto[0] = n + self.auto[1]
                return
            word = text.split()[0].upper()
            if word == "AUTORUN":
                self.set_autorun(text[len(word):].strip())
                return
            if word in ("SAVE", "LOAD", "DELETE"):   # the name is not BASIC code
                name = text[len(word):].strip()
                if word == "DELETE" and name.startswith("#"):   # a data file
                    path = self._filename(name[1:], ext="txt")
                    self._check_path(path)
                    import os
                    try:
                        os.remove(path)
                    except OSError:
                        raise BasicError("NOT FOUND")
                    self.host.out("DELETED\n")
                    return
                path = self._filename(name)
                if word == "SAVE":
                    self.save(path)
                    self.host.out("SAVED\n")
                elif word == "DELETE":
                    self.delete(path)
                    self.host.out("DELETED\n")
                else:
                    self.load(path)
                    self.host.out("LOADED\n")
                return
            if word == "FIND" and text.count('"') == 1:
                text += '"'                          # the last quote can be left out
            tokens = tokenize(text)
            if tokens and tokens[0][0] == "id" and tokens[0][1] in COMMANDS:
                self._command(Line(tokens))
                return
            code = [(None, s) for s in split_statements(tokens)]
            self._reset(code, {})
            self.running = True
        except BasicError as e:
            self._note_line(str(e))
            self.host.out("?%s\n" % e)
        except MemoryError:
            self.code = []
            self.host.out("?OUT OF MEMORY\n")
        except OSError as e:
            self.host.out("?%s\n" % (e.__class__.__name__.upper()))

    def prefill(self):
        """What EDIT or AUTO puts on the line before you type."""
        if self.pending is not None:
            text, self.pending = self.pending, None
            return text
        if not self.auto:
            return ""
        n = self.auto[0]
        if n >= 100000:
            self.auto = None
            return ""
        return "%d %s" % (n, self.program.get(n, ""))    # existing: edit it

    def _autorun_file(self):
        """Kept on flash, so it is there with or without the SD card."""
        flash = BADGE_DIR if self._dir in (AUTO_DIR, SD_DIR) else self._dir
        return flash + "/autorun.txt"

    def autorun_name(self):
        """The program to offer at start, as SD:NAME, FLASH:NAME or NAME."""
        try:
            with open(self._autorun_file()) as f:
                return f.read().strip() or None
        except OSError:
            return None

    def _place_name(self, path):
        """A path back to SD:NAME / FLASH:NAME (NAME in any other folder)."""
        folder, name = path.rsplit("/", 1)
        if on_sd(path):
            return "SD:" + name[:-4]
        if folder == BADGE_DIR:
            return "FLASH:" + name[:-4]
        return name[:-4]

    def set_autorun(self, text):
        import os
        if not text:
            self.host.out("AUTORUN %s\n" % (self.autorun_name() or "OFF"))
            return
        if text.upper() == "OFF":
            if self.autorun_name():
                os.remove(self._autorun_file())
            self.host.out("AUTORUN OFF\n")
            return
        path = self._filename(text)              # SD:NAME, FLASH:NAME or here
        self._check_path(path)
        try:
            os.stat(path)
        except OSError:
            raise BasicError("NOT FOUND")
        where = self._autorun_file()
        try:
            os.mkdir(where.rsplit("/", 1)[0])
        except OSError:
            pass
        with open(where, "w") as f:
            f.write(self._place_name(path))      # where it is now, for good
        self.host.out("AUTORUN SET\n")

    def start_autorun(self, name):
        try:
            self.load(self._filename(name))
            self.run()
        except MemoryError:
            self.host.out("?OUT OF MEMORY\n")
        except (BasicError, OSError) as e:
            self.host.out("?%s\n" % e)

    def _store(self, text):
        i = 0
        while i < len(text) and text[i] in DIGITS:
            i += 1
        num, rest = int(text[:i]), text[i:].strip()
        if not 0 < num < 100000:
            raise BasicError("BAD LINE NUMBER")
        if not rest:
            if self.program.pop(num, None) is not None:
                self.changed = True
            return
        tokenize(rest)           # report typing errors now
        if num not in self.program and len(self.program) >= MAX_LINES:
            raise BasicError("PROGRAM FULL")
        if self.program.get(num) != rest:
            self.changed = True
        self.program[num] = rest

    def listing(self):
        return ["%d %s" % (n, self.program[n]) for n in sorted(self.program)]

    def _command(self, line):
        cmd = line.take()[1]
        if cmd == "RUN":
            self.run()
        elif cmd == "AUTO":
            start = step = 10
            if not line.done():
                start = self._int(line)
                if line.accept(","):
                    step = self._int(line)
            self._end_of(line)
            if not (0 < start < 100000 and step > 0):
                raise BasicError("BAD LINE NUMBER")
            self.auto = [start, step]
        elif cmd == "NEW":
            self.program, self.vars, self.arrays = {}, {}, {}
            self.name, self.changed = None, False
            self.host.new()
        elif cmd == "LIST":
            lo, hi = 0, 100000
            if not line.done():
                lo = hi = self._int(line)
                if line.accept("-"):
                    hi = 100000 if line.done() else self._int(line)
            for n in sorted(self.program):
                if lo <= n <= hi:
                    self.host.out("%d %s\n" % (n, self.program[n]))
        elif cmd == "FIND":                # FIND "TEXT": the lines with it in
            kind, text = line.take()
            if kind != "str" or not text:
                raise BasicError('FIND "TEXT"')
            self._end_of(line)
            text = text.upper()
            found = 0
            for n in sorted(self.program):
                if text in self.program[n].upper():
                    self.host.out("%d %s\n" % (n, self.program[n]))
                    found += 1
            if not found:
                self.host.out("NOT FOUND\n")
        elif cmd == "EDIT":
            n = self._int(line)
            self._end_of(line)
            if n not in self.program:
                raise BasicError("NO LINE %d" % n)
            self.pending = "%d %s" % (n, self.program[n])
        elif cmd == "SETTINGS":
            self._end_of(line)
            self.host.settings()
        elif cmd == "DIR":                 # DIR [SD | FLASH]
            import os
            where = None
            if not line.done():
                word = line.take()[1]
                if word not in PLACES:
                    raise BasicError("DIR SD OR FLASH")
                where = place_dir(word)
            self._end_of(line)
            where = where or self.dir
            self._check_path(where + "/")
            self.host.out("SD CARD:\n" if on_sd(where) else "FLASH:\n")
            try:
                names = sorted(os.listdir(where))
            except OSError:
                names = []
            for f in names:
                if f.endswith(".bas"):
                    self.host.out(f[:-4] + "\n")
            for f in names:                # data files: #NAME
                if f.endswith(".txt"):
                    self.host.out("#" + f[:-4] + "\n")
        elif cmd == "RENUM":
            start, step = 10, 10
            if not line.done():
                start = self._int(line)
                if line.accept(","):
                    step = self._int(line)
            self._end_of(line)
            self.renum(start, step)
            self.host.out("RENUMBERED\n")
        elif cmd == "HELP":
            self.host.out("RUN LIST NEW DIR\n"
                          "SAVE LOAD DELETE\n"
                          "AUTO AUTORUN\nEDIT RENUM FIND\n"
                          "SETTINGS\n"
                          "LOOPS: FOR REPEAT WHILE\n"
                          "FILES: OPENIN OPENOUT\n"
                          "OPENUP CLOSE EOF\n"
                          "ESC STOPS A PROGRAM\n"
                          "EXIT LEAVES THE APP\n")

    def _filename(self, text, places=True, ext="bas"):
        """NAME, or SD:NAME / FLASH:NAME for that place, to a path."""
        name = text.strip().strip('"').upper()
        folder = None
        if places and ":" in name:
            where, name = name.split(":", 1)
            if where not in PLACES:
                raise BasicError("BAD NAME")
            folder = place_dir(where)
        if not name or len(name) > 24 or not all(
                is_alpha(c) or c in DIGITS or c in "_-" for c in name):
            raise BasicError("BAD NAME")
        return "%s/%s.%s" % (folder or self.dir, name, ext)

    @property
    def dir(self):
        """Where programs are now: with AUTO_DIR, the SD card whenever it is in."""
        if self._dir == AUTO_DIR:
            return place_dir("SD" if sd_mounted() else "FLASH")
        if self._dir == SD_DIR:
            return place_dir("SD")
        return self._dir

    @dir.setter
    def dir(self, value):
        self._dir = value

    def _check_path(self, path):
        """Anything on the SD card needs the card."""
        if on_sd(path):
            root = sd_root()
            if root is None or not path.startswith(root + "/"):
                raise BasicError("NO SD CARD")

    def _check_dir(self):
        self._check_path(self.dir + "/")

    def save(self, path):
        import os
        self._check_path(path)
        try:
            os.mkdir(path.rsplit("/", 1)[0])
        except OSError:
            pass
        with open(path, "w") as f:
            for row in self.listing():
                f.write(row + "\n")
        self.name, self.changed = self._place_name(path), False

    def names(self):
        """The programs saved where SAVE and LOAD go now."""
        import os
        folder = self.dir
        self._check_path(folder + "/")
        try:
            return sorted(f[:-4] for f in os.listdir(folder) if f.endswith(".bas"))
        except OSError:
            return []

    def delete(self, path):
        """Remove a saved program; AUTORUN stops offering it."""
        import os
        self._check_path(path)
        try:
            os.remove(path)
        except OSError:
            raise BasicError("NOT FOUND")
        if self.name == self._place_name(path):
            self.name, self.changed = None, True     # the one in memory is the only copy
        name = self.autorun_name()
        if name:
            try:
                if self._filename(name) == path:
                    os.remove(self._autorun_file())
            except BasicError:
                pass

    def load(self, path):
        self._check_path(path)
        try:
            with open(path) as f:
                rows = f.read().split("\n")
        except OSError:
            raise BasicError("NOT FOUND")
        old, self.program, changed = self.program, {}, self.changed
        try:
            for row in rows:
                row = row.strip()
                if row:
                    if row[0] not in DIGITS:
                        raise BasicError("BAD FILE")
                    self._store(row)
        except BasicError:
            self.program, self.changed = old, changed
            raise
        self.name, self.changed = self._place_name(path), False

    # ---- running ---------------------------------------------------------

    def run(self):
        code, index = [], {}
        for n in sorted(self.program):
            index[n] = len(code)
            code.extend((n, s) for s in split_statements(tokenize(self.program[n])))
        self.vars, self.arrays = {}, {}
        self.close_files()
        self._reset(code, index)
        self._find_procs()
        for n, tokens in code:
            if tokens[0] == ("id", "DATA"):
                self.data_at.append((n, len(self.data)))
                self.data.extend(self._data_items(tokens[1:], n))
        self.host.start()
        self.running = True

    def _find_procs(self):
        """DEF PROC name ... ENDPROC: where each starts, and where running
        into a DEF carries on (after its ENDPROC)."""
        start = None
        for pos, (n, tokens) in enumerate(self.code):
            if tokens[0] == ("id", "DEF"):
                if (len(tokens) != 3 or tokens[1] != ("id", "PROC") or tokens[2][0] != "id"
                        or tokens[2][1] in RESERVED):
                    raise BasicError("BAD DEF IN %d" % n)
                if start is not None:
                    raise BasicError("DEF INSIDE DEF IN %d" % n)
                name = tokens[2][1]
                if name in self.procs:
                    raise BasicError("PROC %s TWICE" % name)
                self.procs[name] = pos + 1
                start = pos
            elif tokens[0] == ("id", "ENDPROC") and start is not None:
                self.proc_end[start] = pos + 1
                start = None
        if start is not None:
            raise BasicError("NO ENDPROC FOR DEF IN %d" % self.code[start][0])

    def renum(self, start=10, step=10):
        """Number the lines start, start+step, ... and change GOTO, GOSUB,
        THEN, ELSE and RESTORE to match."""
        old = sorted(self.program)
        if step < 1 or start < 1 or start + step * (len(old) - 1) >= 100000:
            raise BasicError("BAD RENUM")
        new = {o: start + k * step for k, o in enumerate(old)}
        self.program = {new[o]: renumber_refs(self.program[o], new) for o in old}
        self.changed = bool(old)

    def _data_items(self, tokens, n):
        """DATA "TEXT", 12, -3.5: quoted text and numbers, split by commas."""
        items, i = [], 0
        while i < len(tokens):
            sign = 1
            if tokens[i] == ("op", "-"):
                sign, i = -1, i + 1
            kind, v = tokens[i] if i < len(tokens) else (None, None)
            if kind == "num":
                items.append(sign * v)
            elif kind == "str" and sign == 1:
                items.append(v[:MAX_TEXT])
            else:
                raise BasicError("BAD DATA IN %d" % n)
            i += 1
            if i < len(tokens):
                if tokens[i] != ("op", ",") or i + 1 == len(tokens):
                    raise BasicError("BAD DATA IN %d" % n)
                i += 1
        return items

    def stop(self, message=None):
        self.close_files()
        was = self.running
        self.running = False
        self.waiting = None
        self.wake = None
        if was:
            self.host.finish()
        if message:
            self._note_line(message)
            self.host.out(message + "\n")

    def _note_line(self, message):
        """Remember n from a message ending IN n, so ENTER can bring it up."""
        head, sep, n = message.rpartition(" IN ")
        if sep and n.isdigit() and int(n) in self.program:
            self.error_line = int(n)

    def brk(self):
        n = self.code[self.pc][0] if self.pc < len(self.code) else None
        self.host.quiet()
        self.stop("BREAK" if n is None else "BREAK IN %d" % n)

    def step(self, budget=20):
        """Run up to `budget` statements. Returns early when blocked."""
        while budget > 0 and self.running and self.waiting is None:
            if self.wake is not None:
                if self.host.ticks_left(self.wake) > 0:
                    return
                self.wake = None
            if self.pc >= len(self.code):
                self.stop()
                return
            num, tokens = self.code[self.pc]
            here = self.pc
            self.pc += 1
            try:
                if self._statement(Line(tokens)) is False:
                    self.pc = here          # not ready yet: try again later
                    return
            except Exception as e:
                if isinstance(e, BasicError):
                    msg = str(e)
                elif isinstance(e, ZeroDivisionError):
                    msg = "DIVIDE BY ZERO"
                elif isinstance(e, (OverflowError, ValueError)):
                    msg = "MATHS ERROR"
                elif isinstance(e, MemoryError):
                    msg = "OUT OF MEMORY"
                elif isinstance(e, RuntimeError):
                    msg = "TOO COMPLEX"
                else:
                    msg = "DEVICE ERROR"
                    print("basic:", repr(e))
                where = "" if num is None else " IN %d" % num
                self.stop("?%s%s" % (msg, where))
                return
            budget -= 1

    def _input(self, text):
        names = self.waiting
        rest = text
        while names and rest is not None:
            if names[0][0].endswith("$") and len(names) == 1:
                part, rest = rest, None          # commas are part of the text
            else:
                part, comma, rest = rest.partition(",")
                if not comma:
                    rest = None
            part = part.strip()
            if names[0][0].endswith("$"):
                v = part[:MAX_TEXT]
            else:
                try:
                    v = parse_number(part)
                except (ValueError, BasicError):
                    self.host.out("?NUMBER PLEASE\n? ")
                    return
            self._assign(names.pop(0), v)
        if names:
            self.host.out("? ")
        else:
            self.waiting = None

    def _name(self, line):
        kind, v = line.take()
        if kind != "id" or v in RESERVED:
            raise BasicError("BAD VARIABLE")
        return v

    def _jump(self, num):
        if num not in self.index:
            raise BasicError("NO LINE %d" % num)
        self.pc = self.index[num]

    def _end_of(self, line):
        if not line.done():
            raise BasicError("SYNTAX ERROR")

    def _args(self, line, count, brackets=False):
        if brackets and count:
            line.expect("(")
        args = []
        for i in range(count):
            if i:
                line.expect(",")
            args.append(self._expr(line))
        if brackets:
            if count:
                line.expect(")")
            elif line.accept("("):
                line.expect(")")
        return args

    def _statement(self, line):
        kind, word = line.peek()
        if kind != "id":
            raise BasicError("SYNTAX ERROR")
        if word not in RESERVED:
            word = "LET"
        else:
            line.take()
        if word in ("REM", "DATA"):
            return
        if word == "READ":
            while True:
                target = self._target(line)
                if self.data_pos >= len(self.data):
                    raise BasicError("OUT OF DATA")
                self._assign(target, self.data[self.data_pos])
                self.data_pos += 1
                if not line.accept(","):
                    break
            self._end_of(line)
            return
        if word == "RESTORE":
            pos = 0
            if not line.done():
                n = self._int(line)
                if n not in self.index:
                    raise BasicError("NO LINE %d" % n)
                pos = len(self.data)
                for at, first in self.data_at:
                    if at >= n:
                        pos = first
                        break
            self._end_of(line)
            self.data_pos = pos
            return
        if word == "PRINT":
            if line.accept("#"):
                self._print_file(line)
            else:
                self._print(line)
            return
        if word == "CLOSE":            # CLOSE #F, or CLOSE / CLOSE #0 for all
            ch = 0
            if line.accept("#"):
                ch = self._int(line)
            self._end_of(line)
            if ch == 0:
                self.close_files()
            else:
                self._channel(ch)
                self.close_files(ch)
            return
        if word == "LET":
            target = self._target(line)
            line.expect("=")
            value = self._expr(line)
            self._end_of(line)
            self._assign(target, value)
        elif word == "IF":
            cond = self._expr(line)
            line.expect("THEN")
            if not num(cond):
                self._skip_line(to_else=True)
        elif word == "ELSE":          # reached only after a true IF
            self._skip_line()
        elif word == "DIM":
            self._dim(line)
        elif word in ("GOTO", "GOSUB"):
            target = self._int(line)
            self._end_of(line)
            if word == "GOSUB":
                if len(self.gosubs) >= MAX_DEPTH:
                    raise BasicError("GOSUB TOO DEEP")
                self.gosubs.append(("G", self.pc))
            self._jump(target)
        elif word == "RETURN":
            if not self.gosubs or self.gosubs[-1][0] != "G":
                raise BasicError("RETURN WITHOUT GOSUB")
            self.pc = self.gosubs.pop()[1]
        elif word == "PROC":
            name = self._name(line)
            self._end_of(line)
            if name not in self.procs:
                raise BasicError("NO PROC " + name)
            if len(self.gosubs) >= MAX_DEPTH:
                raise BasicError("PROC TOO DEEP")
            self.gosubs.append(("P", self.pc))
            self.pc = self.procs[name]
        elif word == "ENDPROC":
            if not self.gosubs or self.gosubs[-1][0] != "P":
                raise BasicError("ENDPROC WITHOUT PROC")
            self.pc = self.gosubs.pop()[1]
        elif word == "DEF":            # ran into a DEF PROC: go round it
            self.pc = self.proc_end[self.pc - 1]
        elif word in ("END", "STOP"):
            self.stop()
        elif word == "EXIT":                     # leave the app, as badge F does
            self._end_of(line)
            self.stop()
            self.host.exit()
        elif word == "INPUT" and line.accept("#"):
            self._input_file(line)
        elif word == "INPUT":
            prompt = ""
            if line.peek()[0] == "str":
                prompt = line.take()[1]
                if not line.accept(";"):
                    line.expect(",")
            names = [self._target(line)]
            while line.accept(","):
                names.append(self._target(line))
            self._end_of(line)
            self.host.out(prompt + "? ")
            self.waiting = names
        elif word == "REPEAT":
            self._end_of(line)
            self._open_loop(("R", self.pc))
        elif word == "UNTIL":
            cond = self._expr(line)
            self._end_of(line)
            if not self.loops or self.loops[-1][0] != "R":
                raise BasicError("UNTIL WITHOUT REPEAT")
            if num(cond):
                self.loops.pop()
            else:
                self.pc = self.loops[-1][1]
        elif word == "WHILE":
            cond = self._expr(line)
            self._end_of(line)
            if num(cond):
                self._open_loop(("W", self.pc - 1))
            else:
                self.loops = [l for l in self.loops if l != ("W", self.pc - 1)]
                self._skip_while()
        elif word == "WEND":
            self._end_of(line)
            if not self.loops or self.loops[-1][0] != "W":
                raise BasicError("WEND WITHOUT WHILE")
            self.pc = self.loops.pop()[1]       # back to the WHILE to test again
        elif word == "ON":
            n = self._int(line)
            kind, go = line.take()
            if go not in ("GOTO", "GOSUB"):
                raise BasicError("ON n GOTO OR GOSUB")
            targets = [self._int(line)]
            while line.accept(","):
                targets.append(self._int(line))
            self._end_of(line)
            if 1 <= n <= len(targets):          # out of range: carry on
                if go == "GOSUB":
                    if len(self.gosubs) >= MAX_DEPTH:
                        raise BasicError("GOSUB TOO DEEP")
                    self.gosubs.append(("G", self.pc))
                self._jump(targets[n - 1])
        elif word == "TIME":
            line.expect("=")
            cs = num(self._expr(line))
            self._end_of(line)
            self.clock = self.host.ticks_after(-int(cs * 10))
        elif word == "FOR":
            self._for(line)
        elif word == "NEXT":
            self._next(line)
        elif word in ("WAIT", "PAUSE"):
            ms = max(0, self._int(line))
            self.wake = self.host.ticks_after(min(ms, 3600000))
        elif word in ("BEEP", "TONE", "NOTE"):
            if self.host.sound_busy():
                return False
            if word == "BEEP":
                freq, ms = 880, 100
            elif word == "TONE":
                freq, ms = map(num, self._args(line, 2))
            else:
                name, ms = self._args(line, 2)
                freq, ms = note_freq(txt(name)), num(ms)
            self._end_of(line)
            if not 20 <= freq <= 8000:
                raise BasicError("BAD FREQUENCY")
            self.host.tone(freq, int(max(0, min(ms, 10000))))
        elif word == "BUZZ":
            ms = None if line.done() else self._int(line)
            self.host.buzz(ms)
        elif word in HOST_STATEMENTS:
            method, count = HOST_STATEMENTS[word]
            args = [num(a) for a in self._args(line, count)]
            self._end_of(line)
            ms = getattr(self.host, method)(*args)
            if ms:                              # a turtle move being shown
                self.wake = self.host.ticks_after(ms)
        else:
            raise BasicError("SYNTAX ERROR")

    def _skip_line(self, to_else=False):
        """Skip the rest of this line, or only as far as the matching ELSE."""
        here, depth = self.code[self.pc - 1][0], 0
        while self.pc < len(self.code) and self.code[self.pc][0] == here:
            first = self.code[self.pc][1][0]
            self.pc += 1
            if to_else and first == ("id", "IF"):
                depth += 1
            elif to_else and first == ("id", "ELSE"):
                if not depth:
                    return
                depth -= 1

    # ---- variables and arrays ----------------------------------------------

    def _subscripts(self, line):
        line.expect("(")
        index = [self._int(line)]
        if line.accept(","):
            index.append(self._int(line))
        line.expect(")")
        return index

    def _dim(self, line):
        while True:
            name = self._name(line)
            sizes = [n + 1 for n in self._subscripts(line)]    # 0 to n
            if min(sizes) < 1:
                raise BasicError("BAD INDEX")
            cells = sizes[0] * (sizes[1] if len(sizes) > 1 else 1)
            used = sum(len(a[1]) for k, a in self.arrays.items() if k != name)
            if used + cells > MAX_CELLS:
                raise BasicError("ARRAY TOO BIG")
            self.arrays[name] = (sizes, ["" if name.endswith("$") else 0] * cells)
            if not line.accept(","):
                break
        self._end_of(line)

    def _cell(self, name, index):
        """The list and position holding an array element."""
        if name not in self.arrays:
            raise BasicError("NO ARRAY " + name)
        sizes, cells = self.arrays[name]
        if len(index) != len(sizes) or not all(
                0 <= i < n for i, n in zip(index, sizes)):
            raise BasicError("BAD INDEX")
        at = index[0]
        if len(index) > 1:
            at = at * sizes[1] + index[1]
        return cells, at

    def _target(self, line):
        """Somewhere to put a value: (name, subscripts or None)."""
        name = self._name(line)
        if line.peek() == ("op", "("):
            index = self._subscripts(line)
            self._cell(name, index)
            return name, index
        return name, None

    def _assign(self, target, value):
        name, index = target
        if name.endswith("$"):
            txt(value)
        else:
            num(value)
        if index is None:
            self.vars[name] = value
        else:
            cells, at = self._cell(name, index)
            cells[at] = value

    # ---- data files ----------------------------------------------------

    def close_files(self, ch=None):
        for c in ([ch] if ch else list(self.files)):
            entry = self.files.pop(c, None)
            if entry:
                try:
                    entry[0].close()
                except OSError:
                    pass

    def _channel(self, ch, mode=None):
        entry = self.files.get(ch)
        if entry is None:
            raise BasicError("FILE NOT OPEN")
        if mode and entry[1] != mode:
            raise BasicError("FILE IS FOR " + ("READING" if entry[1] == "r" else "WRITING"))
        return entry

    def _file_function(self, name, line):
        if name == "EOF":                       # EOF#F or EOF(F): TRUE at the end
            if line.accept("#"):
                ch = int(num(self._atom(line)))
            else:
                ch = int(num(self._args(line, 1, True)[0]))
            return 1 if self._read_ahead(self._channel(ch, "r")) is None else 0
        path = self._filename(txt(self._atom(line)), ext="txt")
        self._check_path(path)
        if len(self.files) >= MAX_FILES:
            raise BasicError("TOO MANY FILES")
        if name != "OPENIN":
            import os
            try:
                os.mkdir(path.rsplit("/", 1)[0])
            except OSError:
                pass
        try:
            f = open(path, {"OPENIN": "r", "OPENOUT": "w", "OPENUP": "a"}[name])
        except OSError:
            if name == "OPENIN":
                return 0                        # BBC style: 0 = not there
            raise BasicError("CANNOT OPEN FILE")
        ch = 1
        while ch in self.files:
            ch += 1
        self.files[ch] = [f, "r" if name == "OPENIN" else "w", []]
        return ch

    def _read_ahead(self, entry):
        """The next line of a file being read, without taking it; None at the end."""
        if not entry[2]:
            row = entry[0].readline()
            if not row:
                return None
            entry[2].append(row.rstrip("\r\n"))
        return entry[2][0]

    def _print_file(self, line):
        """PRINT #F, a, b$: each value on a line of its own."""
        f = self._channel(self._int(line), "w")[0]
        while line.accept(",") or line.accept(";"):
            if line.done():
                break
            f.write(fmt(self._expr(line)) + "\n")
        self._end_of(line)

    def _input_file(self, line):
        """INPUT #F, a, b$: a line of the file into each."""
        entry = self._channel(self._int(line), "r")
        targets = []
        while line.accept(","):
            targets.append(self._target(line))
        self._end_of(line)
        if not targets:
            raise BasicError("SYNTAX ERROR")
        for target in targets:
            row = self._read_ahead(entry)
            if row is None:
                raise BasicError("END OF FILE")
            entry[2].pop(0)
            if target[0].endswith("$"):
                self._assign(target, row[:MAX_TEXT])
            else:
                try:
                    self._assign(target, parse_number(row.strip()))
                except (ValueError, BasicError):
                    raise BasicError("NOT A NUMBER IN FILE")

    def _print(self, line):
        out, newline = "", True
        column = getattr(self.host, "column", lambda: 0)
        while not line.done():
            newline = True
            if line.accept(";"):
                newline = False
            elif line.accept(","):
                out += "  "
                newline = False
            elif line.peek() in (("id", "TAB"), ("id", "SPC")):
                word = line.take()[1]
                n = int(num(self._args(line, 1, True)[0]))
                if not 0 <= n <= MAX_TEXT:
                    raise BasicError("BAD " + word)
                if word == "SPC":
                    out += " " * n
                else:                          # TAB: to column n (0 = the left)
                    at = column() + len(out)
                    if at > n:
                        self.host.out(out + "\n")
                        out, at = "", column()
                    out += " " * (n - at)
            else:
                out += fmt(self._expr(line))
        self.host.out(out + ("\n" if newline else ""))

    def _for(self, line):
        name = self._name(line)
        line.expect("=")
        if name.endswith("$"):
            raise BasicError("TYPE MISMATCH")
        start = num(self._expr(line))
        line.expect("TO")
        limit = num(self._expr(line))
        step = num(self._expr(line)) if line.accept("STEP") else 1
        self._end_of(line)
        if step == 0:
            raise BasicError("STEP IS ZERO")
        self.vars[name] = start
        self.fors = [f for f in self.fors if f[0] != name]
        if (step > 0 and start > limit) or (step < 0 and start < limit):
            self._skip_loop(name)
            return
        if len(self.fors) >= 20:
            raise BasicError("FOR TOO DEEP")
        self.fors.append([name, limit, step, self.pc])

    def _open_loop(self, entry):
        """A REPEAT or WHILE starting: one entry each, however it was reached."""
        self.loops = [l for l in self.loops if l != entry]
        if len(self.loops) >= MAX_LOOPS:
            raise BasicError("LOOPS TOO DEEP")
        self.loops.append(entry)

    def _skip_while(self):
        """Past the WEND that matches the WHILE just run."""
        depth = 0
        while self.pc < len(self.code):
            tokens = self.code[self.pc][1]
            self.pc += 1
            if tokens[0] == ("id", "WHILE"):
                depth += 1
            elif tokens[0] == ("id", "WEND"):
                if depth == 0:
                    return
                depth -= 1
        raise BasicError("WHILE WITHOUT WEND")

    def _skip_loop(self, name):
        depth = 0
        while self.pc < len(self.code):
            tokens = self.code[self.pc][1]
            self.pc += 1
            if tokens[0] == ("id", "FOR"):
                depth += 1
            elif tokens[0] == ("id", "NEXT"):
                if depth == 0:
                    return
                depth -= 1
        raise BasicError("FOR WITHOUT NEXT")

    def _next(self, line):
        name = None if line.done() else self._name(line)
        while self.fors and name is not None and self.fors[-1][0] != name:
            self.fors.pop()
        if not self.fors:
            raise BasicError("NEXT WITHOUT FOR")
        name, limit, step, back = self.fors[-1]
        value = number(self.vars[name] + step)
        self.vars[name] = value
        # half a millionth of a step absorbs float rounding (STEP 0.1)
        slack = abs(step) * 5e-7 if isinstance(value, float) else 0
        if (value <= limit + slack) if step > 0 else (value >= limit - slack):
            self.pc = back
        else:
            self.fors.pop()

    # ---- expressions -----------------------------------------------------

    def _int(self, line):
        return int(num(self._expr(line)))

    def _expr(self, line):
        v = self._and(line)
        while line.accept("OR"):
            r = self._and(line)
            v = 1 if (num(v) or num(r)) else 0
        return v

    def _and(self, line):
        v = self._not(line)
        while line.accept("AND"):
            r = self._not(line)
            v = 1 if (num(v) and num(r)) else 0
        return v

    def _not(self, line):
        if line.accept("NOT"):
            return 0 if num(self._not(line)) else 1
        return self._compare(line)

    def _compare(self, line):
        v = self._sum(line)
        kind, op = line.peek()
        if kind == "op" and op in ("=", "<>", "<", ">", "<=", ">="):
            line.take()
            r = self._sum(line)
            if isinstance(v, str) != isinstance(r, str):
                raise BasicError("TYPE MISMATCH")
            if op == "=":
                ok = v == r
            elif op == "<>":
                ok = v != r
            elif op == "<":
                ok = v < r
            elif op == ">":
                ok = v > r
            elif op == "<=":
                ok = v <= r
            else:
                ok = v >= r
            return 1 if ok else 0
        return v

    def _sum(self, line):
        v = self._term(line)
        while True:
            if line.accept("+"):
                r = self._term(line)
                if isinstance(v, str):
                    v = v + txt(r)
                    if len(v) > MAX_TEXT:
                        raise BasicError("TEXT TOO LONG")
                else:
                    v = number(v + num(r))
            elif line.accept("-"):
                v = number(num(v) - num(self._term(line)))
            else:
                return v

    def _term(self, line):
        v = self._unary(line)
        while True:
            if line.accept("*"):
                v = number(num(v) * num(self._unary(line)))
            elif line.accept("/"):
                r = num(self._unary(line))
                num(v)
                if isinstance(v, int) and isinstance(r, int) and r and v % r == 0:
                    v = v // r
                else:
                    v = v / r
            elif line.accept("MOD"):
                v = num(v) % num(self._unary(line))
            else:
                return v

    def _unary(self, line):
        if line.accept("-"):
            return -num(self._unary(line))
        if line.accept("+"):
            return num(self._unary(line))
        v = self._atom(line)
        if line.accept("^"):
            e = num(self._unary(line))
            num(v)
            whole = isinstance(v, int) and isinstance(e, int) and e >= 0
            r = float(v) ** e
            if whole and abs(r) < 1e15:
                return v ** e
            return number(r)
        return v

    def _atom(self, line):
        kind, v = line.take()
        if kind == "num":
            return number(v)
        if kind == "str":
            return v[:MAX_TEXT]
        if kind == "op" and v == "(":
            r = self._expr(line)
            line.expect(")")
            return r
        if kind != "id":
            raise BasicError("SYNTAX ERROR")
        if v in ("TRUE", "FALSE"):
            return 1 if v == "TRUE" else 0
        if v == "PI":
            return math.pi
        if v == "TIME":                          # hundredths of a second
            return -self.host.ticks_left(self.clock) // 10
        if v in FILE_FUNCTIONS:
            return self._file_function(v, line)
        if v in TEXT_FUNCTIONS:
            return self._text(v, line)
        if v in MATHS:
            return self._maths(v, line)
        if v in HOST_FUNCTIONS:
            method, count = HOST_FUNCTIONS[v]
            return getattr(self.host, method)(*self._args(line, count, True))
        if v in RESERVED:
            raise BasicError("SYNTAX ERROR")
        if line.peek() == ("op", "("):
            cells, at = self._cell(v, self._subscripts(line))
            return cells[at]
        if v not in self.vars:
            raise BasicError("UNKNOWN " + v)
        return self.vars[v]

    def _text(self, name, line):
        line.expect("(")
        if name == "STR$":
            x = num(self._expr(line))
            line.expect(")")
            return fmt(x)
        if name == "INSTR":           # INSTR([start,] text, find): 1 on, 0 = not there
            s, start = self._expr(line), 1
            if not isinstance(s, str):
                start = int(s)
                line.expect(",")
                s = txt(self._expr(line))
            line.expect(",")
            find = txt(self._expr(line))
            line.expect(")")
            if start < 1:
                raise BasicError("BAD POSITION")
            if start > len(s) + 1:
                return 0
            return s.find(find, start - 1) + 1
        s = txt(self._expr(line))
        if name in ("UPPER$", "LOWER$"):
            line.expect(")")
            return s.upper() if name == "UPPER$" else s.lower()
        if name == "VAL":             # 0 if the text is not a number
            line.expect(")")
            try:
                return parse_number(s)
            except (ValueError, BasicError):
                return 0
        if name == "LEN":
            line.expect(")")
            return len(s)
        line.expect(",")
        n = self._int(line)
        if name == "MID$":            # MID$(s, first [, how many]), first is 1
            count = self._int(line) if line.accept(",") else MAX_TEXT
            line.expect(")")
            if n < 1 or count < 0:
                raise BasicError("BAD POSITION")
            return s[n - 1:n - 1 + count]
        line.expect(")")
        if n < 0:
            raise BasicError("BAD POSITION")
        if name == "LEFT$":
            return s[:n]
        return s[max(0, len(s) - n):]

    def _maths(self, name, line):
        line.expect("(")
        if name == "RND" and line.accept(")"):
            return random.getrandbits(24) / 16777216
        x = num(self._expr(line))
        line.expect(")")
        if name == "INT":
            return math.floor(x)
        if name == "ABS":
            return abs(x)
        if name == "SQR":
            return math.sqrt(x)
        if name == "SIN":
            return math.sin(x)
        if name == "COS":
            return math.cos(x)
        if name == "ATN":
            return math.atan(x)
        if x < 1:
            raise BasicError("MATHS ERROR")
        return random.randint(1, int(x))
