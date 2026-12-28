# TildaBASIC guide

Type short programs on the badge with the Keebdexpansion keyboard. Start with any example below.

## Getting started

Type a line and press ENTER to run it straight away:

    PRINT 6 * 7

Start a line with a number to store it in a program. Then type `RUN`.

    10 PRINT "HELLO EMF"
    RUN

Type `NEW` before trying each example, because lines with the same numbers are replaced.

| To | Do this |
|---|---|
| Change a line | `EDIT 20` puts line 20 on the prompt; change it and press ENTER |
| Move along the line | LEFT and RIGHT; typing goes in at the cursor |
| Delete a line | Type its number alone |
| See the program | `LIST` |
| Repeat your last command | UP |
| Stop a program | ESC, or badge button F |
| Open the menu | ESC on an empty prompt, or badge button C |
| Run, or list, with one key | SQUARE / F1 runs, CIRCLE / F4 lists |
| Save, or load, with one key | CLOUD / F5 saves; hold Shift as well to load |
| Find something | DIAMOND / F6, type it and press ENTER |
| Leave the app | `EXIT`, or badge button F at the prompt |
| Scroll the screen | TRIANGLE and CROSS (half a screen), or badge buttons A and D. Then UP and DOWN go a line at a time |
| Change a line you can see | `LIST`, scroll until the line is highlighted, press ENTER |
| Fix the line an error stopped in | Press ENTER straight after the error message |

