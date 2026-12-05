"""Tests for pptx_kit.

Run from the skill dir:
    uv run --with python-pptx --with pytest pytest -q scripts/
"""

from __future__ import annotations

import itertools
import zipfile
from pathlib import Path

import pytest
from pptx import Presentation
from pptx.oxml.ns import qn

import pptx_kit as kit

BLANK_LAYOUT = 6


def _blank_slide():
    prs = Presentation()
    prs.slide_width, prs.slide_height = kit.SLIDE_W, kit.SLIDE_H
    return prs, prs.slides.add_slide(prs.slide_layouts[BLANK_LAYOUT])


def test_row_boxes_fit_inside_safe_area() -> None:
    boxes = kit.row_boxes(8)
    assert boxes[0].left >= kit.SAFE_LEFT
    assert boxes[-1].left + boxes[-1].width <= kit.SAFE_LEFT + kit.SAFE_W
    gaps = [b.left - (a.left + a.width) for a, b in itertools.pairwise(boxes)]
    assert all(g >= kit.MIN_GAP for g in gaps)


def test_row_boxes_rejects_more_than_eight_nodes() -> None:
    with pytest.raises(kit.LayoutError, match="split"):
        kit.row_boxes(9)


def test_row_boxes_rejects_small_gap() -> None:
    with pytest.raises(kit.LayoutError, match="gap"):
        kit.row_boxes(3, gap=kit.Inches(0.2))


def test_add_node_rejects_small_font() -> None:
    _, slide = _blank_slide()
    with pytest.raises(kit.LayoutError, match="minimum"):
        kit.add_node(slide, "process", "x", kit.row_boxes(1)[0], font_pt=10)


def test_add_node_rejects_unknown_kind() -> None:
    _, slide = _blank_slide()
    with pytest.raises(KeyError, match="unknown node kind"):
        kit.add_node(slide, "cloud", "x", kit.row_boxes(1)[0])


def test_connect_glues_both_ends_and_adds_arrowhead() -> None:
    _, slide = _blank_slide()
    a_box, b_box = kit.row_boxes(2)
    a = kit.add_node(slide, "terminator", "Start", a_box)
    b = kit.add_node(slide, "decision", "OK?", b_box)

    conn = kit.connect(slide, a, b, label="Yes")

    xml = conn._element
    st = xml.find(".//" + qn("a:stCxn"))
    end = xml.find(".//" + qn("a:endCxn"))
    assert st.get("id") == str(a.shape_id) and st.get("idx") == str(kit.SITE_RIGHT)
    assert end.get("id") == str(b.shape_id) and end.get("idx") == str(kit.SITE_LEFT)
    assert xml.find(".//" + qn("a:tailEnd")).get("type") == "triangle"


def test_container_is_sent_to_back() -> None:
    _, slide = _blank_slide()
    node = kit.add_node(slide, "process", "Step", kit.row_boxes(1)[0])
    lane = kit.add_container(slide, "Backend", kit.Box(0, 0, kit.SLIDE_W, kit.SLIDE_H))
    shapes = list(slide.shapes)
    assert shapes[0].shape_id == lane.shape_id
    assert shapes[-1].shape_id == node.shape_id


def test_set_notes_roundtrip(tmp_path: Path) -> None:
    prs, slide = _blank_slide()
    kit.set_notes(slide, "say this")
    out = tmp_path / "n.pptx"
    prs.save(out)
    assert Presentation(out).slides[0].notes_slide.notes_text_frame.text == "say this"


def test_potx_template_opens_and_sample_slides_are_removed(tmp_path: Path) -> None:
    src = tmp_path / "t.pptx"
    prs = Presentation()
    prs.slides.add_slide(prs.slide_layouts[0])
    prs.slides.add_slide(prs.slide_layouts[1])
    prs.save(src)
    potx = tmp_path / "t.potx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(potx, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                data = data.replace(kit._PRESENTATION_CT, kit._TEMPLATE_CT)
            zout.writestr(item, data)

    opened = kit.open_template(potx)
    kit.remove_all_slides(opened)
    opened.slides.add_slide(kit.layout_by_name(opened, "title slide"))
    out = tmp_path / "out.pptx"
    opened.save(out)

    assert len(Presentation(out).slides) == 1


def test_layout_by_name_lists_available_on_miss() -> None:
    with pytest.raises(KeyError, match="available"):
        kit.layout_by_name(Presentation(), "Nope")


def test_open_template_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        kit.open_template(tmp_path / "missing.pptx")


def test_cli_prints_layouts(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = tmp_path / "t.pptx"
    Presentation().save(src)
    assert kit.main(["pptx_kit.py", "layouts", str(src)]) == 0
    assert "Title Slide" in capsys.readouterr().out
    assert kit.main(["pptx_kit.py"]) == 2
