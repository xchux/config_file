# /// script
# requires-python = ">=3.12"
# dependencies = ["python-pptx>=1.0"]
# ///
"""Helpers for building editable PPTX decks with python-pptx.

Import from a build script (``sys.path.insert(0, "<skill>/scripts")``) or run
as a CLI to inspect a template:

    uv run pptx_kit.py layouts template.pptx|.potx

Covers what python-pptx does not do out of the box:
- opening .potx templates,
- removing a template's sample slides,
- grid math for native diagrams (fit N nodes into the safe area),
- flowchart nodes + glued connectors with arrowheads,
- speaker notes.
"""

from __future__ import annotations

import io
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.presentation import Presentation as PresentationT
from pptx.shapes.autoshape import Shape
from pptx.shapes.connector import Connector
from pptx.slide import Slide, SlideLayout
from pptx.util import Emu, Inches, Pt

# 16:9 canvas and the safe drawing area for diagrams (below the title band).
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
SAFE_LEFT = Inches(0.8)
SAFE_TOP = Inches(1.8)
SAFE_W = Inches(11.7)
SAFE_H = Inches(5.0)

MIN_GAP = Inches(0.5)
MIN_NODE_W = Inches(0.9)
MIN_FONT_PT = 12
MAX_NODES_PER_SLIDE = 8
TEXT_MARGIN = Inches(0.05)

# Connection-site indices on rectangular / diamond / terminator shapes.
SITE_TOP, SITE_LEFT, SITE_BOTTOM, SITE_RIGHT = 0, 1, 2, 3

# Flowchart semantics -> native AutoShape.
NODE_SHAPES: dict[str, MSO_SHAPE] = {
    "terminator": MSO_SHAPE.FLOWCHART_TERMINATOR,
    "process": MSO_SHAPE.FLOWCHART_PROCESS,
    "decision": MSO_SHAPE.FLOWCHART_DECISION,
    "data": MSO_SHAPE.FLOWCHART_DATA,
    "database": MSO_SHAPE.FLOWCHART_MAGNETIC_DISK,
}

_TEMPLATE_CT = (
    b"application/vnd.openxmlformats-officedocument.presentationml.template.main+xml"
)
_PRESENTATION_CT = b"application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"


class LayoutError(ValueError):
    """Raised when a diagram breaks the layout rules (size, count, font)."""


# --------------------------------------------------------------------------- template


def open_template(path: str | Path) -> PresentationT:
    """Open a .pptx or .potx file. A .potx is re-labelled in memory as a .pptx."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"template not found: {path}")
    if path.suffix.lower() != ".potx":
        return Presentation(str(path))

    buf = io.BytesIO()
    with (
        zipfile.ZipFile(path) as src,
        zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst,
    ):
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename == "[Content_Types].xml":
                data = data.replace(_TEMPLATE_CT, _PRESENTATION_CT)
            dst.writestr(item, data)
    buf.seek(0)
    return Presentation(buf)


def remove_all_slides(prs: PresentationT) -> None:
    """Delete every existing slide while keeping masters, layouts and theme."""
    sld_id_lst = prs.slides._sldIdLst  # python-pptx has no public delete API
    for sld_id in list(sld_id_lst):
        prs.part.drop_rel(sld_id.rId)
        sld_id_lst.remove(sld_id)


def describe_layouts(prs: PresentationT) -> list[str]:
    """One line per layout: index, name and its placeholders (idx:type:name)."""
    lines: list[str] = []
    for i, layout in enumerate(prs.slide_layouts):
        phs = ", ".join(
            f"{ph.placeholder_format.idx}:{ph.placeholder_format.type}:{ph.name}"
            for ph in layout.placeholders
        )
        lines.append(f"[{i}] {layout.name} -> {phs or '(no placeholders)'}")
    return lines


def layout_by_name(prs: PresentationT, name: str) -> SlideLayout:
    """Find a slide layout by case-insensitive name; raise if missing."""
    for layout in prs.slide_layouts:
        if layout.name.lower() == name.lower():
            return layout
    available = [lay.name for lay in prs.slide_layouts]
    raise KeyError(f"layout {name!r} not found; available: {available}")


# --------------------------------------------------------------------------- grid math


@dataclass(frozen=True)
class Box:
    left: int
    top: int
    width: int
    height: int


def row_boxes(
    n: int,
    *,
    node_w: int = Inches(1.8),
    node_h: int = Inches(0.9),
    gap: int = MIN_GAP,
    top: int | None = None,
) -> list[Box]:
    """Lay out ``n`` nodes in one centered row inside the safe area.

    Enforces ``n*W + (n-1)*G <= SAFE_W``: node width shrinks to fit; if it
    would drop below MIN_NODE_W, raise ``LayoutError``.
    """
    if n < 1:
        raise LayoutError("need at least one node")
    if n > MAX_NODES_PER_SLIDE:
        raise LayoutError(
            f"{n} nodes > {MAX_NODES_PER_SLIDE}: split into an overview slide "
            "and sub-process slides"
        )
    if gap < MIN_GAP:
        raise LayoutError("gap must be >= 0.5in to leave room for arrows and labels")

    width = min(node_w, (SAFE_W - (n - 1) * gap) // n)
    if width < MIN_NODE_W:
        raise LayoutError(
            f"{n} nodes do not fit one row; use two rows or split the slide"
        )

    total = n * width + (n - 1) * gap
    left0 = SAFE_LEFT + (SAFE_W - total) // 2
    y = top if top is not None else SAFE_TOP + (SAFE_H - node_h) // 2
    return [Box(left0 + i * (width + gap), y, width, node_h) for i in range(n)]


# --------------------------------------------------------------------------- shapes


def _style_text(shape: Shape, text: str, font_pt: int, color: RGBColor | None) -> None:
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = TEXT_MARGIN
    tf.text = text
    for para in tf.paragraphs:
        para.alignment = PP_ALIGN.CENTER
        for run in para.runs:
            run.font.size = Pt(font_pt)
            if color is not None:
                run.font.color.rgb = color


def add_node(
    slide: Slide,
    kind: str,
    text: str,
    box: Box,
    *,
    fill: RGBColor | None = None,
    font_pt: int = 14,
    font_color: RGBColor | None = None,
) -> Shape:
    """Add a native flowchart node (see NODE_SHAPES) with centered, wrapped text."""
    if kind not in NODE_SHAPES:
        raise KeyError(f"unknown node kind {kind!r}; use one of {sorted(NODE_SHAPES)}")
    if font_pt < MIN_FONT_PT:
        raise LayoutError(f"font {font_pt}pt < {MIN_FONT_PT}pt minimum")
    shape = slide.shapes.add_shape(
        NODE_SHAPES[kind], box.left, box.top, box.width, box.height
    )
    if fill is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    _style_text(shape, text, font_pt, font_color)
    return shape


def add_container(
    slide: Slide, label: str, box: Box, *, fill: RGBColor | None = None
) -> Shape:
    """Add a swimlane / group background at the lowest z-order, label top-left."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, box.left, box.top, box.width, box.height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill or RGBColor(0xF1, 0xF5, 0xF9)
    shape.line.fill.background()
    tf = shape.text_frame
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_top = Inches(0.1)
    tf.text = label
    para = tf.paragraphs[0]
    para.alignment = PP_ALIGN.LEFT
    para.runs[0].font.size = Pt(MIN_FONT_PT)
    para.runs[0].font.bold = True
    send_to_back(slide, shape)
    return shape


