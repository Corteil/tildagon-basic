"""A scrolling text screen. No badge imports.

Lines are kept whole and wrapped when shown, so a new text size re-wraps them.
"""

COLS = 18
ROWS = 9
KEEP = 100           # lines kept
LONGEST = 240        # a line longer than this is split when written


class Terminal:
    def __init__(self):
        self.cols, self.rows = COLS, ROWS
        self.clear()

    def clear(self):
        self.lines = [""]
        self.scroll = 0

    def resize(self, cols, rows):
        self.cols, self.rows = cols, rows
        self.scroll = 0

    def write(self, text):
        for c in text:
            if c == "\n":
                self.lines.append("")
            else:
                if len(self.lines[-1]) >= LONGEST:
                    self.lines.append("")
                self.lines[-1] += c
        del self.lines[:-KEEP]
        self.scroll = 0

    def _wrap(self, line):
        cols = self.cols
        return [line[i:i + cols] for i in range(0, len(line), cols)] or [""]

    def _count(self):
        return sum((len(l) - 1) // self.cols + 1 if l else 1 for l in self.lines)

    def page(self, up):
        most = max(0, self._count() - self.rows)
        self.scroll = max(0, min(most, self.scroll + (4 if up else -4)))

    def view(self, typed, prompt=True):
        """The rows to show, with the line being typed and a cursor."""
        lines = self.lines
        last = lines[-1]
        if prompt:
            rows = self._wrap(last + typed + "_")
        else:
            rows = [last] if last else []
        need = self.rows + self.scroll
        i = len(lines) - 2
        while i >= 0 and len(rows) < need:
            rows[:0] = self._wrap(lines[i])
            i -= 1
        end = len(rows) - self.scroll
        return rows[max(0, end - self.rows):end]
