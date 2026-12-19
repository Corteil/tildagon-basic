"""A scrolling text screen. No badge imports.

Lines are kept whole and wrapped when shown, so a new text size re-wraps them.
"""

COLS = 18
ROWS = 9
KEEP = 2500          # lines kept: a whole 2000-line LIST and some
LONGEST = 240        # a line longer than this is split when written


class Terminal:
    def __init__(self):
        self.cols, self.rows = COLS, ROWS
        self.cursor_at = None
        self.window_at = 0
        self.row_lines = []          # line index of each window row, from view()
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

    def page(self, up, n=4):
        """Scroll back (up) or forward n rows. Goes as far as the first row
        sitting on the window's bottom (highlighted) row; past either end it
        carries on from the other end."""
        most = max(0, self._count() - 1)
        if up:
            self.scroll = 0 if self.scroll >= most else min(most, self.scroll + n)
        else:
            self.scroll = most if self.scroll <= 0 else max(0, self.scroll - n)

    def scroll_to(self, i):
        """Scroll so line i's first row is on the window's bottom row."""
        lines = self.lines
        rows = len(self._wrap(lines[-1] + " "))      # the prompt line, as drawn
        for k in range(i, len(lines) - 1):
            rows += len(self._wrap(lines[k]))
        self.scroll = rows - 1 if i < len(lines) - 1 else 0

    def selected_index(self):
        """While scrolled back: the index in lines of the highlighted line."""
        if not self.scroll:
            return None
        self.view("", True, None, 0)
        return self.row_lines[-1] if self.row_lines else None

    def selected(self):
        """While scrolled back: the line shown on the window's bottom row
        (the row that is highlighted), else None."""
        if not self.scroll:
            return None
        self.view("", True, None, 0)             # as drawn at the prompt
        at = len(self.row_lines) - 1
        return self.lines[self.row_lines[at]] if at >= 0 else None

    def view(self, typed, prompt=True, cursor=None, extra=0):
        """The rows to show, with the line being typed. Sets cursor_at to
        (row, column) of the cursor in them (at `cursor` in typed, else its end),
        or None when it is not on screen. With extra, up to that many rows
        either side of the window come too; window_at is where the window's
        first row is in the list."""
        lines = self.lines
        last = lines[-1]
        self.cursor_at = None
        crow = ccol = 0
        if prompt:
            rows = self._wrap(last + typed + " ")      # room for the cursor at the end
            at = len(last) + (len(typed) if cursor is None else cursor)
            crow, ccol = at // self.cols, at % self.cols
        else:
            rows = [last] if last else []
        which = [len(lines) - 1] * len(rows)           # the line each row is part of
        need = self.rows + self.scroll + extra
        i = len(lines) - 2
        while i >= 0 and len(rows) < need:
            before = self._wrap(lines[i])
            rows[:0] = before
            which[:0] = [i] * len(before)
            crow += len(before)
            i -= 1
        end = len(rows) - self.scroll
        start = max(0, end - self.rows)
        if prompt and start <= crow < end:
            self.cursor_at = (crow - start, ccol)
        first = max(0, start - extra)
        self.window_at = start - first
        self.row_lines = which[start:end]
        return rows[first:min(len(rows), end + extra)]
