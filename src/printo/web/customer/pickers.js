/* Mobile browsers mix documents and image MIME types into one sheet that offers the camera.
   Desktop gets one picker. Phones choose documents or the gallery first, then the right input. */

const GALLERY_ACCEPT = ".jpg,.jpeg,.png,.webp,.gif,.bmp,.tif,.tiff,.heic,.heif";
const DOC_ACCEPT = ".pdf,.doc,.docx,.odt,.rtf,.txt,.md,.csv,.tsv,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/vnd.oasis.opendocument.text,application/rtf,text/plain,text/markdown,text/csv,text/tab-separated-values";
const ALL_ACCEPT = DOC_ACCEPT + "," + GALLERY_ACCEPT;

export function mountPickers(onFiles) {
  const desktop = document.getElementById("picker");
  const docs = document.getElementById("doc-picker");
  const gallery = document.getElementById("gallery-picker");
  const camera = document.getElementById("camera-picker");
  if (desktop) wire(desktop, onFiles);
  wire(docs, onFiles);
  wire(gallery, onFiles);
  wire(camera, onFiles);
  if (desktop) desktop.accept = ALL_ACCEPT;
  docs.accept = DOC_ACCEPT;
  gallery.accept = GALLERY_ACCEPT;
}

export function openFileChoice(copy) {
  if (isPhone()) showSheet(copy, (kind) => click(kind));
  else click("desktop");
}

export function openCamera() {
  document.getElementById("camera-picker").click();
}

function wire(input, onFiles) {
  input.addEventListener("change", () => {
    const list = input.files;
    if (list && list.length) onFiles(list);
    input.value = "";
  });
}

function click(kind) {
  const id = kind === "desktop" ? "picker" : kind === "gallery" ? "gallery-picker" : "doc-picker";
  const node = document.getElementById(id);
  if (node) node.click();
}

function isPhone() {
  return matchMedia("(hover: none) and (pointer: coarse)").matches;
}

function showSheet(copy, onPick) {
  const veil = document.createElement("div");
  veil.className = "veil pick-sheet";
  veil.setAttribute("role", "dialog");
  veil.setAttribute("aria-modal", "true");
  veil.setAttribute("aria-labelledby", "pick-title");
  const card = document.createElement("div");
  card.className = "ask pick-ask";
  const title = document.createElement("h2");
  title.id = "pick-title";
  title.textContent = copy.pick_title;
  const docs = document.createElement("button");
  docs.type = "button";
  docs.className = "pick";
  docs.textContent = copy.pick_documents;
  const gallery = document.createElement("button");
  gallery.type = "button";
  gallery.className = "pick";
  gallery.textContent = copy.pick_gallery;
  const cancel = document.createElement("button");
  cancel.type = "button";
  cancel.className = "quiet ask-cancel";
  cancel.textContent = copy.cancel;
  card.append(title, docs, gallery, cancel);
  veil.append(card);
  document.body.append(veil);
  document.body.classList.add("locked");
  gallery.focus();
  const close = () => {
    veil.remove();
    document.body.classList.remove("locked");
    document.removeEventListener("keydown", onKey);
  };
  const onKey = (event) => { if (event.key === "Escape") close(); };
  document.addEventListener("keydown", onKey);
  docs.addEventListener("click", () => { close(); onPick("docs"); });
  gallery.addEventListener("click", () => { close(); onPick("gallery"); });
  cancel.addEventListener("click", close);
  veil.addEventListener("click", (event) => { if (event.target === veil) close(); });
}