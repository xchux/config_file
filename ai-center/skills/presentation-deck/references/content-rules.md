# Content, Narrative and Layout Rules

Applies to both PPTX and HTML output.

## 1. Content density

- **One idea per slide.** The title is an *action title*: a full-sentence conclusion, not a topic.
  - Bad: "Q3 Revenue Report"
  - Good: "Q3 revenue grew 20% on the new product line"
- **6x6 rule.** At most 6 bullets per slide; each bullet ≤ ~12 English words (≈ 6–10 CJK characters).
  No paragraphs of prose on a slide.
- **Speaker notes carry the detail.** Explanations, data sources, caveats and the spoken script go
  into speaker notes; the slide stays minimal. Every content slide has notes.

## 2. Narrative arc

- Structure the deck with **SCQA** (Situation → Complication → Question → Answer) or the
  **pyramid principle** (answer first, then supporting arguments).
- A reader skimming only the titles should get the whole story.
- **Rhythm:** never more than 3 bullet-list slides in a row. The 4th must switch layout:
  chart, big-number card, comparison table, two-column, or diagram.
- Typical skeleton: Cover → (Agenda for > 10 slides) → SCQA body with section dividers →
  Summary / recommendation → Next steps / Ask → Q&A / Appendix.

## 3. Visual layout

- **Whitespace:** keep 30–40% of the slide empty. Consistent margins (≥ 0.5" PPTX / ≥ 4vw HTML).
- **Type scale:** title 32–40 pt › subtitle / key number 24–28 pt › body 18–20 pt.
  **Nothing below 14 pt** on a slide (diagram labels: 12 pt minimum, see native-visuals.md).
- **Alignment:** everything snaps to a grid; left-align body text; one accent color for emphasis.
- **Visuals over text:** processes, architectures and trends become diagrams or charts, never a
  paragraph describing them. Name the chart type in the outline (bar comparison, line trend,
  funnel, stacked bar, scatter, big-number card).
- **Charts:** one message per chart, stated in the title; highlight the bar/line that matters,
  grey the rest; label data directly instead of relying on a legend; no 3D, no pie > 5 slices.
- **Contrast:** text/background ≥ 4.5:1. Don't put text on busy photos without a scrim.

## 4. Outline format

Each slide in an outline (before building) is written as:

```
[Slide N] <type>
Title: <action title>
Visual: <bullets ≤ 6, or the chart / diagram / table spec>
Notes: <speaker notes>
```

Slide types: Cover, Agenda, Section, Bullets, Two-column, Comparison table, Big number, Chart,
Diagram (flowchart / architecture / timeline / cycle), Quote, Summary, Q&A, Appendix.
