---
name: git-ai 커밋·PR 초안 생성기 설명 덱
description: White-paper technical briefing deck. One claim per slide, one piece of evidence under it, one blue accent.
colors:
  ink: "#111827"
  ink-secondary: "#374151"
  mute: "#6b7280"
  faint: "#9ca3af"
  hairline: "#e5e7eb"
  soft: "#f3f4f6"
  code-paper: "#f6f7f9"
  paper: "#ffffff"
  desk: "#d8dbe0"
  projection-black: "#0b0d10"
  evidence-blue: "#257de0"
  evidence-blue-ink: "#1a5fb0"
  before-blue: "#9cc3ef"
  blue-wash: "#eaf2fc"
  regression-orange: "#f47230"
  regression-orange-ink: "#b4461a"
  orange-wash: "#fdeee5"
  orange-border: "#f7b892"
  baseline-gray: "#bdbdbd"
typography:
  display:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "104px"
    fontWeight: 700
    lineHeight: 1.12
    letterSpacing: "-0.035em"
  statement:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "84px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.03em"
  headline:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "68px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.028em"
  numeral:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "96px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.04em"
    fontFeature: "tnum"
  title:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "40px"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "-0.02em"
  lead:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "36px"
    fontWeight: 400
    lineHeight: 1.5
  body:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "32px"
    fontWeight: 400
    lineHeight: 1.55
  subhead:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1.35
    letterSpacing: "-0.015em"
  body-sm:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "29px"
    fontWeight: 400
    lineHeight: 1.55
  table-head:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "21px"
    fontWeight: 600
    lineHeight: 1.4
  chrome:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "19px"
    fontWeight: 400
    lineHeight: 1.4
    fontFeature: "tnum"
  code:
    fontFamily: "JetBrains Mono, D2Coding, ui-monospace, SFMono-Regular, Consolas, monospace"
    fontSize: "23px"
    fontWeight: 400
    lineHeight: 1.62
  source:
    fontFamily: "JetBrains Mono, D2Coding, ui-monospace, SFMono-Regular, Consolas, monospace"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: 1.4
rounded:
  focus: "4px"
  sm: "6px"
  md: "8px"
  lg: "10px"
  xl: "12px"
  pill: "50%"
spacing:
  stage-x: "128px"
  stage-top: "96px"
  stage-bottom: "150px"
  gap-s: "28px"
  gap-m: "48px"
  gap-l: "72px"
  column: "80px"
  list: "26px"
components:
  code-inline:
    backgroundColor: "{colors.soft}"
    textColor: "{colors.ink}"
    typography: "{typography.code}"
    rounded: "{rounded.sm}"
    padding: "0.08em 0.34em"
  code-block:
    backgroundColor: "{colors.code-paper}"
    textColor: "{colors.ink}"
    typography: "{typography.code}"
    rounded: "{rounded.lg}"
    padding: "30px 38px"
  flow-step:
    backgroundColor: "{colors.soft}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "16px 26px"
  flow-step-current:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.lg}"
    padding: "16px 26px"
  flow-step-accent:
    backgroundColor: "{colors.evidence-blue}"
    textColor: "{colors.paper}"
    rounded: "{rounded.lg}"
    padding: "16px 26px"
  note:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.xl}"
    padding: "30px 36px"
  note-blue:
    backgroundColor: "{colors.blue-wash}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.xl}"
    padding: "30px 36px"
  note-orange:
    backgroundColor: "{colors.orange-wash}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.xl}"
    padding: "30px 36px"
  bar-fill-after:
    backgroundColor: "{colors.evidence-blue}"
    rounded: "{rounded.sm}"
    height: "60px"
  bar-fill-before:
    backgroundColor: "{colors.before-blue}"
    rounded: "{rounded.sm}"
    height: "60px"
  bar-fill-baseline:
    backgroundColor: "{colors.baseline-gray}"
    rounded: "{rounded.sm}"
    height: "60px"
  bar-fill-regression:
    backgroundColor: "{colors.regression-orange}"
    rounded: "{rounded.sm}"
    height: "60px"
  table-row-highlight:
    backgroundColor: "{colors.blue-wash}"
    textColor: "{colors.ink-secondary}"
  table-row-warning:
    backgroundColor: "{colors.orange-wash}"
    textColor: "{colors.ink-secondary}"
  toc-item:
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "10px"
  toc-item-current:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.md}"
    padding: "10px"
  key-hint:
    textColor: "{colors.mute}"
    typography: "{typography.chrome}"
    rounded: "{rounded.md}"
    padding: "6px 10px"
  progress-bar:
    backgroundColor: "{colors.soft}"
    height: "6px"
