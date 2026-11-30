/* Files copied on this computer. Ctrl+V, or a drop, lands them in the same list as a phone. */

import { el } from "./dom.js";
import { warnIcon } from "./icons.js";

const VIDEO = new Set(["mp4", "m4v", "mov", "mkv", "webm", "avi", "mpeg", "mpg", "wmv", "flv", "3gp", "3g2", "ts", "mts", "m2ts", "ogv", "vob"]);
const AUDIO = new Set(["mp3", "wav", "flac", "aac", "ogg", "oga", "m4a", "wma", "aiff", "aif", "opus", "amr", "mid", "midi", "m4b"]);
const AT_ONCE = 2;
const SHOWN_FOR = 2000;
const ADDING_AFTER = 380;

let chain = Promise.resolve();
let addingTimer = 0;
let snackGen = 0;

export function watchPaste() {
  document.addEventListener("paste", onPaste);
  document.addEventListener("dragover", onDragOver);
  document.addEventListener("dragleave", onDragLeave);
  document.addEventListener("drop", onDrop);
  document.addEventListener("dragend", () => document.body.classList.remove("dropping"));
  document.addEventListener("keydown", onEscape, true);
}

export function takeFiles(files) {
  const job = () => sendFiles({ files: Array.from(files || []), folders: 0 });
  const done = chain.then(job);
  chain = done.catch(() => {});
  return done;
}

function onPaste(event) {
  const picked = taken(event.clipboardData);
  const has = picked.files.length || picked.folders;
  if (!has && editing(event.target)) return;
  event.preventDefault();
  if (has) queue(() => sendFiles(picked));
  else if (!editing(event.target)) queue(sendClipboard);
}

function onDragOver(event) {
  if (!carriesFiles(event.dataTransfer)) return;
  event.preventDefault();
  document.body.classList.add("dropping");
}

function onDragLeave(event) {
  if (event.relatedTarget && document.documentElement.contains(event.relatedTarget)) return;
  document.body.classList.remove("dropping");
}

function onDrop(event) {
  document.body.classList.remove("dropping");
  if (!carriesFiles(event.dataTransfer)) return;
  event.preventDefault();
  const picked = taken(event.dataTransfer);
  if (picked.files.length || picked.folders) queue(() => sendFiles(picked));
}

function onEscape(event) {
  if (event.key !== "Escape" || !document.getElementById("import-notice")) return;
  event.preventDefault();
  event.stopPropagation();
  closeDialog();
}

function queue(job) {
  chain = chain.then(job).catch(() => {});
}

function taken(data) {
  const files = [];
  let folders = 0;
  if (!data) return { files, folders };
  const items = data.items ? Array.from(data.items) : [];
  for (const item of items) {
    if (item.kind !== "file") continue;
    const entry = item.webkitGetAsEntry && item.webkitGetAsEntry();
    if (entry && entry.isDirectory) { folders += 1; continue; }
    const file = item.getAsFile && item.getAsFile();
    if (file) files.push(file);
  }
  if (!files.length && !folders && data.files) for (const file of Array.from(data.files)) files.push(file);
  return { files, folders };
}

function carriesFiles(data) {
  return Boolean(data && data.types && Array.from(data.types).includes("Files"));
}

function editing(target) {
  if (!target || !target.closest) return false;
  const field = target.closest("input, textarea, select, [contenteditable='true']");
  return Boolean(field) && !field.disabled && !field.readOnly;
}

async function sendClipboard() {
  holdAdding();
  try {
    const body = await postJSON("/admin/imports/clipboard", {});
    if (!body || body.ok === false) {
      reveal({ form: "dialog", tone: "warn", title: "", message: (body && body.message) || "Please try that again in a moment." });
      return;
    }
    reveal(body.notice || null);
  } catch {
    reveal({ form: "dialog", tone: "warn", title: "", message: "Please try that again in a moment." });
  } finally {
    clearAdding();
  }
}

async function sendFiles(picked) {
  const tally = blank(picked);
  const waiting = [];
  for (const file of picked.files) {
    const kind = mediaKind(file);
    if (kind === "video" || kind === "audio") tally[kind] += 1;
    else waiting.push(file);
  }
  if (waiting.length) holdAdding();
  try {
    await pool(waiting, tally);
    reveal(await askNotice(tally));
  } catch {
    // Same words as the server, used only when that reply never arrives after the files already did.
    if (tally.imported && !tally.video && !tally.audio && !tally.other && !tally.folders && !tally.problems.length && !tally.full) {
      reveal({ form: "snack", tone: "plain", title: "", message: tally.imported === 1 ? "Imported 1 file." : "Imported " + tally.imported + " files." });
    } else {
      reveal({ form: "dialog", tone: "warn", title: "", message: "Please try that again in a moment." });
    }
  } finally {
    clearAdding();
  }
}

