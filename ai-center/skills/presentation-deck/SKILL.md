---
name: presentation-deck
description: Build a presentation as an editable PowerPoint (.pptx) or as an HTML web slide deck, optionally on top of a user template (.pptx/.potx, HTML/CSS theme, or brand guide). Use when the user asks for slides, a deck, a pitch, a presentation, a talk, a keynote, or to turn a doc/outline/data into slides. Always asks the output format and template first, applies one-idea-per-slide content rules, and draws diagrams with native PowerPoint shapes and connectors instead of images.
---

# Presentation Deck (PPTX or HTML)

## Step 0 — Ask before building (mandatory)

Do not write a single slide until both answers are known. Ask in one message
(use the question tool if available); skip a question only if the user already answered it.

1. **Output format**
   - `PPTX` — editable PowerPoint file (native text, shapes, charts, tables, speaker notes).
   - `HTML` — single-file web slide deck (opens in a browser, keyboard navigation, print-to-PDF).
2. **Template**
   - `None` — use the default theme in this skill.
   - `PPTX template` — path to a `.pptx` / `.potx` (company master, layouts, theme fonts/colors).
   - `HTML template` — path to an HTML/CSS deck or theme to reuse.
   - `Brand guide` — colors / fonts / logo only; build the theme from them.

Also confirm, if not obvious: audience, talk length (≈ 1 slide per 1–2 min),
language of the slides, and the source material (doc, notes, data, repo).

A template from the other format is still usable as a *brand source*:
a `.pptx` template for an HTML deck → extract theme colors/fonts; an HTML theme for a
PPTX deck → map its CSS variables to theme colors.

## Step 1 — Outline first, then build

Write the outline and get a quick OK before generating files. Follow
[references/content-rules.md](references/content-rules.md). Every slide in the outline has:

```
[Slide N] <type: Cover | Agenda | Section | Bullets | Two-column | Comparison table | Big number | Chart | Diagram | Quote | Summary | Q&A>
Title: <action title — a full-sentence conclusion>
Visual: <≤ 6 short bullets, or the chart/diagram/table spec>
Notes: <speaker notes — the detail, sources and script>
```

## Step 2 — Build

| Format | Read | Tooling |
|---|---|---|
| PPTX | [references/pptx-workflow.md](references/pptx-workflow.md) + [references/native-visuals.md](references/native-visuals.md) | `python-pptx` via `uv run`; helpers in [scripts/pptx_kit.py](scripts/pptx_kit.py) |
| HTML | [references/html-workflow.md](references/html-workflow.md) | start from [assets/html-deck-template.html](assets/html-deck-template.html) |

Write the build as a script (`build_deck.py`) next to the output so the deck can be regenerated
after edits; do not hand-edit XML.

## Step 3 — Verify (do not skip)

1. Re-open the output and dump text per slide; check every outline slide exists, in order, with notes.
2. Render and look at it:
   - PPTX: `soffice --headless --convert-to pdf deck.pptx` then `pdftoppm -png -r 60 deck.pdf slide`
     (if LibreOffice is missing, say so and list what could not be checked).
   - HTML: open in a browser (Playwright screenshot per slide at 1920×1080).
3. Fix: text overflow / clipped text, overlapping shapes, arrows crossing nodes, < 14 pt body text,
   contrast, empty placeholders left from the template, slide count vs. talk length.
4. Report: output path, slide count, template used, anything not verified.

## Hard rules

- One idea per slide; action titles; detail goes to speaker notes.
- Native first (PPTX): text boxes, AutoShapes, connectors, `add_chart`, `add_table` — never a
  screenshot/PNG of a chart, table, flowchart or Mermaid diagram. Raster images only for photos,
  logos and real product screenshots.
- With a template: use its layouts and placeholders, never hard-code fonts/colors that fight the
  theme, and remove the template's sample slides.
- Never invent numbers, quotes or sources. Mark placeholders as `[TBD: …]` and list them at the end.