---

# Design System: git-ai 커밋·PR 초안 생성기 설명 덱

## Overview

**Creative North Star: "The Keynote Briefing Paper"**

A standard in-house technical talk, finished to keynote level. Every slide is a white 1920×1080 sheet carrying one claim as a large bold Korean sentence, and directly under it one piece of evidence: a table, an HTML-drawn bar chart, a pipeline, or a real terminal log. Nothing on the sheet is decoration. Emphasis comes from size, weight, one blue, and a hairline rule, never from fills, cards, or icons.

The world is a presentation for one listener at a laptop, so density is that of a well-set report page, not a billboard: 32px body copy at 1.55 leading, 68px headlines, generous 128px side margins and a reserved bottom band for the source line and chrome. The palette is locked to the matplotlib figures in `presentation/figures/make_figures.py`, so a number reads in the same color on a slide, in a chart, and in the report. Good and bad results carry equal weight: orange marks rejected responses, leaked values and truncated output as plainly as blue marks what passed.

Rejected, carried over from the user's direction choice for the pilot deck (2026-12-09): highlighter emphasis, card grids, and decorative icons, the look of an "AI-made deck".

**Key Characteristics:**
- White paper (#ffffff) sheet on a cool gray desk (#d8dbe0), black (#0b0d10) in fullscreen.
- One accent, evidence blue (#257de0); orange (#f47230) only means rejected, leaked or truncated.
- Pretendard for every word; JetBrains Mono only for code, IDs, paths, commands and the source line.
- Tables with horizontal rules only; tabular numerals in every figure and column.
- Claim first, evidence on the next keypress.
- A mono source line on every evidence slide, linking the file the claim comes from.

## Colors

A neutral Tailwind-gray ink ladder on white, one blue accent with a before/after pair, and one orange reserved for failure, matched one-to-one to the project's chart palette.

### Primary
- **Evidence Blue** (#257de0): what passed, the visible output, the active thing. Bar fills, the accent flow step (`responses` 검증), bullet dashes, focus rings, the progress bar fill. Used as a fill or mark, not as small text.
- **Evidence Blue Ink** (#1a5fb0): blue as text. Highlighted words in headlines (`.blue`), the last stage of a pipeline, `ok` table cells (허용), module labels on the cover, TOC slide numbers, the generated result line and Markdown headings in code.
- **Before Blue** (#9cc3ef): the hidden part of a stacked bar (reasoning tokens) and the second run in figures; also link underlines and the blue note border.
- **Blue Wash** (#eaf2fc): highlighted table rows, the blue note, the task tag, text selection.

### Secondary
- **Regression Orange** (#f47230): rejected, leaked, truncated. Bar fill for the truncated output, HTTP 502 cells in figures.
- **Regression Orange Ink** (#b4461a): orange as text. Failing values (`.bad`, `td.bad`), configuration errors, `[WARN]`/`[ERROR]` lines in terminal logs.
- **Orange Wash** (#fdeee5) with **Orange Border** (#f7b892): warning rows and the orange note.

### Neutral
- **Ink** (#111827): headlines, bold text, first table column, table header rule, the dashed max_tokens cap, current flow step, current TOC item.
- **Ink Secondary** (#374151): body paragraphs, list items, table cells, note text.
- **Mute** (#6b7280): table headers, lead on the cover, labels under numerals, source line, footer chrome, key hints. This is the lowest contrast allowed for text at any size.
- **Faint** (#9ca3af): flow arrows, the arrow between cover stats, the dimmed half of a statement slide at 84px. Marks and display-size de-emphasis only.
- **Hairline** (#e5e7eb): row rules, column dividers, note borders, kbd outlines.
- **Soft** (#f3f4f6): inline code, flow steps, model tokens, progress track.
- **Code Paper** (#f6f7f9): code block ground.
- **Baseline Gray** (#bdbdbd): reserved neutral chart fill, kept for parity with the figure palette. Chart fill only.
- **Paper** (#ffffff), **Desk** (#d8dbe0), **Projection Black** (#0b0d10): the sheet, the window behind it, and the window in fullscreen.

### Named Rules
**The One Accent Rule.** Blue is the only accent. Orange is not a second accent; it is a verdict, and appears only where something is rejected, leaked, failed or truncated.

**The Fill-and-Ink Rule.** Each hue has a fill value and an ink value. Fills (#257de0, #f47230) paint bars, tokens and rings; text in that hue uses the ink value (#1a5fb0, #b4461a). Never set running text in the fill value.

**The Figure Palette Lock Rule.** Blue for what passed or is visible, light blue for the hidden or second series, gray neutral, orange for rejected or truncated: the same four values as `presentation/figures/make_figures.py`. A new chart, on a slide or in matplotlib, uses these and no others.

## Typography

**Display Font:** Pretendard Variable (with Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui)
**Body Font:** Pretendard Variable
**Label/Mono Font:** JetBrains Mono 400/500/700 (with D2Coding, ui-monospace, Consolas)

**Character:** One neo-grotesque family carrying Korean and Latin evenly, set tight and heavy at the top and open and gray below; the mono appears only where the text is literally something to type or open. Both fonts are self-hosted so the file works offline.

### Hierarchy
- **Display** (700, 104px, 1.12, -0.035em): cover title only.
- **Statement** (700, 84px, 1.2, -0.03em): the single sentence of a statement slide, optionally with a faint second half.
- **Headline** (700, 68px, 1.2, -0.028em, balanced wrap, max 1560px): the claim on every content slide. It is a full sentence, not a topic label.
- **Numeral** (700, 96px, 1, -0.04em, tabular): side-by-side figures in the `vs` row; cover stats at 64px, bar values at 44px.
- **Title** (700, 40px, 1.3): h2 inside a slide; the TOC heading at 32px.
- **Lead** (400, 36px, 1.5, Ink Secondary, max 1420px): the sentence directly under a headline.
- **Body** (400, 32px, 1.55, Ink Secondary, max 1480px, pretty wrap): paragraphs and list items.
- **Subhead** (700, 30px, 1.35): column heads and pipeline stage names.
- **Body Small** (400, 29px, 1.55): the takeaway paragraph under evidence and column body text.
- **Table** (27px, 1.4; dense 26px, compare 28px); **Table Head** (600, 21px, Mute).
- **Code** (JetBrains Mono 400, 23px, 1.62); inline code at 0.84em, weight 500.
- **Chrome** (19px, Mute, tabular) and **Source** (JetBrains Mono 18px, Mute).

### Named Rules
**The One Family Rule.** Pretendard sets every word of prose, numbers included. JetBrains Mono is for code, file paths, module names, commands, terminal logs and the source line, and nothing else.

**The Tabular Numbers Rule.** Every number that can be compared is set with `font-variant-numeric: tabular-nums`, and numeric table columns align right.

**The Keep-All Rule.** Korean breaks by word (`word-break: keep-all`); headlines use `text-wrap: balance`, paragraphs `text-wrap: pretty`.

## Layout

A fixed 1920×1080 stage, scaled uniformly to fit the window (`transform: scale(var(--s))`), so every measurement is authored in stage pixels. Slides pad 96px top, 128px sides, 150px bottom; the bottom 150px is reserved for the source line (bottom 92px), the chrome line (bottom 38px: module and slide title left, `n / N` right) and a 6px progress bar whose white 2px ticks mark the module boundaries. Light slides (`.mid`, `.st`) center their content vertically with a 72px top pad.

Columns are CSS grid: two equal columns at an 80px gap, or 3:7, 4:6 and 6:4 splits; three-up rows divided by 1px hairlines with 48px inner padding, never boxed. Vertical rhythm steps 28 / 48 / 72px (`gap-s`, `gap-m`, `gap-l`); list items sit 26px apart.

### Named Rules
**The One Claim Rule.** One headline sentence and one piece of evidence per slide. If a second table is needed, it is a second slide.

**The Source Line Rule.** Every slide that shows evidence ends with a mono source line, `근거` followed by the linked file and the section or function, at the fixed bottom position. Terminal logs come from `README.md` or `presentation/demo.sh`, never typed from memory.

## Elevation & Depth

Flat. The slide surface carries no shadows; hierarchy comes from weight, size and the 2px ink rule. The only shadows belong to the viewer, not the slide: the stage sits on the desk with `0 24px 70px -20px rgba(17,24,39,.35)` (removed in fullscreen and print), and a TOC entry lifts by `0 1px 3px rgba(17,24,39,.08)` on hover.

### Named Rules
**The Flat Paper Rule.** Nothing on the 1920×1080 sheet casts a shadow. Separation is a hairline, a 2px ink rule, or a tinted row.

## Shapes

Quietly rounded: 6px on inline code, kbd keys and bar ends; 8px on tags and TOC items; 10px on code blocks and flow steps; 12px on notes, the largest radius in the system. Circles appear only as the 30px ink counter of numbered lists. Tables are open: a 2px ink rule under the header, 1px hairline rules between rows, no vertical rules, no outer frame, no zebra stripes. Bars are square at the axis and rounded only at their value end (`0 6px 6px 0`) against a 2px ink axis. The drawn glyphs are the flow arrow, a stroked SVG mask in Faint, and the 3px dashed ink cap line on stacked bars.

## Components

### Flow and Pipeline
- **Flow:** soft gray steps (#f3f4f6, 10px radius, 16px 26px, 30px/600) joined by the faint arrow; the current step inverts to ink, the result step fills Evidence Blue, an optional step is a 2px hairline outline.
- **Pipeline:** three stages under a 2px ink top rule, each a 22px mute stage name, a 38px tabular value and a 21px mute provenance line; the answer stage's value turns Evidence Blue Ink.

### Terminal Log (signature)
A code block holding a real `git-ai` run, cut only by removing lines, never by rewording. `[INFO]` lines in Ink, skipped-but-harmless lines in Mute, the generated result in Evidence Blue Ink bold, `[WARN]`/`[ERROR]` in Regression Orange Ink bold. Long logs drop to 20–21px inside the block; the block never scrolls.

### Before/After Table
Three columns: what was staged, what the AI receives, which rule fired. The verdict column turns orange only for a miss (a value that leaked) and stays neutral for over-masking, which costs context, not secrecy.

### HTML Charts
- **Bars:** 330px label column (28px/600 with 21px mute sub-label), a 2px ink axis, 60px fills in the four figure colors, the value set 44px/700 just past the bar end, orange ink when the value is a failure.
- **Stacked bars (`.bars.stack`):** a Before Blue segment (hidden reasoning tokens) squared off, then the Evidence Blue segment (visible output) rounded at its end, Regression Orange when truncated; a 3px dashed ink line marks the max_tokens cap. Values set 34px as `추론 + 출력`. A swatch legend sits above.
- **Compact bars (`.bars.compact`):** for eight or more rows; 36px fills, 14px gap, mono 24px labels (module names), 30px values.

### Tables
Header 21px/600 Mute over a 2px ink rule, cells 17px 22px padding with 1px hairline rows, first column ink 600, no side padding at the table edges. Highlight rows take Blue Wash, warning rows Orange Wash, both with a 16px inset on the first cell.

### Notes
A 2px hairline frame, 12px radius, 30px 36px padding, 28px Ink Secondary text opened by a bold lead-in phrase. Blue and orange variants swap in the wash and border. Notes hold a rule or caveat, at most two side by side; they are not a card grid.

### Numerals Row (`vs`) and Cover Stats
Three figures under a 2px ink rule, separated by hairlines, 96px numerals with 26px mute labels. Coloring follows meaning: Evidence Blue Ink for the misleading-good or improved number, Regression Orange Ink for the bad one, ink otherwise.

### Code
Blocks on Code Paper with a 1px hairline and 10px radius, comments Faint, keywords Evidence Blue Ink bold, errors Regression Orange Ink bold. Inline code on Soft, 6px radius, never wrapped.

### Navigation and Chrome
- **Chrome line:** 19px Mute; module name in Ink Secondary 600, then slide title; page counter tabular at right.
- **Progress bar:** 6px Soft track, Evidence Blue fill animating width over 300ms, white 2px module ticks.
- **Key hint:** a text button at bottom-left of the cover, 20px Mute with kbd keys (mono 17px, 1px hairline, 2px bottom border, 6px radius); hover takes a Soft ground.
- **TOC overlay:** near-white (rgba(248,249,251,.98)) full-screen grid of five columns (도입 + 모듈 1–4), each headed by a 18px mute label over a 2px ink rule; items are 17px rows with blue-ink numbers, the current slide inverted to ink. Opens with O or Esc (O in fullscreen).
- **Focus:** 3px Evidence Blue outline at 3px offset on everything focusable.

### Motion
Slides cross-fade over 240ms on `cubic-bezier(.16,1,.3,1)`. Evidence marked `data-step` reveals on the next keypress: opacity switches instantly and the block rises 10px over 120ms, so the evidence lands rather than fades. Only evidence (pipeline, bars, tables, logs, the takeaway) is stepped; headlines never are. Reduced motion removes all transitions; print expands every step and sets one slide per 1920×1080 page.

## Do's and Don'ts

### Do:
- **Do** write every headline as the slide's claim in one sentence (68px/700) and put exactly one piece of evidence under it.
- **Do** draw charts in HTML with the deck's fonts and the four figure colors (#257de0 passed/visible, #9cc3ef hidden/second, #bdbdbd neutral, #f47230 rejected/truncated).
- **Do** set colored text in the ink values (#1a5fb0, #b4461a) and keep the fill values for marks.
- **Do** end every evidence slide with the mono `근거` source line linking the actual file and function or section.
- **Do** use tabular numerals and right alignment for every compared number.
- **Do** separate columns and rows with 1px #e5e7eb hairlines and a 2px #111827 rule, not boxes.
- **Do** keep text at #6b7280 or darker; #9ca3af is for arrows and display-size de-emphasis.
- **Do** step-reveal evidence with instant opacity and a 120ms 10px rise, and honor reduced motion.

### Don't:
- **Don't** use highlighter-style emphasis, card grids, or decorative icons.
- **Don't** put a small label, tag or kicker above a headline; the headline stands alone.
- **Don't** use orange for anything but rejected, leaked, failed or truncated results.
- **Don't** add shadows to anything on the slide sheet.
- **Don't** use JetBrains Mono for prose, headings or numbers in charts.
- **Don't** add vertical rules, outer frames or zebra striping to tables.
- **Don't** use a radius above 12px, or circles except the numbered-list counters.
- **Don't** put full-bleed dark dividers in the 20-minute deck; modules are marked by progress-bar ticks and the chrome line.
- **Don't** retype or paraphrase terminal output; rerun `presentation/demo.sh` and copy.