function blank(picked) {
  return {
    tried: picked.files.length + picked.folders, imported: 0, video: 0, audio: 0, other: 0,
    folders: picked.folders, problems: [], full: false,
  };
}

async function pool(files, tally) {
  const pending = files.slice();
  const width = Math.min(AT_ONCE, pending.length);
  if (!width) return;
  await Promise.all(Array.from({ length: width }, () => worker(pending, tally)));
}

async function worker(pending, tally) {
  while (pending.length && !tally.full) {
    const file = pending.shift();
    const body = await upload(file);
    if (body.ok) { tally.imported += 1; continue; }
    if (body.reason === "full") { tally.full = true; pending.length = 0; return; }
    if (body.reason === "video" || body.reason === "audio") { tally[body.reason] += 1; continue; }
    if (body.reason === "unsupported") { tally.other += 1; continue; }
    tally.problems.push(body.message || "Please try that again in a moment.");
  }
}

async function upload(file) {
  const body = new FormData();
  body.append("file", file, file.name || "file");
  try {
    const response = await fetch("/admin/imports", { method: "POST", body });
    const payload = await response.json();
    return payload && typeof payload === "object" ? payload : { ok: false, message: "Please try that again in a moment." };
  } catch {
    return { ok: false, message: "Please try that again in a moment." };
  }
}

async function askNotice(tally) {
  if (!tally.tried && !tally.imported) return null;
  const body = await postJSON("/admin/imports/notice", {
    tried: tally.tried, imported: tally.imported, video: tally.video, audio: tally.audio,
    other: tally.other, folders: tally.folders, problems: tally.problems, full: tally.full,
  });
  if (!body || body.ok === false) throw new Error("notice");
  return body.notice || null;
}

async function postJSON(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload || {}),
  });
  return response.json();
}

function mediaKind(file) {
  const type = String(file.type || "").toLowerCase();
  if (type.startsWith("image/") || type === "application/pdf" || type.startsWith("text/")) return "";
  if (type.startsWith("video/")) return "video";
  if (type.startsWith("audio/")) return "audio";
  const ext = extension(file.name);
  if (VIDEO.has(ext)) return "video";
  if (AUDIO.has(ext)) return "audio";
  return "";
}

function extension(name) {
  const base = String(name || "").split(/[/\\]/).pop();
  const dot = base.lastIndexOf(".");
  if (dot < 0 || dot === base.length - 1) return "";
  return base.slice(dot + 1).toLowerCase();
}

function holdAdding() {
  window.clearTimeout(addingTimer);
  addingTimer = window.setTimeout(() => { addingTimer = 0; paintSnack("Adding your files…", 0); }, ADDING_AFTER);
}

function clearAdding() {
  window.clearTimeout(addingTimer);
  addingTimer = 0;
}

function reveal(notice) {
  clearAdding();
  if (!notice) { removeSnack(); return; }
  if (notice.form === "snack") { closeDialog(); paintSnack(notice.message, SHOWN_FOR); return; }
  removeSnack();
  openDialog(notice);
}

function paintSnack(message, life) {
  const gen = ++snackGen;
  let node = document.getElementById("snack");
  if (!node) {
    node = el("div", { class: "snack", attrs: { id: "snack", role: "status", "aria-live": "polite" } });
    document.body.append(node);
  }
  node.classList.remove("leaving");
  node.textContent = message || "";
  if (life > 0) {
    window.setTimeout(() => {
      if (gen !== snackGen) return;
      node.classList.add("leaving");
      window.setTimeout(() => { if (gen === snackGen) node.remove(); }, 180);
    }, life);
  }
}

function removeSnack() {
  snackGen += 1;
  const node = document.getElementById("snack");
  if (node) node.remove();
}

function openDialog(notice) {
  closeDialog();
  const heading = notice.title || notice.message || "";
  const detail = notice.title && notice.message !== notice.title ? notice.message : "";
  const veil = el("div", {
    class: "veil",
    attrs: { id: "import-notice", role: "dialog", "aria-modal": "true", "aria-labelledby": "import-title" },
  });
  const card = el("div", { class: "ask notice" });
  const mark = el("div", { class: "notice-mark", attrs: { "aria-hidden": "true" } });
  mark.append(warnIcon());
  card.append(mark, el("h2", { attrs: { id: "import-title" }, text: heading }));
  if (detail) card.append(el("p", { text: detail }));
  const actions = el("div", { class: "notice-actions" });
  const ok = el("button", { class: "notice-ok", text: "OK", on: { click: closeDialog } });
  actions.append(ok);
  card.append(actions);
  veil.append(card);
  veil.addEventListener("click", (event) => { if (event.target === veil) closeDialog(); });
  document.body.append(veil);
  ok.focus();
}

function closeDialog() {
  const veil = document.getElementById("import-notice");
  if (veil) veil.remove();
}
