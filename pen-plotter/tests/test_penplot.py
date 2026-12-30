import re
from pathlib import Path

import numpy as np
import pytest
import shapely

from penplot import PlotError, cli
from penplot.config import Config, place_page
from penplot.gcode import plot_gcode, setup_gcode
from penplot.route import route
from penplot.svg import load_svg
from penplot.text import HANDWRITING, STYLES, layout_text
from penplot.timing import plot_seconds


def run_printer(gcode, start=(0.0, 0.0, 10.0)):
    """A tiny G-code interpreter: every position after each move."""
    x, y, z = start
    path = []
    for line in gcode.splitlines():
        words = line.split(";")[0].split()
        if not words or words[0] not in ("G0", "G1"):
            continue
        for word in words[1:]:
            value = float(word[1:])
            if word[0] == "X":
                x = value
            elif word[0] == "Y":
                y = value
            elif word[0] == "Z":
                z = value
            else:
                assert word[0] == "F" and value > 0
        path.append((x, y, z))
    return path


def drawn_on_page(gcode, config, page):
    """The pen-down points, worked back into page coordinates."""
    points = []
    for x, y, z in run_printer(gcode):
        if z < config.z_set:
            u, v = x + config.pen_offset_x - page.x, y + config.pen_offset_y - page.y
            points.append(complex(v, u) if page.turned else complex(u, page.height - v))
    return points


@pytest.fixture
def config():
    return Config()


@pytest.mark.parametrize("paper", ["half-letter", "a5", "a6", "index-card", "100x50"])
def test_pen_draws_where_the_page_says(paper):
    config = Config(paper=paper, pen_offset_x=3)
    page = place_page(config)
    stroke = np.array([10 + 5j, 40 + 5j, 40 + 30j])
    assert drawn_on_page(plot_gcode(config, page, [stroke]), config, page)[1:] == pytest.approx(list(stroke[1:]), abs=0.011)


def test_turned_page_is_rotated_not_mirrored(config):
    page = place_page(config)
    assert page.turned
    origin, right, down = (complex(*page.to_bed(*p)) for p in [(0, 0), (1, 0), (0, 1)])
    # On the bed y points up, so page-right to page-down must be a clockwise turn.
    assert (down - origin) / (right - origin) == pytest.approx(-1j)


def test_nozzle_stays_in_range_and_high(config):
    page = place_page(config)
    moves = run_printer(plot_gcode(config, page, cli.calibration_strokes(page)))
    assert all(0 <= x <= 225 and 0 <= y <= 225 and z >= config.z_down for x, y, z in moves[1:])


def test_pen_is_up_for_every_travel_move(config):
    page = place_page(config)
    gcode = plot_gcode(config, page, [np.array([10, 20 + 0j]), np.array([30j, 40j])])
    z = 10.0
    for line in gcode.splitlines():
        if line.startswith("G0"):
            assert z >= config.z_up
        if match := re.search(r" Z([\d.]+)", line):
            z = float(match[1])


def test_only_setup_homes_and_nothing_heats_or_extrudes(config):
    page = place_page(config)
    setup, plot = setup_gcode(config, page), plot_gcode(config, page, [np.array([0, 9 + 0j])])
    assert "G28" in setup and "G28" not in plot
    for gcode in (setup, plot):
        assert not re.search(r"^M10[49] S[1-9]|^M1[49]0 S[1-9]|^G[01].* E|^M109|^M190", gcode, re.M)


def test_dry_run_never_lowers_the_pen(config):
    page = place_page(config)
    moves = run_printer(plot_gcode(config, page, [np.array([0, 9 + 0j])], dry_run=True), start=(0, 0, 40))
    assert min(z for *_, z in moves) == config.z_park


def test_drawing_off_the_paper_is_refused(config):
    page = place_page(config)
    with pytest.raises(PlotError, match="leaves the paper"):
        plot_gcode(config, page, [np.array([0, page.width + 1 + 0j])])


def test_paper_that_does_not_fit_is_refused():
    with pytest.raises(PlotError, match="doesn't fit"):
        place_page(Config(paper="215.9x279.4"))
    with pytest.raises(PlotError, match="unknown paper"):
        place_page(Config(paper="napkin"))


@pytest.mark.parametrize("bad", [{"pen_press": 6.0}, {"draw_speed": 0.0}, {"z_park": 5.0}])
def test_dangerous_settings_are_refused(bad):
    with pytest.raises(PlotError):
        Config(**bad)


