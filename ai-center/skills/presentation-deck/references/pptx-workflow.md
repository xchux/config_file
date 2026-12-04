# PPTX Workflow (python-pptx)

Run everything with `uv` so no global install is needed:

```bash
SKILL=~/.claude/skills/presentation-deck          # Codex: ~/.agents/skills/presentation-deck
uv run --with python-pptx $SKILL/scripts/pptx_kit.py layouts template.potx   # inspect a template
uv run --with python-pptx build_deck.py
```

`scripts/pptx_kit.py` provides: `open_template` (.pptx and .potx), `remove_all_slides`,
`describe_layouts`, `layout_by_name`, `row_boxes` (grid math), `add_node`, `add_container`,
`connect` (glued connector + arrowhead + Yes/No label), `send_to_back`, `set_notes`.
Import it from the build script:

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("~/.claude/skills/presentation-deck/scripts").expanduser()))
import pptx_kit as kit
```

## A. With a template (.pptx / .potx)

1. **Inspect** — `pptx_kit.py layouts <template>`: slide size, existing slides, every layout with
   its placeholders (`idx:type:name`). If LibreOffice is available, render the template to PNG and
   look at each layout before choosing.
2. **Map** each outline slide type to a layout by name (e.g. Cover → "Title Slide",
   Bullets → "Title and Content", Section → "Section Header", Two-column → "Two Content",
   Diagram/Chart → "Title Only"). Write the mapping down; prefer the template's own layouts over
   drawing on "Blank".
3. **Build**
   ```python
   prs = kit.open_template("template.potx")
   kit.remove_all_slides(prs)                       # keep masters/theme, drop sample slides
   slide = prs.slides.add_slide(kit.layout_by_name(prs, "Title and Content"))
   slide.shapes.title.text = "Q3 revenue grew 20% on the new product line"
   body = slide.placeholders[1].text_frame          # idx from describe_layouts
   body.text = "First bullet"
   body.add_paragraph().text = "Second bullet"
   kit.set_notes(slide, "Source: finance dashboard …")
   prs.save("deck.pptx")
   ```
4. **Respect the theme**: inherit fonts, colors and bullet styles from placeholders. Only set
   explicit colors for diagram nodes / highlights, and take them from the template's theme
   palette (read `ppt/theme/theme1.xml` `a:clrScheme` if needed).
5. **Clean up**: delete or fill every empty placeholder on generated slides
   (`ph.element.getparent().remove(ph.element)`), so no "Click to add text" remains.
6. Use the template's slide size. The safe-area constants in `pptx_kit` assume 16:9
   13.333" × 7.5" — rescale your coordinates if the template differs.

## B. Without a template

```python
prs = Presentation()
prs.slide_width, prs.slide_height = kit.SLIDE_W, kit.SLIDE_H   # 16:9
BLANK = prs.slide_layouts[6]
```

Define one small theme up front and reuse it everywhere (no ad-hoc colors):

| Token | Default |
|---|---|
| Primary / accent | `#1E3A8A` / `#F59E0B` |
| Text / muted text | `#0F172A` / `#64748B` |
| Background / panel | `#FFFFFF` / `#F1F5F9` |
| Font | Latin `Calibri` / `Aptos`; CJK `Microsoft JhengHei` (zh-TW) — set both `latin` and `ea` |

Title at top-left (0.6", 0.4"), 36 pt bold; body from 1.6" down; slide number bottom-right.

## C. Native building blocks (priority order)

| Need | Use | Not |
|---|---|---|
| Text / bullets | placeholders or `add_textbox` with real paragraphs (`level` for indents) | text baked into an image |
| Data chart | `slide.shapes.add_chart(XL_CHART_TYPE.…, x, y, cx, cy, CategoryChartData())` — editable data sheet | matplotlib PNG |
| Table | `slide.shapes.add_table(rows, cols, …)`; header row bold, zebra via fill | image of a table |
| Flowchart / architecture / timeline | AutoShapes + glued connectors → [native-visuals.md](native-visuals.md) | Mermaid/Graphviz PNG |
| Big number card | rounded rectangle + 60–96 pt number + 18 pt caption | — |
| Icons | simple AutoShapes or an SVG/PNG icon set the user provides | emoji |
| Photos / logos / product screenshots | `add_picture` (keep aspect ratio) | — |

Check the python-pptx docs (Context7 `/websites/python-pptx_readthedocs_io_en`) before using an
API not shown here.

## D. Editing an existing deck

Read first (`uvx markitdown deck.pptx`, or dump `shape.text_frame.text` per slide), change content
in place shape by shape, keep formatting runs, and save to a new file name — never overwrite the
user's original.