def send_to_back(slide: Slide, shape: Shape) -> None:
    """Move ``shape`` to the lowest z-order (just after the group properties)."""
    sp_tree = slide.shapes._spTree  # no public z-order API
    sp_tree.remove(shape._element)
    sp_tree.insert(2, shape._element)  # [0]=nvGrpSpPr, [1]=grpSpPr


def connect(
    slide: Slide,
    src: Shape,
    dst: Shape,
    *,
    src_site: int = SITE_RIGHT,
    dst_site: int = SITE_LEFT,
    elbow: bool = True,
    label: str | None = None,
    color: RGBColor | None = None,
) -> Connector:
    """Glue a connector from ``src`` to ``dst`` with an arrowhead at the end.

    Sites: 0=top, 1=left, 2=bottom, 3=right. Dragging either shape in
    PowerPoint keeps the line attached.
    """
    kind = MSO_CONNECTOR.ELBOW if elbow else MSO_CONNECTOR.STRAIGHT
    conn = slide.shapes.add_connector(kind, 0, 0, 0, 0)
    conn.begin_connect(src, src_site)
    conn.end_connect(dst, dst_site)
    conn.line.color.rgb = color or RGBColor(0x47, 0x55, 0x69)
    conn.line.width = Pt(1.5)
    ln = conn.line._get_or_add_ln()  # arrowheads need raw XML
    tail = ln.find(qn("a:tailEnd"))
    if tail is None:
        tail = ln.makeelement(qn("a:tailEnd"), {})
        ln.append(tail)
    tail.set("type", "triangle")
    if label:
        _add_edge_label(slide, conn, label)
    return conn


def _add_edge_label(slide: Slide, conn: Connector, text: str) -> None:
    mid_x = (conn.begin_x + conn.end_x) // 2
    mid_y = (conn.begin_y + conn.end_y) // 2
    w, h = Inches(0.6), Inches(0.3)
    box = slide.shapes.add_textbox(mid_x - w // 2, mid_y - h - Inches(0.02), w, h)
    tf = box.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.text = text
    para = tf.paragraphs[0]
    para.alignment = PP_ALIGN.CENTER
    para.runs[0].font.size = Pt(MIN_FONT_PT)


# --------------------------------------------------------------------------- notes


def set_notes(slide: Slide, text: str) -> None:
    """Write speaker notes for ``slide`` (creates the notes page if needed)."""
    frame = slide.notes_slide.notes_text_frame
    if frame is None:
        raise ValueError("notes master has no body placeholder; cannot write notes")
    frame.text = text


# --------------------------------------------------------------------------- CLI


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] != "layouts":
        print("usage: pptx_kit.py layouts <template.pptx|.potx>", file=sys.stderr)
        return 2
    prs = open_template(argv[2])
    width_in = Emu(prs.slide_width).inches
    height_in = Emu(prs.slide_height).inches
    print(f"slide size: {width_in:.3f}in x {height_in:.3f}in")
    print(f"existing slides: {len(prs.slides)}")
    print("\n".join(describe_layouts(prs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