@pytest.mark.parametrize("content", ["speed = 3", "z_set = 'high'", "z_set = true", "z_set ="])
def test_bad_settings_file_is_refused(tmp_path, content):
    file = tmp_path / "c.toml"
    file.write_text(content)
    with pytest.raises(PlotError):
        Config.load(file)


@pytest.mark.parametrize("style", [*STYLES, *HANDWRITING])
@pytest.mark.parametrize("align", ["left", "center", "right"])
def test_text_stays_in_its_area(style, align):
    text = "ÀÑÇ The quick brown fox jumps over the lazy dog, ¿qué? ñandú über garçon. " * 12
    pages = layout_text(text, 110, 120, size=6, style=style, align=align)
    points = np.concatenate([s for page in pages for s in page])
    assert len(pages) > 1
    assert points.real.min() > -4 and points.real.max() < 114  # cursive tails reach into the margin
    assert points.imag.min() >= 0 and points.imag.max() <= 120


def test_capital_height_is_the_size():
    points = np.concatenate(layout_text("H", 100, 100, size=7)[0][:])
    assert np.ptp(points.imag) == pytest.approx(7)


def test_accents_add_strokes_and_replace_the_dot():
    def count(text):
        return len(layout_text(text, 100, 100)[0])

    assert count("é") == count("e") + 1
    assert count("ñ") == count("n") + 1
    assert count("í") == count("i")
    assert count("¿") == count("?")


@pytest.mark.parametrize("style", ["print", "hand"])
def test_letters_the_font_lacks_are_reported(style):
    with pytest.raises(PlotError, match="can't write '猫'"):
        layout_text("猫", 100, 100, style=style)


def test_long_words_and_blank_lines():
    assert layout_text("a" * 300, 50, 100)
    top, bottom = (max(s.imag.max() for s in layout_text(t, 90, 100)[0]) for t in ("a\nb", "a\n\nb"))
    assert bottom == pytest.approx(top + 10)


def test_repeated_letters_differ_in_handwriting():
    letters = layout_text("oo", 90, 90, style="hand", natural=0.6)[0]
    half = len(letters) // 2
    first, second = (np.concatenate(part) for part in (letters[:half], letters[half:]))
    assert not np.allclose(first - first[0], second - second[0], atol=0.01)


def test_natural_varies_but_repeats():
    a, b, c = (layout_text("hello", 90, 90, natural=0.5, seed=s)[0] for s in (1, 1, 2))
    assert all(np.array_equal(p, q) for p, q in zip(a, b))
    assert not all(np.array_equal(p, q) for p, q in zip(a, c))


SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="40mm" height="20mm" viewBox="0 0 40 20"><rect x="5" y="5" width="30" height="10" fill="none" stroke="black"/></svg>'


@pytest.mark.parametrize("scale, size", [(1, (30, 10)), (None, (100, 100 / 3))])
def test_svg_size(tmp_path, scale, size):
    file = tmp_path / "a.svg"
    file.write_text(SVG)
    points = np.concatenate(load_svg(file, 100, 80, scale=scale))
    assert (np.ptp(points.real), np.ptp(points.imag)) == pytest.approx(size, abs=0.1)


def test_svg_that_exactly_fills_the_area_is_accepted(tmp_path):
    file = tmp_path / "a.svg"
    file.write_text(SVG)
    assert load_svg(file, 29.9999, 80, scale=1)
    with pytest.raises(PlotError, match="bigger than the paper"):
        load_svg(file, 29, 80, scale=1)


def test_svg_errors(tmp_path):
    for content in ("not an svg", '<svg xmlns="http://www.w3.org/2000/svg"/>'):
        file = tmp_path / "a.svg"
        file.write_text(content)
        with pytest.raises(PlotError):
            load_svg(file, 100, 100)
    with pytest.raises(PlotError, match="not found"):
        load_svg(tmp_path / "none.svg", 100, 100)