To make the text bigger or smaller, change its colour, or set where programs
are saved, type `SETTINGS`. See [Settings](#settings).

## Printing, variables and maths

    10 RADIUS = 2.5
    20 AREA = PI * RADIUS ^ 2
    30 PRINT "AREA "; AREA

This prints `AREA 19.635`. A `;` joins items together.

- Ordinary variables hold numbers; names ending in `$` hold text. Names can be long, such as `PLAYER_SCORE`.
- Leave a space after keywords: `FOR I = 1`, not `FORI=1`.
- Operators are `+ - * / ^ MOD`.
- `RND(20)` gives a whole number from 1 to 20.

## Decisions, loops and subroutines

A guessing game:

    10 SECRET = RND(20)
    20 INPUT "GUESS"; G
    30 IF G < SECRET THEN PRINT "HIGHER" : GOTO 20
    40 IF G > SECRET THEN PRINT "LOWER" : GOTO 20
    50 PRINT "GOT IT"

Everything after `THEN` on that line runs only if the test is true. `ELSE` runs when it is false:

    10 INPUT "AGE"; A
    20 IF A < 18 THEN PRINT "CHILD" ELSE PRINT "ADULT"

A loop that calls a subroutine:

    10 FOR I = 1 TO 5
    20 GOSUB 100
    30 NEXT I
    40 END
    100 PRINT I; " SQUARED "; I * I
    110 RETURN

A procedure is a subroutine with a name, so you don't have to remember line numbers:

    10 PROC STARS
    20 PRINT "HELLO"
    30 PROC STARS
    40 END
    50 DEF PROC STARS
    60 PRINT "*****"
    70 ENDPROC

`PROC STARS` runs the lines from `DEF PROC STARS` to `ENDPROC`, then carries on after the `PROC`. If the program runs into a `DEF PROC` by itself, it goes round it.

## Other loops, and timing

`REPEAT` ... `UNTIL` goes round until the test comes true. `WHILE` ... `WEND` tests first, so it can run no times at all:

    10 N = 1
    20 REPEAT : PRINT N; " "; : N = N * 2 : UNTIL N > 100
    30 WHILE N > 1 : N = N / 2 : WEND

`ON` picks a line by number, which suits menus:

    10 INPUT "1, 2 OR 3"; C
    20 ON C GOSUB 100, 200, 300
    30 GOTO 10

`TIME` counts in hundredths of a second, so a reaction game can be:

    10 PRINT "WAIT..." : WAIT 1000 + RND(3000)
    20 PRINT "NOW!" : TIME = 0
    30 IF INKEY$ = "" THEN 30
    40 PRINT TIME / 100; " SECONDS"

## Lining things up

The screen is monospaced, so columns line up. In `PRINT`, `TAB(n)` moves to column n (0 is the left edge) and `SPC(n)` prints n spaces:

    10 PRINT "NAME"; TAB(10); "SCORE"
    20 PRINT "ANN"; TAB(10); 120
    30 PRINT "BOB"; TAB(10); 95

## Waiting

`WAIT ms` (the same as `PAUSE`) pauses a program without freezing the badge. ESC still stops it. 1000 is one second.

    10 FOR I = 5 TO 1 STEP -1
    20 PRINT I
    30 WAIT 1000
    40 NEXT I
    50 PRINT "GO!"

## Text variables

Names ending in `$` hold text, up to 255 characters.

    10 INPUT "NAME"; N$
    20 PRINT "HELLO " + N$
    30 FOR I = 1 TO LEN(N$)
    40 PRINT MID$(N$, I, 1)
    50 NEXT I

Join text with `+` and compare it with `=`, `<>`, `<` and `>`. `STR$(n)` turns a number into text, and `VAL(A$)` turns text into a number (0 if it isn't one).

Comparisons care about capitals: `"go" = "GO"` is false. `UPPER$` and `LOWER$`
change the case, and `INSTR` finds one piece of text inside another (0 if it
isn't there). Together they split a typed command into words:

    10 INPUT "COMMAND"; C$
    20 C$ = UPPER$(C$)
    30 P = INSTR(C$, " ")
    40 IF P = 0 THEN PRINT "ONE WORD" : END
    50 PRINT "VERB: "; LEFT$(C$, P - 1)
    60 PRINT "NOUN: "; MID$(C$, P + 1)

Typing `get lamp` prints `VERB: GET` and `NOUN: LAMP`.

## Arrays and INKEY$

`DIM` makes an array. `DIM A(10)` has elements 0 to 10, `DIM M(8,8)` makes a grid and `DIM N$(5)` holds text. All arrays together hold up to 1000 elements.

    10 DIM A(5)
    20 FOR I = 0 TO 5 : A(I) = I * I : NEXT I
    30 PRINT A(4)

`INKEY$` gives the next key pressed without waiting, or `""` if there is none. Special keys give names such as `"UP"` or `"ENTER"`.

    10 K$ = INKEY$
    20 IF K$ = "" THEN 10
    30 PRINT "YOU PRESSED " + K$
    40 GOTO 10

## DATA and READ

`DATA` lines hold a list of text and numbers. `READ` takes the next ones, in
order, wherever the `DATA` lines are in the program.

    10 FOR I = 1 TO 3
    20 READ ANIMAL$, LEGS
    30 PRINT ANIMAL$; " HAS "; LEGS; " LEGS"
    40 NEXT I
    50 DATA "SPIDER", 8, "CAT", 4, "BIRD", 2

`RESTORE` goes back to the first item, and `RESTORE 50` to the first item on
line 50. Reading past the end gives `?OUT OF DATA`. The ADVENTURE example keeps
its rooms and objects in `DATA` lines.

## Screen and LEDs

`0,0` is the centre of the screen, and colours run from 0 to 255.

    10 CLS
    20 INK 0,255,255
    30 FOR R = 20 TO 100 STEP 20
    40 CIRCLE 0,0,R
    50 NEXT R

Light the badge ring one LED at a time. `LED 0,0,0,0` turns them all off.

    10 FOR I = 1 TO 12
    20 LED I,0,40,0
    30 WAIT 100
    40 NEXT I

Light a hexpansion's LEDs, such as the keyboard's, for three seconds. With no LED
hexpansion plugged in, these give `?NO DEVICE 1`.

    10 PRINT "DEVICES "; HCOUNT
    20 HFILL 1,0,0,40
    30 HSHOW
    40 WAIT 3000

On an LED matrix, set its width, then plot by column and row. `1,1` is top left.

    10 HWIDTH 1,8
    20 HPLOT 1,2,3,40,0,0
    30 HSHOW
    40 WAIT 3000

## Turtle graphics

The turtle starts in the centre, facing up, and draws as it moves. Turns are in degrees.

    10 CLS
    20 FOR I = 1 TO 4
    30 FD 60
    40 RT 90
    50 NEXT I

A star:

    10 CLS
    20 INK 255,255,0
    30 FOR I = 1 TO 5
    40 FD 90
    50 RT 144
    60 NEXT I

`SPEED` slows the turtle down so you can watch it draw: 1 is slowest, 10 is
fastest and 0 (the usual) draws at once. The badge keeps running while the
turtle moves, and ESC still stops the program. `HIDETURTLE` hides the turtle
until `SHOWTURTLE`, `CLS`, `RUN` or `NEW`.

    10 CLS
    20 SPEED 3
    30 FOR I = 1 TO 4 : FD 60 : RT 90 : NEXT I
    40 HIDETURTLE

## Sound, buttons and other hardware

Sound needs an I2S amp, on port 2 unless you change it with `SOUNDPORT`.

    10 NOTE "C4",200
    20 NOTE "E4",200
    30 NOTE "G4",200
    40 NOTE "C5",400

Beep while button A is held. Press ESC to stop.

    10 IF BUTTON("A") THEN BEEP : PRINT "BEEP"
    20 WAIT 100
    30 GOTO 10

Change the ring colour by tilting the badge:

    10 LED 0,0,0,0
    20 IF TILTX > 4 THEN LED 0,40,0,0
    30 IF TILTX < -4 THEN LED 0,0,0,40
    40 WAIT 100
    50 GOTO 20

## AUTO and autorun

`AUTO` types line numbers for you, starting at 10 in steps of 10. `AUTO 100,5` starts at 100 in steps of 5. Press ENTER on a bare number, or ESC, to finish.

`AUTORUN GAME` offers the saved program `GAME` each time you open the app (unless a program is running). Press ENTER (or badge C) to run it, or ESC (or badge F) to go back to the prompt with your screen as you left it. `AUTORUN OFF` removes it.

It remembers where `GAME` is, the SD card or flash. `AUTORUN SD:GAME` or `AUTORUN FLASH:GAME` picks the place yourself. If the program is on the card and the card isn't in, ENTER says `?NO SD CARD`.

## Saving and errors

    SAVE GAME
    DIR
    LOAD GAME
    DELETE GAME
    DIR FLASH
    LOAD FLASH:OLDGAME

`SAVE` replaces a file with the same name without asking, and `DELETE` removes
one without asking. `DELETE` leaves the program in memory alone; `NEW` clears that.

You can also use the menu. Press ESC on an empty prompt (or badge C), then pick
FILE:

| Pick | What it does |
|---|---|
| SAVE | Saves under the same name. The first time, type a name after `SAVE` |
| SAVE AS | Saves under a new name, which you type |
| LOAD | Lists your programs: pick one |
| NEW | Clears the program in memory |
| DELETE | Lists your programs: pick one to delete |

The menu asks before you lose changes that aren't saved, and before it deletes a
program. It also has RUN, LIST, SETTINGS and EXIT. ESC goes back.

Programs are saved on the SD card whenever one is in, and on the badge
otherwise, so `DIR` shows the card's programs while it is in. The card appears
about 20 seconds after the badge starts. `SETTINGS` can fix programs to the
badge or the card; with SD CARD chosen and no card in, `SAVE`, `LOAD`, `DIR`
and `DELETE` say `?NO SD CARD`.

With two or more SD cards in, you are asked which one to use the first time a
card is needed. Pick it with UP and DOWN and press ENTER, and your command
carries on. To change it later, use CARD on the FILES page of `SETTINGS`.

`DIR` says which place it is showing. `DIR SD` and `DIR FLASH` list one place,
and `SD:` or `FLASH:` before a name reaches the other one: `LOAD FLASH:OLDGAME`
loads a program saved on the badge while a card is in.

Programs can be up to 2000 lines. If the badge runs out of room, you see
`?OUT OF MEMORY`.

## Keeping data in a file

A program forgets its variables when it ends. To keep something, such as a high
score or a list, write it to a data file:

    10 F = OPENOUT "BEST"
    20 PRINT #F, 42
    30 CLOSE #F

and read it back, in another run or another program:

    10 F = OPENIN "BEST"
    20 IF F = 0 THEN PRINT "NO FILE YET" : END
    30 INPUT #F, B
    40 CLOSE #F
    50 PRINT "BEST WAS "; B

`OPENOUT` starts a file afresh, `OPENUP` adds to the end of one, and `OPENIN`
reads one (or gives 0 if it isn't there). `F` is the file's channel number.
`PRINT #F` writes each value on its own line, and `INPUT #F` reads one line
into each variable. `EOF#F` is TRUE when there is no more to read, so a loop
like `WHILE NOT EOF#F` reads to the end. Files close by themselves when the
program ends.

`DIR` shows data files with a `#` in front, and `DELETE #BEST` removes one. The
NOTES example keeps a list this way.

An error names the problem and, in a program, the line. For example, `?NO LINE 99 IN 10` means line 10 jumps to a line that does not exist. Type `LIST 10` to see it.

## Settings

Type `SETTINGS`. UP and DOWN (or badge A and D) pick a line, LEFT, RIGHT or
ENTER (badge E, B or C) change it, and ESC (badge F) goes back. When you leave,
the screen you were on comes back.

| Page | Setting | Choices |
|---|---|---|
| FONT | SIZE | SMALL, MEDIUM or LARGE text |
| FONT | COLOUR | GREEN, AMBER, WHITE or CYAN |
| FONT | CURSOR | A flashing LINE or BLOCK |
| SOUND | VOLUME, PORT, PINS | The same as `VOLUME`, `SOUNDPORT` and `SOUNDPINS`; TEST beeps |
| FILES | SAVE TO | AUTO (the SD card if one is in), FLASH or SD CARD |
| FILES | CARD | Which SD card, when more than one is in |
| TURTLE | SPEED | The turtle speed each program starts with |

The badge remembers these each time TildaBASIC starts.

## Example programs

The first time TildaBASIC starts, it adds HELLO, GUESS, RAINBOW, FLOWER and
ADVENTURE to your programs, and `DIR` lists them. Load one and run it:

    LOAD ADVENTURE
    RUN

| Program | What it is |
|---|---|
| `HELLO` | Asks your name and prints it backwards |
| `GUESS` | Guess a number from 1 to 100 |
| `RAINBOW` | Colours flowing round the LED ring |
| `SPIRAL` | A turtle spiral that changes colour |
| `FLOWER` | One petal drawn slowly, then the rest at once |
| `STAR` | Circles and two stars |
| `TILT` | Roll a ball by tilting the badge |
| `TUNE` | Twinkle Twinkle Little Star, with the LEDs |
| `ADVENTURE` | *Lights Out*, a small text adventure. Type HELP |
| `NOTES` | A list of notes that stays between runs |

The others are in the `examples` folder of the TildaBASIC repo.

`LIST` shows how any of them work.

## Glossary

Square brackets mark parts you can leave out.

### Commands

Type these at the prompt, not inside a program.

| Command | What it does |
|---|---|
| `RUN` | Runs the program from the first line, with variables cleared |
| `LIST [n[-m]]` | Shows the program, one line, or a range of lines |
| `NEW` | Erases the program, variables and screen |
| `EDIT n` | Puts line n on the prompt to change. ESC leaves it as it was |
| `RENUM [start[,step]]` | Numbers the lines 10, 20, 30... and fixes the `GOTO`s and `GOSUB`s to match |
| `FIND "text"` | Lists the lines with that text in them, in any case. Scroll to one and press ENTER to change it |
| `SAVE name` | Saves the program. `SD:name` or `FLASH:name` picks the place |
| `LOAD name` | Loads a saved program, replacing the current one |
| `DIR [SD\|FLASH]` | Lists saved programs, here or in one place |
| `DELETE name` | Deletes a saved program |
| `DELETE #name` | Deletes a data file |
| `AUTO [start[,step]]` | Types line numbers for you. ENTER on a bare number, or ESC, ends it |
| `AUTORUN [SD:\|FLASH:]name` | Offers to run that saved program on the start screen |
| `AUTORUN OFF` | Removes the start screen choice |
| `HELP` | Shows the commands |
| `SETTINGS` | Opens the settings menu |

### Program statements

| Statement | What it does |
|---|---|
| `PRINT items` | Shows text and values. `;` joins them, `,` adds two spaces |
| `LET v = value` | Stores a value. The word `LET` is optional |
| `INPUT ["prompt";] v` | Asks for a value. Several variables can be separated by commas |
| `IF test THEN ...` | Runs the rest of the line only if the test is true |
| `ELSE ...` | Runs when the `IF` test is false |
| `GOTO n` | Jumps to line n |
| `GOSUB n` | Calls the subroutine at line n |
| `RETURN` | Goes back after the matching `GOSUB` |
| `DEF PROC name` ... `ENDPROC` | Defines a procedure called `name` |
| `PROC name` | Runs the procedure, then carries on |
| `TAB(n)`, `SPC(n)` | In `PRINT`: move to column n, or print n spaces |
| `FOR v = a TO b [STEP s]` | Starts a counting loop |
| `NEXT [v]` | Goes round the loop again |
| `REPEAT` ... `UNTIL test` | Runs the lines between until the test is true; always at least once |
| `WHILE test` ... `WEND` | Runs the lines between while the test is true; not at all if it starts false |
| `ON n GOTO a, b, c` | Jumps to the nth line in the list (1 is a). Out of range: carries on |
| `ON n GOSUB a, b, c` | The same, as a `GOSUB` |
| `TIME = n` | Sets the clock (in hundredths of a second) |
| `EXIT` | Leaves the app, back to the badge menu. Works in a program too |
| `DIM a(n[,m])` | Makes an array, with elements from 0 to n |
| `DATA items` | Holds text and numbers for `READ` |
| `READ v[, v]` | Takes the next `DATA` items |
| `RESTORE [n]` | Starts reading `DATA` again, from the start or line n |
| `F = OPENOUT "name"` | Makes a new data file (empties an old one) |
| `F = OPENUP "name"` | Opens a data file to add to the end |
| `F = OPENIN "name"` | Opens a data file to read; 0 if there isn't one |
| `PRINT #F, v[, v]` | Writes each value on a line of the file |
| `INPUT #F, v[, v]` | Reads a line of the file into each variable |
| `CLOSE #F`, `CLOSE` | Closes a file, or all of them |
| `WAIT ms`, `PAUSE ms` | Waits, in milliseconds, without freezing the badge |
| `REM text` | A comment, ignored |
| `END`, `STOP` | Ends the program |
| `:` | Separates statements on one line |

### Screen and turtle

| Command | What it does |
|---|---|
| `CLS` | Clears text and drawing, and resets the turtle |
| `INK r,g,b` | Sets the drawing colour, 0 to 255 each |
| `PLOT x,y` | Draws a point |
| `LINE x1,y1,x2,y2` | Draws a line |
| `CIRCLE x,y,r` | Draws a circle outline with radius r |
| `FD n`, `BK n` | Moves the turtle forward or back |
| `LT deg`, `RT deg` | Turns the turtle left or right |
| `PENUP`, `PENDOWN` | Stops or starts turtle drawing |
| `HOME` | Moves to the centre, facing up (draws if the pen is down) |
| `SETXY x,y` | Moves to a position (draws if the pen is down) |
| `SETH deg` | Sets the heading: 0 is up, 90 is right |
| `SHOWTURTLE`, `HIDETURTLE` | Shows or hides the turtle; hidden until `SHOWTURTLE`, `CLS`, `RUN` or `NEW` |
| `SPEED n` | Turtle speed: 0 at once, 1 slowest to 10 fastest |

### LEDs

| Command | What it does |
|---|---|
| `LED n,r,g,b` | Sets badge ring LED 1 to 12, or all of them with n = 0 |
| `HCOUNT` | Number of hexpansion LED devices |
| `HSIZE(d)` | Number of LEDs on device d |
| `HLED d,n,r,g,b` | Sets one LED on a device |
| `HFILL d,r,g,b` | Sets every LED on a device |
| `HWIDTH d,w` | Sets the width of an LED matrix |
| `HPLOT d,x,y,r,g,b` | Sets a matrix LED; 1,1 is top left |
| `HSHOW` | Sends hexpansion LED changes to the hardware |

### Sound

| Command | What it does |
|---|---|
| `BEEP` | A short beep |
| `TONE hz,ms` | Plays a frequency from 20 to 8000 Hz |
| `NOTE "C#4",ms` | Plays a note, octaves 0 to 8 |
| `VOLUME n` | Volume 0 to 10; starts at 4 |
| `SOUNDPORT n` | Hexpansion port of the amp; starts at 2 |
| `SOUNDPINS bclk,ws,data` | Amp pins, three different numbers from 1 to 4 |

### Buttons and hardware

| Name | What it does |
|---|---|
| `BUTTON("name")` | 1 while a button or key is held, otherwise 0 |
| `INKEY$` | The next key pressed, or `""` |
| `TILTX`, `TILTY` | Accelerometer reading on each axis |
| `BUZZ [ms]` | Haptic click, or a buzz of the given length |
| `GPSFIX` | 1 if there is a GPS position, otherwise 0 |
| `LAT`, `LON` | Latitude and longitude |
| `SPEED_KN` | Speed in knots |
| `BEARING` | Direction of travel |

### Maths

| Function | What it gives |
|---|---|
| `INT(x)` | x rounded down |
| `ABS(x)` | x without its sign |
| `SQR(x)` | Square root |
| `SIN(x)`, `COS(x)`, `ATN(x)` | Sine, cosine, arctangent, in radians |
| `PI` | 3.14159... |
| `TIME` | Hundredths of a second since the app started, or since `TIME = n` |
| `EOF#F`, `EOF(F)` | TRUE when a data file has nothing more to read |
| `RND(n)` | A random whole number from 1 to n |
| `RND()` | A random number from 0 up to 1 |

### Text

| Function | What it gives |
|---|---|
| `LEN(a$)` | Number of characters |
| `LEFT$(a$,n)` | The first n characters |
| `RIGHT$(a$,n)` | The last n characters |
| `MID$(a$,first[,n])` | Characters from a position, counting from 1 |
| `STR$(n)` | A number as text |
| `VAL(a$)` | Text as a number, or 0 if it isn't one |
| `UPPER$(a$)`, `LOWER$(a$)` | The text in capitals, or in small letters |
| `INSTR([start,] a$, b$)` | Where b$ starts in a$, counting from 1; 0 if it isn't there |

### Operators and constants

| Operator | Meaning |
|---|---|
| `+ - * /` | Add, subtract, multiply, divide; `+` also joins text |
| `^` | Power |
| `MOD` | Remainder |
| `= <> < > <= >=` | Comparisons; true is 1, false is 0 |
| `AND`, `OR`, `NOT` | Combine or reverse tests |
| `TRUE`, `FALSE` | 1 and 0 |
