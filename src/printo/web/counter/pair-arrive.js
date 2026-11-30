/* Citizenship preview: two chosen photos settle onto one sheet. */

import { pictureUrl, placePicture } from "./pictures.js";

const FRONT_DELAY = 0;
const BACK_DELAY = 80;
const MOVE_MS = 350;
const BLANK_MS = 150;

let redrawSheet = () => {};

export function hookPairArrive(redraw) {
  redrawSheet = typeof redraw === "function" ? redraw : () => {};
}

export function armPairArrive(view, sourceIds) {
  if (!view || !Array.isArray(sourceIds) || sourceIds.length !== 2 || !motionOk()) return;
  view.citizenshipArrive = sourceIds.slice(0, 2);
  view.pairArrive = { hold: true, token: (view.pairToken = (view.pairToken || 0) + 1), layer: null };
}

export function tryPairArrive(view) {
  if (!view?.open || !view.citizenshipArrive || !view.pairArrive || view.pairArrive.started) return;
  const sheet = view.stack?.firstElementChild;
  const boxes = view.pair?.boxes;
  if (!sheet || !Array.isArray(boxes) || boxes.length !== 2) return;
  view.pairArrive.started = true;
  runArrive(view, sheet, boxes);
}

async function runArrive(view, sheet, boxes) {
  const token = view.pairArrive.token;
  const sources = view.citizenshipArrive;
  view.citizenshipArrive = null;
  await wait(BLANK_MS);
  if (!alive(view, token)) return cleanup(view);
  const face = sheet.querySelector(".sheet-face");
  if (!face) return cleanup(view);
  const thumbs = await Promise.all(sources.map((id) => thumbOf(id)));
  if (!alive(view, token)) return cleanup(view);
  if (!thumbs[0]?.url && !thumbs[1]?.url) return cleanup(view);
  const layer = document.createElement("div");
  layer.className = "pair-arrive";
  layer.setAttribute("aria-hidden", "true");
  const floaters = [];
  for (let index = 0; index < 2; index += 1) {
    const box = boxes[index];
    const thumb = thumbs[index];
    if (!thumb?.url) continue;
    const slot = document.createElement("div");
    slot.className = "pair-arrive-slot";
    slot.style.left = (box.x * 100).toFixed(4) + "%";
    slot.style.top = (box.y * 100).toFixed(4) + "%";
    slot.style.width = (box.w * 100).toFixed(4) + "%";
    slot.style.height = (box.h * 100).toFixed(4) + "%";
    const img = document.createElement("img");
    img.alt = "";
    img.decoding = "async";
    img.draggable = false;
    loadFloater(img, thumb.url, () => placePicture(img, 0));
    slot.append(img);
    layer.append(slot);
    floaters.push({ img, index });
  }
  if (!floaters.length) return cleanup(view);
  face.append(layer);
  view.pairArrive.layer = layer;
  const sheetBox = sheet.getBoundingClientRect();
  const moves = floaters.map(({ img, index }) => moveFloater(img, index, sheetBox.height));
  await Promise.all(moves);
  if (!alive(view, token)) return cleanup(view);
  await waitUntilReady(view, token);
  if (!alive(view, token)) return cleanup(view);
  await handoff(view, layer, token);
}

function moveFloater(img, index, sheetHeight) {
  const drift = Math.min(24, Math.max(16, sheetHeight * 0.04));
  const fromY = index === 0 ? -drift : drift;
  const delay = index === 0 ? FRONT_DELAY : BACK_DELAY;
  img.style.opacity = "0";
  return new Promise((resolve) => {
    const start = () => {
      const anim = img.animate(
        [
          { opacity: 0, transform: "translate(-50%, calc(-50% + " + fromY + "px)) scale(1.06)", filter: "drop-shadow(0 14px 28px rgb(0 0 0 / 0.16))" },
          { opacity: 1, transform: "translate(-50%, -50%) scale(1)", filter: "none" },
        ],
        { duration: MOVE_MS, delay, easing: "cubic-bezier(0.22, 0.8, 0.24, 1)", fill: "forwards" },
      );
      anim.finished.then(resolve, resolve);
    };
    if (img.complete && img.naturalWidth) start();
    else img.onload = start;
  });
}

function loadFloater(img, url, onReady) {
  const probe = new Image();
  probe.decoding = "async";
  probe.onload = () => {
    if (!img.isConnected) return;
    img.src = url;
    onReady?.();
  };
  probe.src = url;
}

async function waitUntilReady(view, token) {
  if (view.ready >= view.pageCount) return;
  const started = performance.now();
  while (alive(view, token) && view.ready < view.pageCount && performance.now() - started < 12000) await wait(120);
}

async function handoff(view, layer, token) {
  const fade = layer.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 150, easing: "ease", fill: "forwards" });
  await fade.finished.catch(() => {});
  if (!alive(view, token)) return cleanup(view);
  layer.remove();
  view.pairArrive.hold = false;
  view.pairArrive.layer = null;
  if (view.stack && view.scroller) drawAfterHandoff(view);
}

function drawAfterHandoff(view) {
  for (const sheet of view.stack.children) {
    for (const half of sheet.querySelectorAll(".half")) {
      const img = half.querySelector("img");
      if (img?.dataset.src) revealHeld(img, Number(img.dataset.turn) || 0);
    }
    sheet.dataset.drawn = "";
  }
  redrawSheet();
}

function revealHeld(img, turn) {
  placePicture(img, turn);
  requestAnimationFrame(() => { if (img.isConnected) img.classList.add("is-placed"); });
}

async function thumbOf(jobId) {
  try {
    const body = await fetch("/admin/jobs/" + jobId + "/previews").then((res) => (res.ok ? res.json() : null));
    if (!body?.ok || !body.revision) return null;
    return { url: pictureUrl(jobId, 1, body.revision) };
  } catch {
    return null;
  }
}

export function cleanupPairArrive(view) {
  cleanup(view);
}

function cleanup(view) {
  if (!view?.pairArrive) return;
  view.pairArrive.layer?.remove();
  view.pairArrive.hold = false;
  view.pairArrive = null;
  view.citizenshipArrive = null;
}

function alive(view, token) {
  return Boolean(view?.open && view.pairArrive && view.pairArrive.token === token);
}

function motionOk() {
  return !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function wait(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}