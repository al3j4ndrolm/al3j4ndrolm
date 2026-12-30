# Pen plotter for the Neptune 4 Pro

Makes an Elegoo Neptune 4 Pro write and draw with a real pen. `penplot` turns text and
SVG drawings into G-code, and `hardware/` has the printed mount that holds the pen.

![The pen mount on a placeholder toolhead](hardware/pen_mount_render.png)

**Not tested on a real printer yet.** The software is checked by simulating its G-code and
the mount only in CAD. No source gave the toolhead's exact size, so measure before you print.

## 1. Measure

| On your printer | The mount fits |
|---|---|
| Width of the toolhead shroud, side screw to side screw | 60-90 mm |
| Height of those two side screws above the nozzle tip | 34-82 mm |
| Distance from the shroud's front face back to those screws | 7-43 mm |

The shroud's front must also have flat areas for the arms' two 15 x 36 mm foam pads, clear
of its vents.

## 2. Print

PETG, 0.4 mm nozzle, 4 walls, no supports, in the orientation the files open in.

| File | Infill |
|---|---|
| `floating_frame.stl` | 25% |
| `arm_left.stl`, `arm_right.stl` | 40% |
| `pen_clamp.stl`, `thumb_knob.stl` | 50% |

In the slicer preview, the frame's two thin springs must be two solid lines.

Buy: M3x12 (2), M3x16 (1), M3x25 (1), M3x30 (6), M3 nuts (8), M3 washers (6), 1 mm foam tape.

## 3. Assemble

1. Flex the frame's carriage gently a few times. Reprint it if a spring cracks.
2. Put a nut in the clamp, and bolt the clamp to the carriage with two M3x30 and nuts.
3. Put the M3x25 through the knob, lock it with a nut, and wind it into the clamp.
4. Drive the M3x16 stop screw from below until it touches the tab, then one more turn.
5. Bolt the arms to the frame loosely with four M3x30, washers and nuts. Add the foam tape.
6. With the printer **off and cold**, replace the shroud's side screws, one side at a time,
   with the M3x12 and washers through the arms. Longer screws could damage the toolhead.
7. Set the mount's underside 15 mm above the nozzle tip, never under 10 mm. Tighten it all.
8. Slide the toolhead and bed through their full travel by hand. Nothing may touch, and no
   cable may catch. The mount reaches about 91 mm left of the nozzle and 84 mm in front.

## 4. Install the software

Python 3.11 to 3.13:

```bash
cd pen-plotter
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

## 5. Write

```bash
penplot setup -c neptune4pro.toml
penplot text "Hello!" -c neptune4pro.toml --style cursive --natural 0.4
penplot svg drawing.svg -c neptune4pro.toml
```

Each drawing also gets an `.svg` preview. Check it, then upload the G-code in Fluidd.

1. Lay the paper sideways on the bed, its top to the left, centred, 17 mm from the front of the print
   area. Tape its corners flat.
2. **Take the pen out**, then run `setup.gcode`. It homes and stops with the nozzle at 10 mm.
3. Drop the pen in until its tip touches the paper, and tighten the knob.
4. Run `plot.gcode`. For more pages, change the paper and run the next file.
5. **Take the pen out before anything homes the printer.** Take the mount off before you
   heat it to print again.

**First time:** without a pen, run a file made with `--dry-run`, with your hand near the
power switch. Then tape down a letter sheet and run `penplot calibrate -c neptune4pro.toml`. It
marks where the paper's corners go, and draws a 50 mm square to measure. If the marks are
3 mm too far right, add 3 to `pen_offset_x`; if 3 mm too far back, add 3 to `pen_offset_y`.

## Paper size

The pen sits about 51 mm in front of the nozzle, so it reaches about 225 x 174 mm of the bed.
Half-letter (the default), A5, A6 and index cards fit. A full letter sheet doesn't, but
`--paper half-letter --landscape` writes one half of it per file: slide the sheet up between
files, and keep the overhang clear of the moving bed.

## Options

`penplot text --help` lists them all. Styles: `print`, `bold`, `cursive`, `cursive-bold`,
`serif`, `italic`, and five kinds of hand lettering: `drafting` (clean capitals, as on
engineering drawings), `architect` (relaxed and easy to read), `hand` (a Renaissance italic),
`quill` and `casual`. `--natural 0.6` makes each letter come out a little different. Only latin
letters and accents are supported. In an SVG, convert text to paths first; fills are drawn as
outlines.

## Math and diagrams

`examples/notes.py` draws a page of calculus notes and a page of physics problems, with
fractions, integrals, graphs and force diagrams. Copy it to make your own pages:

```bash
python examples/notes.py
penplot svg examples/calculus.svg --scale 1 -c neptune4pro.toml -o calculus.gcode
```

## Notebook drawings

`examples/gearbox.py` draws a real CAD model, a hand-cranked planetary gearbox, taken apart and
explained. `examples/ship.py` shows how a cargo ship works. `examples/empire.py` explains the engineering of
the Empire State Building, and `examples/wall.py` the Great Wall. `examples/printing.py` shows how to print these pages. `examples/leonardo.py` draws two pages in the manner of Leonardo da Vinci: a geared
hoist and a flying screw. `examples/sketch.py` does the drawing: it takes a 3D model, hides what is
behind, works out light and shadow, and turns them into ink outlines and hatching.

```bash
python examples/gearbox.py
penplot svg examples/gearbox.svg --scale 1 -c neptune4pro.toml -o gearbox.gcode
```

Use a 0.2-0.3 mm fineliner, as the hatching fills in with a thicker pen. A page takes 13-18 minutes.

## Speed

Lifting the pen takes far longer than drawing, because a stock Neptune 4 limits how hard Z can
accelerate. So lines that nearly touch are joined, and hatching is drawn as a zigzag. For flat,
well taped paper there is also `neptune4pro-fast.toml`, with smaller lifts and faster moves. It takes
a little over half the time. Try a small drawing first: raise `pen_lift` if the pen leaves
lines between strokes, and lower `draw_speed` if the ink skips.

## Licenses

The fonts in `penplot/fonts` are by Sheldon B. Michaels and Windell H. Oskay, under the SIL
Open Font License in that folder.

## Tests

```bash
pip install -e ".[dev]" && pytest
```
