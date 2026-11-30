/* Citizenship: two files become one sheet. Row motion and the pairing bar live here. */

import { el } from "./dom.js";

export const ROW_ARRIVE_MS = 300;
export const FOLD_OPEN_MS = 250;
const PAIR_NAME = /^Citizenship_\d+\.pdf$/;

let bornChain = Promise.resolve();

export function isPairName(name) {
  return PAIR_NAME.test(name || "");
}

export function paintBar(root, model) {
  if (!root) return;
  const mode = model.pairing ? "on" : "off";
  if (root.dataset.mode !== mode) {
    root.dataset.mode = mode;
    root.replaceChildren(model.pairing ? live(model) : idle(model));
  }
  if (!model.pairing) return;
  const done = root.querySelector(".done");
  const cancel = root.querySelector(".cancel");
  if (!done || !cancel) return;
  const ready = model.count === 2 && !model.busy;
  done.disabled = !ready;
  cancel.disabled = Boolean(model.busy);
}

export function paintProcessing(on) {
  let node = document.getElementById("processing");
  if (!on) {
    if (node) node.remove();
    return;
  }
  if (node) return;
  node = el("div", { class: "veil processing", attrs: { id: "processing", role: "status", "aria-live": "polite" } });
  const card = el("div", { class: "processing-card" });
  card.append(el("span", { class: "spin", attrs: { "aria-hidden": "true" } }), el("p", { text: "Processing" }));
  node.append(card);
  document.body.append(node);
}

// Show the overlay only when the work actually takes a moment, and never as a flicker.
export function holdProcessing(paint) {
  let visible = false;
  let at = 0;
  const timer = window.setTimeout(() => {
    visible = true;
    at = performance.now();
    paint(true);
  }, 160);
  return function release() {
    window.clearTimeout(timer);
    if (!visible) {
      paint(false);
      return Promise.resolve();
    }
    const wait = Math.max(0, 480 - (performance.now() - at));
    return new Promise((resolve) => window.setTimeout(() => { paint(false); resolve(); }, wait));
  };
}

function motionOk() {
  return !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

// New Citizenship rows wait in line so two made back to back never stack.
export function queueBorn(run) {
  bornChain = bornChain.then(run, run);
  return bornChain;
}

// The new row opens at full height with its final name, then selection rests on it.
export function playBorn(born, paint, done) {
  let timer = 0;
  let stopped = false;
  const wait = Math.max(0, Number(born.delay) || 0);
  born.arriving = motionOk();
  paint();
  const stop = () => {
    stopped = true;
    window.clearTimeout(timer);
    if (born.arriving) { born.arriving = false; born.delay = 0; paint(); }
  };
  if (!born.arriving) { window.setTimeout(() => { if (!stopped) done(); }, 0); return stop; }
  timer = window.setTimeout(() => {
    if (stopped) return;
    born.arriving = false;
    born.delay = 0;
    paint();
    window.setTimeout(() => { if (!stopped) done(); }, 0);
  }, wait + ROW_ARRIVE_MS);
  return stop;
}

function idle(model) {
  return el("button", {
    class: "citizenship",
    text: "Citizenship",
    attrs: { "aria-pressed": "false" },
    on: { click: model.onStart },
  });
}

function live(model) {
  const row = el("div", { class: "pair-live" });
  const ready = model.count === 2 && !model.busy;
  row.append(
    el("button", { class: "pill cancel", text: "Cancel", disabled: model.busy, on: { click: model.onCancel } }),
    el("button", {
      class: "pill done",
      text: "Done",
      disabled: !ready,
      attrs: { "aria-disabled": ready ? "false" : "true" },
      on: { click: model.onDone },
    }),
  );
  return row;
}