# Native PowerPoint Diagrams (flowcharts, architecture, process)

Flowcharts, architecture diagrams and step breakdowns **must** be drawn with native AutoShapes and
Connectors (python-pptx / PptxGenJS) so the user can edit text, recolor and drag nodes in
PowerPoint. **Never** paste a Mermaid / Graphviz / matplotlib bitmap.
(Mermaid is fine as a *planning* sketch in the outline, and inside HTML decks.)

## 1. Shape mapping

| Meaning | Shape | `pptx_kit.add_node` kind |
|---|---|---|
| Start / End | Terminator (pill) or rounded rectangle | `terminator` |
| Process / action | Rectangle | `process` |
| Decision | Diamond — every outgoing branch labelled `Yes` / `No` | `decision` |
| Data / input-output | Parallelogram | `data` |
| Database / storage | Cylinder (magnetic disk / `CAN`) | `database` |
| Swimlane / group / module | Light rectangle on the lowest z-order, label top-left | `add_container` |

## 2. Connectors

- Arrows between nodes are **Connector objects** (`ELBOW` or `STRAIGHT`) with an end arrowhead —
  never free lines or arrow shapes.
- **Glue both ends** to connection sites so lines follow when a box is dragged:
  `0 = top, 1 = left, 2 = bottom, 3 = right` (`kit.connect(slide, a, b, src_site=…, dst_site=…)`).
  python-pptx marks glueing experimental for non-rectangles: render and check diamonds/cylinders.
- Routing: left→right flow uses right(3) → left(1); top→down uses bottom(2) → top(0).
  Prefer elbow or straight lines; no diagonal line crossing another node.
- Loop-backs go around the outside (e.g. bottom(2) → bottom(2)), never over text.
- Edge labels (`Yes`/`No`, protocol, verb) sit beside the line, 12 pt.

## 3. Grid and overlap guardrails

Compute the grid **before** drawing:

- 16:9 slide 13.333" × 7.5". Safe drawing area below the title:
  `left 0.8", top 1.8", width 11.7", height 5.0"`.
- N nodes in a row with width W and gap G must satisfy
  `N × W + (N − 1) × G ≤ 11.7"`, with `G ≥ 0.5"` for arrows and labels.
  `kit.row_boxes(n)` enforces this, shrinks W to fit and raises `LayoutError` otherwise.
- Two rows: call `row_boxes` twice with explicit `top` values (≥ 0.6" vertical gap).
- Text in shapes: centered horizontally and vertically, word-wrap on, 0.05" margins,
  **≥ 12 pt** (`add_node` enforces these).
- **Max 8 main nodes per slide.** More → split into an overview slide plus sub-process slides
  (`row_boxes` raises at 9).

## 4. Minimal example

```python
slide = prs.slides.add_slide(kit.layout_by_name(prs, "Title Only"))
slide.shapes.title.text = "Orders are validated before payment is captured"
b = kit.row_boxes(4)
start = kit.add_node(slide, "terminator", "Order received", b[0])
check = kit.add_node(slide, "decision", "Stock OK?", b[1])
pay = kit.add_node(slide, "process", "Capture payment", b[2])
end = kit.add_node(slide, "terminator", "Order confirmed", b[3])
kit.connect(slide, start, check)
kit.connect(slide, check, pay, label="Yes")
kit.connect(slide, pay, end)
# "No" branch: bottom(2) of the diamond -> top(0) of a node on a second row_boxes(..., top=...)
```

## 5. Other native visuals

- **Timeline**: a straight connector as the axis + small circles + labels alternating above/below.
- **Cycle**: 3–6 nodes on a circle (positions from `cos`/`sin`), connectors between neighbours.
- **Layered architecture**: stacked full-width containers (`add_container`) with service boxes inside.
- **Comparison / matrix**: `add_table`, or a 2×2 grid of rounded rectangles with axis labels.

## 6. Self-check

After saving, reopen and assert: no two node boxes overlap, every connector has both
`a:stCxn` and `a:endCxn`, every decision has ≥ 2 labelled outgoing edges, all text ≥ 12 pt.
Then render to PNG and look at it.
