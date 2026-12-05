# Workflows

## At the counter

The customer joins the shop wifi. The name and password are in the window where the shop was started, and in the shop's saved settings (created the first time the shop starts). They scan the code in that window, or type the address under it: `http://10.42.0.1/`. The page opens in the phone's own browser.

They choose their files or take a photo, check them, and send them. On a phone, **Choose files** asks whether to open documents or the photo gallery so the camera shortcut stays on **Take a photo** only. The page confirms when the shop computer has them. Printing still happens here.

On this computer the counter is already open. `scripts/start-shop` opened it, and that same window is the shop: leave it open, and type off to close the shop. If the counter window was closed, `scripts/open-counter` opens it again. Files that arrived while it was closed are already there, under their own names. They choose pages, how many copies, and how large it sits on the page, then press Print. The page is shown in grey because the printer is black and white.

Try again prepares a file that failed. Print again sends one that already went, or one the printer refused. Delete moves it to Trash. A second print of a file that is already printing is refused. New files play a short sound after the counter has been clicked once, which is a limit of the browser, and the list updates on its own.

The words on both screens are the sentences from the server.

## A customer sends files

The page is one screen. They can choose several files, add more, and remove a mistake (Undo brings it back; Remove all asks first). Photos and the first page of a PDF are previewed on the phone. Tapping a file opens it there.

Send moves the files together, a few at a time. Each row says whether it is waiting, sending, received, or failed. The shop has a file when that file's upload answers. That is receipt, not printing. If one fails, the others stay received, and Try again sends only the ones that didn't arrive.

`GET /shop` tells the phone the shop name and the largest file it will take. It does not include the wifi password.

## A customer hands over a file

`POST /upload` with one form field, `file`. The page calls this once per file.

Accepted: PDF, Word (`.doc`, `.docx`), OpenDocument text, Rich Text, named UTF-8 text (`.txt`, `.md`, `.csv`, `.tsv`), and photos (JPEG, PNG, WEBP, GIF, BMP, TIFF, HEIC). The chooser offers only these printable types; the server reads file bytes as well, so a video, audio file, or arbitrary binary cannot be accepted by renaming it. A photo is one page, including a phone picture that also carries an HDR gain map. A multi-page TIFF still prints every sheet.

```bash
curl -s -F "file=@/path/to/file.pdf" http://127.0.0.1:8088/upload
```

```json
{"ok": true, "message": "Received."}
```

The phone only learns that the file arrived. It cannot download it, and it is not given a code to read out. A bad type, an empty file, a locked PDF, a file over 64 MB, a full disk, or too many uploads in a few minutes comes back as `{"ok": false, "message": "..."}` with a sentence that can be shown as-is.

The file then moves `received → converting → ready` on its own. Failures stay in the list with `can_retry: true` when preparing failed, or `can_print: true` when the PDF exists but printing failed.

## The counter

All of these refuse any connection that is not from the laptop itself. A phone gets "This page isn't available."

The counter screen puts the file list on the left, the print controls beside it, and the page preview on the right. The printer status sits at the bottom right of the window. The preview is one A4 sheet, the paper that will come out, not the shape of the file. It is white, with a clear edge and soft lift shadow, and a slightly darker well between one sheet and the next. The page keeps its own shape and sits in the middle. It is grey because this printer is black and white. Under the sheet, a slider sets how large the page sits on the paper, from 40% to 125%. 100% is the normal fit: the whole page, as large as the sheet allows. Above that the page grows, and anything that passes the edge of the paper is left off. The preview is what prints. Smaller and larger sizes stay centered, and the page changes as the slider moves. Turning a page, and laying two pages across the sheet, move the pictures already saved, so they follow the click. A large new file may take a moment the first time it is opened. One line then says how many of its pictures are ready, such as "Preparing preview, 8 of 25". After that, scrolling back to a page does not prepare it again. Right and up grow it by one percent. Left and down shrink it by one percent. Print uses that same size. The line under the slider says "This is how the page will look." When there is more than one page, a scrollbar sits just to the right of the sheet, with a little room around it, and moves through the pages. The sheet itself stays clear. Files are grouped by the year, then the month, then the day they were sent, newest first. Today’s year, month, and day are open. Older ones are closed until someone opens them. A closed day with something still to print shows a small mark, so it is not easy to miss. In the list, a file’s name is regular weight, a step quieter than the date above it, with the time smaller and softer on the right. A thin line sits between files in the same day, and it steps aside when a file is selected.