def test_command_line(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def run(*args):
        monkeypatch.setattr("sys.argv", ["penplot", *args])
        return cli.main()

    assert run("setup") == 0 and (tmp_path / "setup.gcode").exists()
    assert run("calibrate", "-o", "cal.gcode") == 0
    assert run("text", "word " * 900) == 0
    assert (tmp_path / "plot-1.gcode").exists() and (tmp_path / "plot-2.svg").exists()
    (tmp_path / "plot.svg").write_text(SVG)
    assert run("svg", "plot.svg") == 0
    assert (tmp_path / "plot.svg").read_text() == SVG  # the preview must not replace the source
    assert run("text", "   ") == 1
    assert "nothing to draw" in capsys.readouterr().err


@pytest.mark.parametrize("name", ["calculus", "physics"])
def test_example_pages_can_be_plotted(tmp_path, monkeypatch, name):
    folder = Path(__file__).parent.parent / "examples"
    monkeypatch.syspath_prepend(str(folder))
    import notes

    file = tmp_path / f"{name}.svg"
    getattr(notes, name)().save(file)
    monkeypatch.setattr("sys.argv", ["penplot", "svg", str(file), "--scale", "1", "-o", str(tmp_path / "out.gcode")])
    assert cli.main() == 0


@pytest.mark.parametrize("name", ["hoist", "screw", "gearbox", "ship", "empire", "printing", "wall"])
def test_notebook_pages_can_be_plotted(tmp_path, monkeypatch, name):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    import empire
    import gearbox
    import leonardo
    import notebook
    import printing
    import ship
    import wall

    file = tmp_path / f"{name}.svg"
    notebook.save({**leonardo.PAGES, "gearbox": gearbox.gearbox, "ship": ship.cargo_ship, "empire": empire.empire_state,
                   "printing": printing.printing, "wall": wall.great_wall}[name](), file,
                  spot=15 if name in ("hoist", "screw", "gearbox") else notebook.SPOT)
    monkeypatch.setattr("sys.argv", ["penplot", "svg", str(file), "--scale", "1", "-o", str(tmp_path / "out.gcode")])
    assert cli.main() == 0


def test_gears_mesh_without_overlapping(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    from shapely.geometry import Polygon
    from sketch import gear_outline

    def gear(teeth, radius, x, turn):
        angle, r = gear_outline(teeth, radius)[:-1].T
        return Polygon(np.column_stack([x + r * np.cos(angle + turn), r * np.sin(angle + turn)]))

    for f in np.linspace(0, 1, 21):  # through one whole tooth
        wheel = gear(40, 32, 0, -np.pi / 40 + f * 2 * np.pi / 40)
        assert wheel.intersection(gear(10, 8, 40, np.pi - f * 2 * np.pi / 10)).area < 1e-9


def test_planetary_gears_fit_together(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    from gearbox import gear_loops
    from shapely.geometry import Polygon

    gears = {name: [Polygon(loop) for loop in loops] for name, loops in gear_loops().items()}
    (hole,), (sun,) = gears["ring"], gears["sun"]
    for planet in gears["planets"]:
        assert planet.is_valid
        assert planet.intersection(sun).area < 1e-6
        assert planet.difference(hole).area < 1e-6
        assert planet.distance(sun) < 0.3 and planet.distance(hole.exterior) < 0.3


def test_ship_numbers_match_its_hull(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    import ship

    volume = ship.displaced_volume()
    fullness = volume / (ship.LENGTH * ship.BEAM * ship.DRAUGHT)
    assert 0.55 < fullness < 0.75  # as real container ships
    assert ship.tonnes() == pytest.approx(volume * ship.SEA_WATER, rel=0.01)


def test_empire_state_numbers_match_the_building(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    import empire

    short_ton, foot = 0.90718, 0.3048
    assert empire.TONNES == pytest.approx(365_000 * short_ton, rel=0.01)
    assert empire.STEEL_TONNES == pytest.approx(57_000 * short_ton, rel=0.01)
    assert empire.TOP == pytest.approx(1250 * foot, abs=0.1)
    assert -empire.ROCK == pytest.approx(55 * foot, abs=0.3)
    assert empire.tonnes_on_each_column() == 1600


def test_lettering_that_is_crossed_is_refused(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    import notebook
    from sketch import Drawing

    page = Drawing()
    notebook.note(page, 20, 40, 60, "Clear words")
    page.segment(20 + 60j, 60 + 60j)
    notebook.save(page, tmp_path / "page.svg")
    page.segment(20 + 39j, 60 + 39j)
    with pytest.raises(ValueError, match="Clear words"):
        notebook.save(page, tmp_path / "page.svg")


def test_shading_that_would_fill_in_is_refused(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    import notebook
    from sketch import Drawing

    def shaded(gap):
        page = Drawing()
        page.strokes = [np.array([20 + 1j * y, 40 + 1j * y]) for y in np.arange(20, 40, gap)]
        return page

    assert notebook.ink(shaded(0.5))[300, 300] == pytest.approx(0.5, abs=0.12)
    assert notebook.faults(shaded(0.5)) == []
    assert "fill in" in notebook.faults(shaded(0.25))[0]

    small = Drawing()  # too little to matter for the page, but it hides what is there
    small.strokes = [np.array([20 + 1j * y, 26 + 1j * y]) for y in np.arange(20, 26, 0.25)]
    assert "spot" in notebook.faults(small)[0]


def test_great_wall_numbers_match_the_drawing(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    import wall

    assert wall.cubic_metres() == 48
    assert 0.5 < wall.TOTAL_KM / wall.EARTH_KM < 0.6  # "over half way round the Earth"


def test_titles_are_bolder_than_notes(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "examples"))
    import empire
    import notebook
    import printing
    import ship
    import wall
    from sketch import Drawing

    def ink_of(size, **look):
        page = Drawing()
        notebook.note(page, 20, 40, 100, "Title", size, **look)
        return sum(np.abs(np.diff(s)).sum() for s in page.strokes) / size

    for heading, look in ((5, {}), (3.2, {}), (2.5, {"heavy": True})):
        assert ink_of(heading, **look) > 1.8 * ink_of(2.5)

    # These pages start with their title and subtitle, and each letter is gone over again.
    for draw in (empire.empire_state, ship.cargo_ship, printing.printing, wall.great_wall):
        said = []
        monkeypatch.setattr(Drawing, "model", lambda *a, **k: None)
        page = draw()
        for first, last, text in page.notes[:2]:
            said.append(text)
            for s in page.strokes[first:last]:
                assert np.abs(s[len(s) // 2 :] - s[0]).min() < 0.3, text
        assert len(said) == 2


def test_drafting_is_all_capitals():
    def points(text):
        return np.concatenate(layout_text(text, 100, 100, style="drafting")[0])

    assert np.array_equal(points("Ship"), points("SHIP"))


def test_times_follow_the_laws_of_motion():
    def seconds(*moves):
        return plot_seconds("\n".join(["M204 S1000", "G0 X0 Y0 Z10 F600", *moves]))

    assert seconds("G1 X100 F3000") == pytest.approx(100 / 50 + 50 / 1000)
    assert seconds("G1 X50 F3000", "G1 X100") == pytest.approx(100 / 50 + 50 / 1000)  # no stop on a straight line
    assert seconds("G1 X50 F3000", "G1 Y50") > seconds("G1 X100 F3000")
    assert seconds("G1 Z12 F6000") == pytest.approx(2 * (2 / 100) ** 0.5)  # Z accelerates at 100 mm/s2 at most


def test_fast_settings_are_faster():
    folder = Path(__file__).parent.parent
    strokes = [np.array([20 + 20j + k, 25 + 25j + k]) for k in range(20)]
    usual, fast = (Config.load(folder / f"{name}.toml") for name in ("neptune4pro", "neptune4pro-fast"))
    times = [plot_seconds(plot_gcode(c, place_page(c), strokes)) for c in (usual, fast)]
    assert times[1] < 0.7 * times[0]


def test_routing_keeps_the_ink_and_saves_lifts():
    def ink(lines):
        return shapely.union_all([shapely.LineString(np.stack([s.real, s.imag], 1)) for s in lines])

    circle = 50 + 50j + 20 * np.exp(1j * np.linspace(0, 2 * np.pi, 90))
    ladder = [np.array([10 + 10j, 10 + 40j]), *(np.array([10.1, 25]) + 1j * y for y in np.arange(12, 38, 1.5))]
    pages = {
        "loop on a line": ([circle, np.array([20 + 50j, 80 + 50j])], 1),
        "hatching on an outline": (ladder, 10),
        "drafting": (layout_text("Hello, world. " * 20, 100, 100, style="drafting")[0], None),
        "serif": (layout_text("Hello, world. " * 20, 100, 100, style="serif")[0], None),
    }
    for name, (lines, strokes) in pages.items():
        routed = route(lines)
        assert ink(lines).hausdorff_distance(ink(routed)) < 0.13, name  # half of the widest gap it may close
        assert len(routed) <= (strokes or len(lines)), name
        assert sum(np.abs(np.diff(s)).sum() for s in routed) < 1.2 * sum(np.abs(np.diff(s)).sum() for s in lines) + 1, name
    assert route([]) == []
    assert [s[0] for s in route([np.array([3 + 3j, 3 + 3j])])] == [3 + 3j]  # a dot stays
