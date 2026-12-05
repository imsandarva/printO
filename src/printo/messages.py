"""Every sentence a person might read. The shop screen and the phone should not invent their own."""

from printo.domain.job import Job
from printo.domain.status import can_continue, can_print, can_retry, label_for


def received() -> str:
    return "Received."


def too_big() -> str:
    return "That file is too large to receive. Please try a smaller one."


def empty_file() -> str:
    return "That file is empty. Please choose the file again."


def bad_type() -> str:
    return "We can take a PDF, document, text file, or photo. This one isn't any of those."


def imported_files(count: int) -> str:
    return "Imported 1 file." if count == 1 else f"Imported {count} files."


def video_unsupported(count: int) -> str:
    return "This video isn't supported." if count == 1 else "Video files aren't supported."


def audio_unsupported(count: int) -> str:
    return "This audio file isn't supported." if count == 1 else "Audio files aren't supported."


def folders_unsupported() -> str:
    return "Folders aren't supported. Copy the files inside, then paste those."


def import_mixed(tried: int, kept: int) -> str:
    return f"You tried to import {_files(tried)}. Only {_added(kept)}. The others aren't supported."


def import_none(tried: int) -> str:
    if tried == 1:
        return "This file isn't something we can print."
    return f"You tried to import {_files(tried)}. None of them are files we can print."


def import_failed(tried: int, kept: int) -> str:
    if kept <= 0:
        return "That file couldn't be added." if tried == 1 else f"You tried to import {_files(tried)}. None of them could be added."
    return f"You tried to import {_files(tried)}. Only {_added(kept)}."


def counter_full() -> str:
    return "This computer is too full to add more files right now."


def counter_full_after(count: int) -> str:
    head = "Imported 1 file" if count == 1 else f"Imported {count} files"
    return f"{head}. This computer is too full to add the rest."


def unreadable() -> str:
    return "That file couldn't be opened."


def _files(count: int) -> str:
    return "1 file" if count == 1 else f"{count} files"


def _added(count: int) -> str:
    return "1 was added" if count == 1 else f"{count} were added"


def disk_full() -> str:
    return "The shop computer is too full to take new files right now. Please ask at the counter."


def rate_limited() -> str:
    return "A lot of files just came in. Please wait a minute and try again."


def try_again() -> str:
    return "Please try that again in a moment."


def damaged() -> str:
    return "This file looks damaged. Please ask them to send it again."


def pdf_locked() -> str:
    return "This PDF is locked with a password. Please ask for a copy that isn't locked."



def too_many_pages() -> str:
    return "This file has too many pages to print in one go. Please ask them to split it."


def too_many_sheets() -> str:
    return "That's too many sheets at once. Please print fewer pages or fewer copies."


def office_missing() -> str:
    return "Word documents can't be prepared on this computer yet. A PDF or a photo will work."


def office_timeout() -> str:
    return "This document took too long to prepare. Please ask them for a PDF."


def office_failed() -> str:
    return "This document couldn't be prepared. Please ask them for a PDF."


def convert_failed() -> str:
    return "This file couldn't be prepared. Please ask them to send it again."


def incomplete() -> str:
    return "This file didn't finish arriving. Please ask them to send it again."


def unexpected() -> str:
    return "Something went wrong. Please try again."


def hidden() -> str:
    return "This page isn't available."


def validation() -> str:
    return "That doesn't look right. Please try again."


def not_found() -> str:
    return "That file isn't here anymore."


def not_ready() -> str:
    return "This file isn't ready to print yet."


def already_printing() -> str:
    return "This one is already going to the printer."


def no_retry() -> str:
    return "This file doesn't need to be prepared again."


def bad_pages(page_count: int) -> str:
    return f"Those page numbers don't match this file. It has {page_count} pages."


def bad_copies(limit: int) -> str:
    return f"Please choose between 1 and {limit} copies."


def bad_fit(low: int, high: int) -> str:
    return f"Please keep the size between {low}% and {high}%."


def printer_ready() -> str:
    return "The printer is ready."


def printer_busy() -> str:
    return "The printer is working right now."


def printer_off() -> str:
    return "The printer is turned off or unplugged."


def printer_off_action() -> str:
    return "The printer is turned off or unplugged. Turn it on, then try again."


def printer_missing(name: str = "") -> str:
    if name:
        return f"The printer named {name} isn't set up on this computer."
    return "The printer isn't set up on this computer."


def printer_down() -> str:
    return "The printer service isn't responding. The file is still here."


def printing() -> str:
    return "Printing."


def waiting_to_print() -> str:
    return "Waiting for the printer."


def printing_page(current: int, total: int, *, sheet: bool = False) -> str:
    name = "sheet" if sheet else "page"
    return f"Printing {name} {current} of {total}."


def stopping(*, sheet: bool = False) -> str:
    name = "sheet" if sheet else "page"
    return f"Stopping after the {name} in the printer finishes."


def stopped_at(done: int, total: int, *, sheet: bool = False) -> str:
    name = "sheets" if sheet else "pages"
    return f"Stopped at {done} of {total} {name}."


