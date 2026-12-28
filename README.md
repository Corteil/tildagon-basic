# TildaBASIC

A tiny BASIC for the EMF Tildagon badge, typed on the Keebdexpansion keyboard:
graphics and turtle, LED ring and hexpansion LEDs, sound, tilt and GPS. Save to
the badge or an SD card. Example games included.

New to BASIC? Start with the [guide](GUIDE.md): examples for everything, and a glossary.

## Install

    mpremote fs mkdir :/apps/tildagon_basic
    mpremote fs cp __init__.py app.py badge.py basic.py sound.py terminal.py setup_menu.py metadata.json tildagon.toml :/apps/tildagon_basic/
    mpremote reset

The keyboard needs its own driver running (it installs itself when plugged in).
For the example programs, see [Examples](#examples).

## Keys

| Key | Does |
|---|---|
| ENTER | Run the line, or store it if it starts with a number |
| UP | Recall the last command (scrolled back: up a line) |
| DOWN | Scrolled back: down a line |
| TRIANGLE / CROSS | Page up / page down, half a screen; a page of a menu |
| SQUARE | `RUN` |
| CIRCLE | `LIST` |
| CLOUD, Shift + CLOUD | Save, load, as in the FILE menu |
| DIAMOND | Puts `FIND "` on the prompt: type what to look for |
| LEFT / RIGHT | Move the cursor; typing goes in at the cursor, BACKSPACE deletes before it |
| ESC, or badge C | The menu: RUN, LIST, FILE, SETTINGS, EXIT. ESC first clears what is typed, or stops a program |
| Badge F | Stop a program; press again to leave (or type `EXIT`) |
| Badge A / D, or joystick up / down | Scroll the screen |

On a keyboard without shape keys, F1 to F6 are SQUARE, TRIANGLE, CROSS, CIRCLE, CLOUD and
DIAMOND. All but TRIANGLE and CROSS need an empty prompt or the menu. The Keyboard
Hexpansion's stock driver doesn't send the shape keys; the menu does the same jobs.

While scrolled back, the bottom row of the window is highlighted; ENTER on a
program line (from `LIST`) puts it on the prompt to change. After a `LIST`, the
program's first line and the bottom are the ends: DOWN at the prompt goes
straight to the first line, and past either end carries on from the other. Typing anything
goes back to the bottom. The screen keeps the last 2500 lines.

A line number on its own deletes that line. `EDIT 20` puts line 20 on the
prompt to change; ENTER stores it, ESC leaves it as it was.

When a program stops with an error (or BREAK) in a line, such as
`?DIVIDE BY ZERO IN 20`, pressing ENTER on the empty prompt puts line 20 on
the prompt to fix.

## Saving and loading

    SAVE MYGAME      saves the program in memory as MYGAME.bas
    DIR              lists the saved programs (DIR SD or DIR FLASH for one place)
    LOAD MYGAME      loads one (replaces the program in memory)
    RUN              runs it
    LIST             shows its lines
    DELETE MYGAME    removes the saved file (the program in memory stays)
    NEW              clears the program in memory

ESC and FILE does the same without typing the commands: SAVE, SAVE AS, LOAD,
NEW and DELETE. LOAD and DELETE list your programs. It asks before losing
changes that aren't saved, or deleting; the typed commands don't.

Programs go on the SD card (`/sdcard/basic`, or `/sdcard_1/basic` with the
dual micro-SD hexpansion) whenever one is in, and on the badge (`/basic`)
otherwise. Both are outside the app folder, so updates keep
them. SETTINGS > FILES can fix them to one place instead. To reach the other
place, put it before the name: `LOAD FLASH:GAME`, `SAVE SD:GAME`,
`DELETE FLASH:OLD`.
With more than one SD card in, TildaBASIC asks which to use the first time it
needs one, then carries on with what you typed. It remembers the card by its
name, in any port, and a card without a name by its place. Change it with
SETTINGS > FILES > CARD.
Names are up to 24 letters, digits, `_` or `-` (they are stored in capitals).
`AUTORUN MYGAME` offers to run it each time you open the app. It remembers where
the program is (or say `AUTORUN SD:MYGAME` / `AUTORUN FLASH:MYGAME`), and the
choice is kept on flash, so it works whether or not a card is in.

## Language

Commands (typed at the prompt): `RUN`, `LIST [n[-m]]`, `NEW`, `SAVE name`,
`LOAD name`, `DIR [SD|FLASH]`, `DELETE name`, `HELP`, `AUTO [start[,step]]`,
`AUTORUN [SD:|FLASH:]name`, `AUTORUN OFF`, `EDIT n`, `RENUM [start[,step]]`,
`FIND "text"`, `SETTINGS`.

`FIND "TORCH"` lists the lines with TORCH in them (any case). Scroll to one
and press ENTER to change it.

`RENUM` numbers the lines 10, 20, 30... (or from `start` in steps of `step`)
and changes the numbers after `GOTO`, `GOSUB`, `THEN`, `ELSE` and `RESTORE`
to match. A worked-out jump such as `GOTO 100 + R * 10` is left as it is.

`AUTO` types line numbers for you; ENTER on a bare number (or ESC) ends it.
After `AUTORUN name`, opening the app shows a screen offering to run that
program: ENTER (or badge C) runs it, ESC (or badge F) goes to the prompt.

Statements: `PRINT`, `LET` (optional), `INPUT`, `IF .. THEN .. ELSE`, `GOTO`,
`GOSUB`, `RETURN`, `DEF PROC name` .. `ENDPROC`, `PROC name`,
`FOR .. TO .. STEP`, `NEXT`, `REPEAT` .. `UNTIL test`, `WHILE test` .. `WEND`,
`ON n GOTO a, b, ..` (or `GOSUB`), `TIME = n`, `DIM`, `DATA`, `READ`,
`RESTORE [line]`, `WAIT ms`, `PAUSE ms`, `REM`, `END`, `STOP`, `EXIT`.
`EXIT` leaves the app, at the prompt or from a program (say at the end of an
`AUTORUN` program), as badge F does.
`REPEAT` loops run at least once; `WHILE` loops may not run at all. `ON n`
goes to the nth line in the list, and carries on if n is out of range.
`TIME` counts hundredths of a second, and `TIME = 0` sets it. In `PRINT`, `TAB(n)` moves to
column n (0 is the left edge) and `SPC(n)` prints n spaces.
Separate statements with `:`. `GOTO` and `GOSUB` take an expression
(`GOTO 100 + R * 10`).

Keywords need a space or symbol after them (`FOR I=1 TO 10`). Variable names
are up to 32 characters; there is no declaring.

### Numbers

Maths: `+ - * / ^ MOD`, `= <> < > <= >=`, `AND OR NOT`, `TRUE` (1), `FALSE` (0),
`INT ABS SQR SIN COS ATN PI`, `RND(n)` (1 to n), `RND()` (0 to 1). Angles are radians.

### Text

Names ending in `$` hold text (up to 255 characters): `A$ = "HI"`, `INPUT N$`.
Join with `+`, compare with `=` `<>` `<` `>` (case matters: use `UPPER$` to
compare typed words). `LEN(A$)`, `LEFT$(A$,n)`, `RIGHT$(A$,n)`,
`MID$(A$,first[,n])`, `UPPER$(A$)`, `LOWER$(A$)`, `INSTR([start,] A$, B$)`
(where B$ starts in A$, from 1; 0 if it isn't there). `STR$(n)` turns a number
into text and `VAL(A$)` text into a number (0 if it isn't one). `INKEY$` gives
the next key pressed, or "".

### Arrays and DATA

`DIM A(10)`, `DIM N$(5)`, `DIM M(8,8)`; subscripts start at 0, up to 1000
elements in all.

`DATA` holds quoted text and numbers (`DATA "CAVE", 3, -1`); `READ A$, N`
takes the next ones in order, and `RESTORE` starts again from the first, or
`RESTORE 2000` from that line. `?OUT OF DATA` when there are none left.

### Data files

Programs can keep data between runs, in text files next to the programs (on
the SD card when one is in), in the style of BBC BASIC:

    10 F = OPENOUT "SCORES"
    20 PRINT #F, NAME$, SCORE
    30 CLOSE #F

`OPENOUT "NAME"` makes a new file (or empties one), `OPENUP "NAME"` adds to
the end of one (making it if needed) and `OPENIN "NAME"` reads one. Each gives
a channel number for `PRINT #F, ..`, `INPUT #F, ..` and `CLOSE #F`; `OPENIN`
gives 0 if there is no such file. `SD:` and `FLASH:` work as with `SAVE`, and
for a name made from text use brackets: `OPENOUT("DAY" + STR$(D))`.

`PRINT #F` puts each value on a line of its own, and `INPUT #F` reads a line
into each variable (text keeps its commas). `EOF#F` (or `EOF(F)`) is TRUE when
there is nothing more to read. `CLOSE` or `CLOSE #0` closes them all, and
files close by themselves when a program ends or stops. Up to 4 can be open.

`DIR` lists data files after the programs, with a `#` in front, and
`DELETE #SCORES` removes one. They are plain text: `SCORES.txt` in the
programs folder.

### Size

Programs can be up to 2000 lines. `RUN` takes about 330 bytes a line, so a
2000-line program uses about 620 KB; `?OUT OF MEMORY` if the badge hasn't room.

## Badge commands

| Command | Does |
|---|---|
| `CLS`, `INK r,g,b` | Clear; set the drawing colour |
| `PLOT x,y`, `LINE x1,y1,x2,y2`, `CIRCLE x,y,r` | Draw; 0,0 is the centre, edges are about 120 away |
| `FD n`, `BK n`, `LT deg`, `RT deg` | Turtle: forward, back, turn |
| `PENUP`, `PENDOWN`, `HOME`, `SETXY x,y`, `SETH deg` | Turtle pen and position |
| `SHOWTURTLE`, `HIDETURTLE` | Show or hide the turtle; hidden stays hidden until `SHOWTURTLE`, `CLS`, `RUN` or `NEW` |
| `SPEED n` | Turtle speed: 0 draws at once, 1 (slow) to 10 animate each move |
| `LED n,r,g,b` | Badge ring LED 1-12, or 0 for all |
| `BUTTON("A")` | 1 while held: A-E, UP, DOWN, LEFT, RIGHT, or a key |
| `TILTX`, `TILTY` | Accelerometer |

The ring stays as you set it until `NEW`, `RUN` or leaving the app.

With `SPEED` 1 to 10 the line grows and the turtle slides and turns: 30 pixels
and 90 degrees a second at 1, ten times that at 10. The program waits for each
move the way it waits for `WAIT`, so the badge keeps running and ESC stops it.

## Hexpansion LEDs (neopixels capability)

`HCOUNT`, `HSIZE(d)`, `HLED d,n,r,g,b`, `HFILL d,r,g,b`, `HWIDTH d,w`,
`HPLOT d,x,y,r,g,b` (1,1 is top left), `HSHOW`.

Devices and LEDs count from 1. `HPLOT` assumes the driver numbers LEDs row by
row. When a program ends, BASIC gives the LEDs back and the driver may redraw
them, so end with a loop or `WAIT` to keep a picture up.

## Sound

`BEEP`, `TONE hz,ms`, `NOTE "C#4",ms`, `VOLUME 0-10` (starts at 4),
`SOUNDPORT 1-6` (starts at 2), `SOUNDPINS bclk,ws,data` (high-speed pins 1-4,
starts at 1,2,3).

An I2S amp cannot be detected: with none fitted, the commands run silently.

## Haptics and GPS

`BUZZ` or `BUZZ ms`. `GPSFIX`, `LAT`, `LON`, `SPEED_KN`, `BEARING`.

## Settings

Press ESC and pick SETTINGS, or type `SETTINGS`, for the settings menu. UP / DOWN (or badge A / D) pick a line,
LEFT / RIGHT or ENTER (badge E / B / C) change it, ESC (badge F) goes back.
Whatever was on the screen comes back when you leave.

| Page | Setting | Choices |
|---|---|---|
| FONT | SIZE | SMALL (24 x 11), MEDIUM (18 x 9), LARGE (14 x 7) |
| FONT | COLOUR | GREEN, AMBER, WHITE, CYAN |
| FONT | CURSOR | LINE or BLOCK; it flashes, and stays on while you type |
| SOUND | VOLUME, PORT, PINS | as `VOLUME`, `SOUNDPORT`, `SOUNDPINS`; TEST beeps |
| FILES | SAVE TO | AUTO (SD card if one is in, else flash), FLASH (`/basic`) or SD CARD (`/sdcard/basic`) |
| FILES | CARD | which SD card, when more than one is in; the one in use says IN USE |
| TURTLE | SPEED | 0 to 10, the speed each program starts with |

The badge has one typeface built in, so FONT sets size and colour. A port with
the keyboard in it is skipped. Settings are kept in the badge's `/settings.json`
and used each time the app starts; `VOLUME`, `SOUNDPORT` and `SOUNDPINS` in a
program change the sound until you leave the app. AUTO (the usual) decides
each time you save, load or list, so programs on the badge are not shown while
a card is in. With SD CARD chosen and no card in, `SAVE`, `LOAD`, `DIR` and
`DELETE` say `?NO SD CARD`. The SD card appears about 20 seconds after the
badge starts, so before then AUTO uses the badge; an `AUTORUN` program on the
card is still offered, and says `?NO SD CARD` if the card isn't in yet.

## Examples

`examples/` holds programs to try. The first time TildaBASIC starts, it copies
HELLO, GUESS, RAINBOW, FLOWER and ADVENTURE into your programs folder (once
only, and never over a program of the same name). To add the rest by hand:

    mpremote fs mkdir :/basic
    mpremote fs cp examples/*.bas :/basic/

Then `DIR` lists them and `LOAD SPIRAL` + `RUN` runs one.

| Program | Shows |
|---|---|
| `HELLO` | `INPUT`, text and `MID$` (prints your name backwards) |
| `GUESS` | `RND`, `IF .. THEN`, a guessing game |
| `RAINBOW` | `LED` and `SIN`: colours round the ring (ESC stops) |
| `SPIRAL` | Turtle drawing in changing colours |
| `FLOWER` | `SPEED` and `HIDETURTLE`: one petal slowly, then the rest at once |
| `STAR` | `CIRCLE`, `LINE` and a `GOSUB` |
| `TILT` | `TILTX`/`TILTY` and `BUZZ`: roll a ball (ESC stops) |
| `TUNE` | `NOTE` and the ring: Twinkle Twinkle Little Star |
| `REACTION` | `TIME`, `REPEAT .. UNTIL`, `WHILE .. WEND`: a reaction-time game |
| `MENU` | `ON n GOSUB` and `WHILE .. WEND`: pick lights, a tune or a star |
| `ADVENTURE` | `DATA`, `READ`, `UPPER$`, `INSTR`: *Lights Out*, a tiny text adventure (type HELP) |
| `NOTES` | `OPENIN`, `OPENUP`, `PRINT #`, `INPUT #`, `EOF`: a list kept in a file |

## Tests

    python3 tests/test_basic.py
    python3 tests/test_examples.py
    python3 tests/test_settings.py
    python3 tests/test_cards.py
    python3 tests/test_menu.py

Runs on a PC with stand-ins for the badge modules.

## Releasing

Set the version in `metadata.json` and `tildagon.toml`, and commit. Then:

    python3 tools/make_release.py 0.5.2             # build into build/ and check
    python3 tools/make_release.py 0.5.2 --commit    # put it on the release branch, tagged
    python3 tools/make_release.py 0.5.2 --push

The app store installs what the tag points at: only the files the badge needs, listed in
`tools/release.json`, with the Python compiled. That takes the `mpy-cross` of the badge's
MicroPython, from `MPY_CROSS` or the path. Make the GitHub release from that tag.

## Licence

MIT, see `LICENSE`. The text uses Cousine, a monospaced font (Apache 2.0)
the app loads itself so columns line up like an 80s screen; see
`fonts/README.md`.
