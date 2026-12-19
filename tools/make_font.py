"""Turn a ctx font header (components/ctx/fonts/*.h in the badge firmware
source) into the binary that ctx.load_font_ctx() takes on the badge.

    python3 tools/make_font.py Cousine-Regular.h fonts/cousine.ctxf

Each entry {code, a, b} becomes 9 packed bytes: code (1 byte), a, b (4 bytes,
little endian), as in the header's packed struct."""
import re
import struct
import sys

ENTRY = re.compile(r"^\{('(?:\\.|[^'])'|\d+),\s*0x([0-9a-fA-F]{8}),\s*0x([0-9a-fA-F]{8})\}")
ESCAPES = {"\\'": "'", "\\\\": "\\", "\\n": "\n", "\\t": "\t", "\\0": "\0"}


def code_of(token):
    if token.startswith("'"):
        inner = token[1:-1]
        return ord(ESCAPES.get(inner, inner))
    return int(token)


def convert(header):
    out = bytearray()
    for line in open(header, encoding="utf-8"):
        m = ENTRY.match(line.strip())
        if m:
            out += struct.pack("<BII", code_of(m.group(1)), int(m.group(2), 16), int(m.group(3), 16))
    return bytes(out)


if __name__ == "__main__":
    data = convert(sys.argv[1])
    with open(sys.argv[2], "wb") as f:
        f.write(data)
    print("%d entries, %d bytes" % (len(data) // 9, len(data)))
