# Design system (counter)

The shop counter and shared `common.css` use one light theme: cool neutrals, ink for controls, and four signal hues (red, amber, green, blue) each with a single meaning. Terracotta and serif titling are retired on the counter.

## Tokens

Defined in `src/printo/web/common.css`: canvas `#F5F5F7`, surface `#FFFFFF`, sunken `#EDEDF0`, ink `#1D1D1F`, secondary text `#6E6E73`, and signal colors per the product spec in `zinfo.md`.

## Typography

Inter (variable, bundled at `src/printo/web/fonts/InterVariable.woff2`, served as `/c/fonts/InterVariable.woff2`). Weights 400–600 only; tabular figures for counts and sizes.

## Rules

Color is information, not decoration. Ink carries checkboxes, sliders, focus rings, and primary actions. Red is only Stop/Delete/failed; blue is live/waiting; amber is printer attention; green is brief success.

## Counter preview paper

Each A4 sheet is white with a defined edge and a layered drop shadow (`--paper-edge`, `--paper-elev` on `.preview` in `counter/app.css`). The scroll well behind stacked pages uses `--sunken` so sheets read clearly against the canvas desk. In landscape, an empty half shows a 72px white circle with an ink plus, floating on the sheet. After a copy the same circle shows a minus and stays on top of that side. The minus clears the copy and the plus returns.

## Citizenship arrival

No green glow or typing on the new row. The row opens in place (about 300 ms), Today’s folders open first when they were shut (about 250 ms), folder counts roll (about 150 ms), and citizenship files keep a small ID-card icon. Preview: the previous page fades out (about 150 ms), then the two chosen photos converge onto a blank sheet before the real render; lift shadows exist only during that move.