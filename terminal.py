"""A scrolling text screen. No badge imports."""

COLS = 18
ROWS = 9
KEEP = 100


class Terminal:
    def __init__(self):
        self.clear()

    def clear(self):
        self.lines = [""]
        self.scroll = 0

    def write(self, text):
        for c in text:
            if c == "\n":
                self.lines.append("")
            else:
                if len(self.lines[-1]) >= COLS:
                    self.lines.append("")
                self.lines[-1] += c
        del self.lines[:-KEEP]
        self.scroll = 0

    def page(self, up):
        most = max(0, len(self.lines) - ROWS)
        self.scroll = max(0, min(most, self.scroll + (4 if up else -4)))

    def view(self, typed, prompt=True):
        """The rows to show, with the line being typed and a cursor."""
        lines = self.lines[:]
        last = lines.pop()
        if prompt:
            edit = last + typed + "_"
            lines += [edit[i:i + COLS] for i in range(0, len(edit), COLS)]
        elif last:
            lines.append(last)
        end = len(lines) - self.scroll
        return lines[max(0, end - ROWS):end]
