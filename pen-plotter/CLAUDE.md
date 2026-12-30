# Pen plotter

## House style for drawings

Unless asked otherwise, technical drawings follow `examples/gearbox.py` (a part),
`examples/ship.py` (how something works) and `examples/empire.py` (a tall subject):

- **Drawing:** like Leonardo's engineering notebooks. Ink outlines a little unsteady, hatched shadows
  running down to the right, closer together where darker and crossed only where darkest, a soft shadow
  on the ground. Model the part in 3D with its real dimensions and let `examples/sketch.py` draw it;
  don't fake views by hand.
- **Lettering:** the `drafting` style, straight and clean capitals like those on engineering drawings.
  Nothing curvy or antique, and no mirror writing. `notebook.note()` and `notebook.label()` already default to it.
- **Sizes:** notes 2.5 mm, names and headings 3.2-3.5 mm, the title 5 mm. Titles, subtitles, headings and names
  are always slightly bolder than the rest of the text: `note()` does it from 3 mm up, and `heavy=True`
  does it for a smaller subtitle. Names of forces inside a figure may be 1.95 mm. Short words fit narrow columns.
- **Tone:** clean shadows that never hide detail. Outlines stay the darkest lines, shading stays open enough
  to see paper between its lines, and faces that already have many lines get little hatching.
- **Leaders:** end in a small ring inside the part, away from hatching, and never cross words.
- **Words:** plain modern English, short and warm. A poetic title, one inspiring line under it, and
  notes that explain why it works. Don't attribute invented words to anyone.
- **Page:** half-letter. One large main figure (exploded if it has several parts), names on leader
  lines with a short note under each, then two or three small figures: a plan or section, and the
  idea behind it with its formula.
- Check the numbers in notes and formulas against the model.

Before finishing a page: look at it as an image, zoomed in too, and run `pytest`. Then have the
`drawing-checker` agent look for faults and the `drawing-advisor` agent review it.
`notebook.save()` refuses pages that enter the 12 mm margin, where anything touches lettering, or
where shading would fill in.
