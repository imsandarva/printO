/* Landscape 2-up: two chosen pages side by side on one A4 landscape sheet.
   Each picture keeps its shape and sits in its own half. The print uses the same
   halves (148.5 by 210 millimetres), defined in domain/layout.py.
   A half with no picture yet stays empty. Nothing is stretched to fill it. */

import { el } from "./dom.js";
import { landscapeIcon, minusIcon, plusIcon } from "./icons.js";

/* ─── Button ─── */

export function createLandscapeButton(hooks) {
  const btn = el("button", {
    class: "landscape-btn",
    attrs: { type: "button", "aria-label": "2-up landscape", title: "Print two pages per sheet (L)" },
    on: {
      click: (event) => {
        event.stopPropagation();
        if (btn.disabled) return;
        hooks.onToggle?.();
      },
    },
  });
  btn.append(landscapeIcon());
  return btn;
}

export function syncLandscapeButton(btn, state) {
  if (!btn) return;
  btn.disabled = Boolean(state.busy);
  btn.classList.toggle("is-active", Boolean(state.landscape));
  btn.setAttribute("aria-pressed", state.landscape ? "true" : "false");
  const label = state.landscape ? "Exit 2-up landscape" : "2-up landscape — two pages per sheet";
  btn.setAttribute("aria-label", label);
  btn.setAttribute("title", (state.landscape ? "Exit 2-up" : "2-up per sheet") + " (L)");
}

/* ─── Pair builder ───
   Given a flat list of page numbers being printed, return an array of
   [leftPageNum, rightPageNum | null] pairs for 2-up layout. */
export function landscapePairs(pageNums) {
  const pairs = [];
  for (let i = 0; i < pageNums.length; i += 2)
    pairs.push([pageNums[i], pageNums[i + 1] ?? null]);
  return pairs;
}

/* Left pages that have no neighbour. Those are the only halves a copy can fill. */
export function lonelyLefts(pageNums) {
  const lefts = new Set();
  for (let i = 0; i < pageNums.length; i += 2) if (pageNums[i + 1] == null) lefts.add(pageNums[i]);
  return lefts;
}

/* A round mark on the empty half. Plus copies the page across; minus takes that copy away. It stays put either way. */
export function createHalfCopy(onPress) {
  const btn = el("button", {
    class: "half-copy",
    attrs: { "aria-label": "Copy this page to the empty side", title: "Copy this page across", hidden: "hidden" },
    on: {
      click: (event) => {
        event.stopPropagation();
        if (btn.hidden || btn.classList.contains("is-leaving")) return;
        onPress();
      },
    },
  });
  btn.dataset.mode = "plus";
  btn.append(plusIcon());
  return btn;
}

/* mode is "plus", "minus", or "off". The circle stays while the mark swaps. */
export function syncHalfCopy(btn, mode) {
  if (!btn) return;
  if (mode === "off") { hideCopy(btn); return; }
  revealCopy(btn);
  paintMark(btn, mode);
}

function paintMark(btn, mode) {
  if (btn.dataset.mode === mode) return;
  btn.dataset.mode = mode;
  const copied = mode === "minus";
  btn.replaceChildren(copied ? minusIcon() : plusIcon());
  btn.classList.toggle("is-copied", copied);
  btn.setAttribute("aria-label", copied ? "Clear this side" : "Copy this page to the empty side");
  btn.setAttribute("title", copied ? "Clear this side" : "Copy this page across");
}

function hideCopy(btn) {
  if (btn.hidden || btn.classList.contains("is-leaving")) return;
  if (reducedMotion()) { btn.hidden = true; return; }
  btn.classList.add("is-leaving");
  btn.addEventListener("animationend", () => { btn.hidden = true; btn.classList.remove("is-leaving"); }, { once: true });
}

/* The copy settles into the empty half. The page itself is not redrawn. */
export function playEcho(half) {
  if (!half || reducedMotion()) return;
  half.animate(
    [{ opacity: 0, transform: "translateX(10px)" }, { opacity: 1, transform: "none" }],
    { duration: 420, easing: "cubic-bezier(0.22, 1, 0.36, 1)" },
  );
}

function revealCopy(btn) {
  const wasHidden = btn.hidden;
  btn.classList.remove("is-leaving");
  btn.hidden = false;
  if (!wasHidden || reducedMotion()) return;
  btn.style.animation = "none";
  void btn.offsetWidth;
  btn.style.animation = "";
}

function reducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
