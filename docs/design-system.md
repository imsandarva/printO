# Design system (counter)

The shop counter and shared `common.css` use one light theme: cool neutrals, ink for controls, and four signal hues (red, amber, green, blue) each with a single meaning. Terracotta and serif titling are retired on the counter.

## Tokens

Defined in `src/printo/web/common.css`: canvas `#F5F5F7`, surface `#FFFFFF`, sunken `#EDEDF0`, ink `#1D1D1F`, secondary text `#6E6E73`, and signal colors per the product spec in `zinfo.md`.

## Typography

Inter (variable, bundled at `src/printo/web/fonts/InterVariable.woff2`, served as `/c/fonts/InterVariable.woff2`). Weights 400–600 only; tabular figures for counts and sizes.

## Rules

Color is information, not decoration. Ink carries checkboxes, sliders, focus rings, and primary actions. Red is only Stop/Delete/failed; blue is live/waiting; amber is printer attention; green is brief success.