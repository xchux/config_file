# HTML Web Deck Workflow

Output is **one self-contained `.html` file** (inline CSS/JS, no build step, works offline).
Start from [../assets/html-deck-template.html](../assets/html-deck-template.html): copy it, then
replace the `<section class="slide">` elements.

## Template handling

| User gave | Do |
|---|---|
| Nothing | Use the template's default theme tokens. |
| HTML/CSS template | Reuse its CSS (inline it) and markup patterns; map its colors/fonts onto the `:root` variables; keep its navigation if it has one, otherwise use ours. |
| `.pptx` / `.potx` | Use it as a brand source: theme colors from `ppt/theme/theme1.xml` (`a:clrScheme`), fonts from `a:fontScheme`, logo from `ppt/media/`. |
| Brand guide | Fill `--primary`, `--accent`, `--text`, `--bg`, `--font-*` from it. |

Only change design tokens in `:root`; don't sprinkle colors through the markup.

## Slide markup

Each slide is a `<section class="slide" data-type="…">` with an `<h2>` action title and an
`<aside class="notes">` for speaker notes (hidden; press `N` to show).

| Type | Markup |
|---|---|
| Bullets | `<ul>` with ≤ 6 `<li>` |
| Two-column | `<div class="cols">` with two `<div>` |
| Big number | `<div class="big">20%</div><p class="caption">…</p>` |
| Table | plain `<table>`, `<thead>` styled by the theme |
| Chart | inline `<svg>` (bars/lines with direct labels) — no chart CDN for simple charts |
| Diagram | inline `<svg>` boxes + arrows, or `<pre class="mermaid">` only if loading Mermaid from a CDN is acceptable |

Same content rules as PPTX: action titles, 6x6, nothing tiny. The template scales a
1920×1080 stage, so use px from the type scale: title 64–76 px, body 34–40 px, min 28 px.

## Behaviour provided by the template

- 16:9 stage scaled to fit the window; `←/→`, `PageUp/PageDown`, `Space`, `Home/End` navigation;
  `#/5` deep links; `N` toggles notes; `F` fullscreen.
- `@media print` puts one slide per page, so *Print → Save as PDF* exports the deck.

## Verify

Open with Playwright, screenshot each slide at 1920×1080 (`location.hash = '#/N'`), check for
overflow (`el.scrollHeight > el.clientHeight` on each `.slide`), and look at the screenshots.
