"""Turn text and SVG drawings into pen-plotting G-code for a Klipper 3D printer."""


class PlotError(Exception):
    """A problem the user can fix. The CLI prints it without a traceback."""