def paused_for_printer(reason: str) -> str:
    return f"Paused at the printer: {reason}"


def sent() -> str:
    return "Sent to the printer."


def ready() -> str:
    return "Ready to print."


def preparing() -> str:
    return "Getting it ready."


def arrived() -> str:
    return "Just arrived."


def interrupted() -> str:
    return "Printing was interrupted. The file is still here, so you can try again."


def gave_up() -> str:
    return "This has been waiting on the printer for too long. Check the printer, then try again."


def rejected() -> str:
    return "The printer didn't accept this file. It is still here, so you can try again."


def compose_failed() -> str:
    return "This file couldn't be prepared for the printer. Please try again."


def citizenship_choose() -> str:
    return "Choose two files, one for the top and one for just below."


def citizenship_same() -> str:
    return "Choose two different files, one for the top and one for just below."


def citizenship_wait() -> str:
    return "One of these files isn't ready yet. Give it a moment, then try again."


def citizenship_pages() -> str:
    return "Each file needs to be a single page. One of these has more."


def citizenship_failed() -> str:
    return "Those two couldn't be placed on one page. Please try again."


def removed() -> str:
    return "Deleted."


def removed_but_printer() -> str:
    return "Deleted here, but the printer may still finish the copy it already started."


def trashed() -> str:
    return "Moved to Trash."


def trashed_but_printer() -> str:
    return "Moved to Trash. The printer may still finish the copy it already started."


def restored() -> str:
    return "Back at the counter."


def still_kept() -> str:
    return "Move it to Trash first."


def in_trash() -> str:
    return "That file is in Trash."


def running() -> str:
    return "printO is running."


def connected() -> str:
    return "Connected."


def customer_copy() -> dict[str, str]:
    """Every sentence on the customer page. The page fills {name}, {count}, {files}, {size}, {pct}, {done}, {total}, {current}."""
    return {
        "connected_shop": "Connected to shop",
        "connected_named": "Connected to {name}",
        "offline_short": "Not connected",
        "offline": "Connection interrupted. Check your Wi-Fi and try again.",
        "heading": "What would you like to print?",
        "support": "Choose a document, text file, or photo from your phone.",
        "choose": "Choose files",
        "pick_title": "Where are your files?",
        "pick_documents": "Documents and other files",
        "pick_gallery": "Photo gallery",
        "camera": "Take a photo",
        "camera_add": "Take a photo",
        "types": "PDF, documents, text files, and photos",
        "selected": "Selected files",
        "count_one": "1 file",
        "count_many": "{count} files",
        "tally": "{files} · {size}",
        "add": "Add more files",
        "remove_all": "Remove all",
        "remove": "Remove {name}",
        "view": "View {name}",
        "undo": "Undo",
        "removed_one": "Removed {name}",
        "removed_all": "Removed all files",
        "confirm_title": "Remove all files?",
        "confirm_body": "This clears everything you've selected.",
        "cancel": "Cancel",
        "send": "Send to shop",
        "sending": "Sending your files...",
        "keep_open": "Keep this page open while your files are being sent.",
        "waiting": "Waiting",
        "uploading": "Uploading",
        "uploading_pct": "Uploading · {pct}%",
        "received_word": "Received",
        "failed_word": "Failed",
        "retry": "Try again",
        "received_title": "Files received!",
        "received_body": "Your files have been successfully sent to the shop.",
        "collect": "You can now collect your printouts from the shopkeeper.",
        "partial": "{done} of {total} files received",
        "none_received": "These files weren't received.",
        "partial_help": "You can send the rest again.",
        "try_again_send": "You can try again.",
        "send_more": "Send more files",
        "unsupported": "This file type isn't supported.",
        "too_large": "This file is too large to send.",
        "empty": "That file is empty. Please choose the file again.",
        "duplicate": "Already selected.",
        "preview_fail": "Unable to preview this document.",
        "still_send": "This file is selected and can still be sent.",
        "close": "Close",
        "page": "{current} of {total}",
        "zoom_in": "Zoom in",
        "zoom_out": "Zoom out",
        "try_again": "Please try that again in a moment.",
        "opening": "Opening…",
        "noscript": "This page can't run in this browser. Please try a different one.",
    }


def present(job: Job) -> dict:
    return {
        "id": job.id,
        "name": job.original_name,
        "kind": job.kind,
        "status": job.status,
        "label": label_for(job.status),
        "message": job.message,
        "page_count": job.page_count,
        "pages": job.pages_spec,
        "copies": job.copies,
        "print_total": job.print_total,
        "print_done": job.print_done,
        "can_print": can_print(job),
        "can_retry": can_retry(job),
        "can_continue": can_continue(job),
        "created_at": job.created_at,
        "updated_at": job.updated_at,
        "trashed_at": job.trashed_at,
    }


def removed_event(job_id: str) -> dict:
    return {"id": job_id, "status": "canceled", "label": "Removed", "message": removed()}


def failure_after_wait(outcome: str) -> str:
    if outcome == "active":
        return gave_up()
    if outcome in {"aborted", "missing"}:
        return interrupted()
    if outcome == "unknown":
        return printer_down()
    return rejected()