| Request | What it does |
| --- | --- |
| `GET /admin/health` | The process is up. |
| `GET /admin/printer` | `ready`, `busy`, `off`, `missing`, or `down`, plus a sentence. |
| `GET /admin/jobs` | Newest first. Optional `?status=ready`. |
| `GET /admin/jobs/{id}` | One job. |
| `GET /admin/jobs/{id}/file` | The prepared PDF, once it exists. |
| `GET /admin/jobs/{id}/previews` | How many page pictures are ready: `total`, `ready`, and `revision`. Not cached. |
| `GET /admin/jobs/{id}/previews/{page}?v={revision}` | One grey picture of that page. Kept by the browser; a new revision is a new address. |
| `GET /admin/jobs/{id}/pair` | Normalized Citizenship slot boxes and saved rotation state (`pair` and `angle`). |
| `POST /admin/jobs/{id}/rotate` | Rotate a Citizenship front/back slot (`target: "pair"`), whole Citizenship sheet (`"sheet"`), or single photo (`"image"`) clockwise. The answer includes `preview` (`total`, `ready`, `revision`) so the sheet can show the new picture. |
| `POST /admin/jobs/{id}/print` | Body `{"pages": "all", "copies": 1, "fit": 100, "rotations": {"2": 90}, "landscape": true, "echo": [3]}`. `fit` (40–125), `rotations` (1-based page to 0/90/180/270), `landscape` (two pages on each sheet), and `echo` (pages copied onto an empty right half) are optional. |
| `POST /admin/jobs/{id}/stop` | Finishes the one page already with CUPS, then stops before another page is sent. |
| `POST /admin/jobs/{id}/continue` | Continues a stopped run from its next unconfirmed page. |
| `POST /admin/jobs/{id}/reprint-last` | Repeats the last confirmed page, then continues the stopped run. |
| `POST /admin/jobs/{id}/discard` | Discards a stopped run and returns the file to Ready to print. |
| `POST /admin/imports` | One file from the counter, the same door as a phone upload. A video or a sound file is refused and named. |
| `POST /admin/imports/clipboard` | Files copied in the file manager, when the browser could not hand over the bytes. |
| `POST /admin/imports/notice` | The sentence for a paste: how many were added, and what was left out. |
| `POST /admin/citizenship` | Body `{"ids": ["…", "…"]}`, two different single-page files, first then second. Answers with the new one-page file. |
| `POST /admin/jobs/{id}/retry` | Prepare again after a conversion failure. |
| `POST /admin/jobs/{id}/trash` | Move it to Trash. The file stays. A page already with the printer is allowed to finish, but no further page is sent. |
| `POST /admin/jobs/{id}/restore` | Bring it back from Trash. |
| `DELETE /admin/jobs/{id}` | Delete it for good. Only once it is in Trash. It never cuts off a page already with the printer. |
| `GET /admin/events` | Server-sent events. A nudge, not the record. On reconnect, load the job list again. |

A job object carries `name`, `status`, `label`, `message`, `page_count`, `pages`, `copies`, `print_total`, `print_done`, `can_print`, and `can_retry`. A printing run uses `waiting`, `printing`, `stopping`, and `stopped` around the usual file states. The counter shows "Printing page 37 of 100", or "Printing sheet 7 of 13" when two pages share a landscape sheet. Stop is on screen while the run is waiting and while a page is printing. It finishes the sheet already with the printer, then shows Continue, Reprint last page, and Discard. A page the printer accepted is counted, including when this Canon notes it as `processing-to-stop-point`. When landscape is on, the line under the page choice counts those sheets.

On the counter, pages are one choice: all, even pages only, odd pages only, or a custom from–to range. For All, even, or odd, the line that says how many pages will print, such as `54 pages in total`, sits directly under the choice that is checked. A small gap keeps it with that choice, and a little more room comes before the next one. Choosing another option moves the line under the new choice. For a custom range, the same line sits under the From and To fields and follows the numbers as they are typed. The preview shows only those pages, in the order they will print. Changing the choice does not open the file again: the sheet dissolves into the new pages. From and to only appear for a custom range, and they stay between 1 and the last page. The print request is `all`, `odd`, `even`, `2`, or `1-3`. A list such as `1-3, 5` is still accepted. Out of range is refused. Copies have both direct number entry and −/+ controls; the default limit is 100 and can be changed with `PRINTO_MAX_COPIES`. Pages times copies cannot pass 400 sheets.

Printing a `done` job sends it again. That is the reprint. The printer being off refuses the print and leaves the file ready. A second click while it is already `printing` is refused.

`done` / "Sent to the printer." means CUPS confirmed each page in the run. It does not prove a person watched the final sheet land in the tray. If the result looks wrong, print it again. If the printer becomes unavailable or a page waits too long, the run stops in place so the owner can fix the printer and Continue deliberately.

## Files from this computer

On the counter, copy the files in the file manager and press Ctrl+V, or drop them on the window. They show up in the same list, under the day they were added, and print the same way as a file from a phone. Pasting into a number or a page field still pastes that text.

A short note says how many were added, and it stays for about two seconds. A video, a sound file, a folder, or anything else that can't be printed stays out. One video says that video files aren't supported, with a red mark. A mix says how many you tried, how many were added, and that the rest aren't supported.

## Citizenship

Citizenship sits at the top right of the counter. It puts two single pages on one sheet: the first one chosen near the top, the second just under it. Done stays quiet until both are chosen. Cancel steps back. The new file is named Citizenship_1.pdf, then Citizenship_2.pdf, and it opens on its own so it can be printed like any other file. When it lands, the sidebar row opens in place with its full name already visible, Today opens if it was shut, and the two chosen photos converge onto the blank page in the preview before the real render takes over. Citizenship files carry a small ID-card mark in the list. Reduced motion keeps the same outcome with no height or fly-in effects.

## Changing the counter

`./shopkeeperpanel` opens the same counter with the same files already in the shop. It does not turn on the hotspot. Starting it closes an earlier shop or counter from this checkout, then opens a fresh counter in the terminal you used. Leave that window open while you change the page; saving updates what you see. Type off when you are done looking.

## Keeping files

A file stays until someone presses Delete. That moves it to Trash, grouped by the day it was sent, the same way as the counter. Nothing is thrown away because it was printed, or because a day has passed. From Trash, Restore puts it back. Select, then Delete, asks first; only a yes removes the file for good. If a copy had already started, the printer is asked to stop.

If the laptop loses power, the next start picks up whole files, prepares anything that was mid-conversion, and asks CUPS about anything that was mid-print. It will not call a job done just because the process died after sending it, unless CUPS still has that job as completed.
