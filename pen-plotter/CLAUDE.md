# Pen plotter

## House style for drawings

Unless asked otherwise, technical drawings follow `examples/gearbox.py` (a part) and
`examples/ship.py` (how something works):

- **Drawing:** like Leonardo's engineering notebooks. Ink outlines a little unsteady, hatched shadows
  running down to the right, crossed where darker, a soft shadow on the ground. Model the part in 3D
  with its real dimensions and let `examples/sketch.py` draw it; don't fake views by hand.
- **Lettering:** the `drafting` style, straight and clean capitals like those on engineering drawings.
  Nothing curvy or antique, and no mirror writing. `notebook.note()` and `notebook.label()` already default to it.
- **Words:** plain modern English, short and warm. A poetic title, one inspiring line under it, and
  notes that explain why it works. Don't attribute invented words to anyone.
- **Page:** half-letter. One large main figure (exploded if it has several parts), names on leader
  lines with a short note under each, then two or three small figures: a plan or section, and the
  idea behind it with its formula.
- Check the numbers in notes and formulas against the model.

Before finishing a page: look at it as an image, zoomed in too, and run `pytest`.
`notebook.save()` refuses pages that enter the 12 mm margin.
