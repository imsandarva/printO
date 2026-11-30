"""Files from this computer join the same queue as a phone, and unprintable ones are named plainly."""

import time

from printo.messages import bad_type, empty_file, not_found, too_big
from printo.services.clipboard import paths_from
from printo.services.media import refusal
from printo.services.notice import describe
from tests.support import pdf_bytes, running


def _wait(client, name, statuses, seconds=5):
    deadline = time.time() + seconds
    last = None
    while time.time() < deadline:
        jobs = client.get("/admin/jobs").json()["jobs"]
        last = next((job for job in jobs if job["name"] == name), None)
        if last and last["status"] in statuses:
            return last
        time.sleep(0.05)
    raise AssertionError(last)


def test_paths_from_a_file_manager_copy():
    gnome = "copy\nfile:///home/shop/a%20b.pdf\nfile:///home/shop/a%20b.pdf\n"
    assert [path.as_posix() for path in paths_from(gnome, "file:///tmp/other.jpg\r\n")] == ["/home/shop/a b.pdf"]
    assert paths_from("cut\nfile:///tmp/clip.mp4\n", "")[0].name == "clip.mp4"
    listed = paths_from("", "file:///tmp/x.pdf\r\n# comment\r\nhttp://example.com/a.pdf\r\n/etc/passwd\r\n")
    assert [path.name for path in listed] == ["x.pdf"]
    assert paths_from("file://localhost/tmp/n.pdf\n", "")[0] == paths_from("", "file:///tmp/n.pdf")[0]
    assert paths_from("hello there", "/home/shop/plain.pdf") == []


def test_video_and_audio_are_named_and_a_real_pdf_is_not():
    assert refusal("clip.mp4", b"\x00\x00\x00\x18ftypisom" + b"\x00" * 8) == "video"
    assert refusal("notes.pdf", b"\x00\x00\x00\x18ftypisom" + b"\x00" * 8) == "video"
    assert refusal("clip.mp4", b"%PDF-1.7\n") is None
    assert refusal("song.wav", b"RIFF\x00\x00\x00\x00WAVE") == "audio"
    assert refusal("song.mp3", b"ID3\x03\x00") == "audio"
    assert refusal("photo.heic", b"\x00\x00\x00\x18ftypheic" + b"\x00" * 8) is None
    assert refusal("page.webp", b"RIFF\x00\x00\x00\x00WEBP") is None
    assert refusal("notes.bin", b"not a file") is None


def test_the_note_matches_what_was_pasted():
    assert describe(3, 3)["form"] == "snack" and describe(3, 3)["message"] == "Imported 3 files."
    assert describe(1, 1)["message"] == "Imported 1 file."
    video = describe(1, 0, video=1)
    assert video["form"] == "dialog" and video["tone"] == "video" and video["message"] == "This video isn't supported."
    assert describe(2, 0, video=2)["message"] == "Video files aren't supported."
    assert describe(1, 0, audio=1)["message"] == "This audio file isn't supported."
    assert describe(3, 0, audio=3)["message"] == "Audio files aren't supported."
    mixed = describe(5, 3, video=1, audio=1)
    assert mixed["title"] == "Some files weren't added"
    assert mixed["message"] == "You tried to import 5 files. Only 3 were added. The others aren't supported."
    assert "files we can print" in describe(2, 0, video=1, other=1)["message"]
    assert describe(1, 0, other=1)["message"] == bad_type()
    assert "inside" in describe(1, 0, folders=1)["message"]
    assert describe(1, 0, problems=[too_big()])["message"] == too_big()
    assert describe(0, 0) is None
    full = describe(4, 1, full=True)
    assert full["tone"] == "full" and "too full" in full["message"] and "1 file" in full["message"]


def test_pasted_pdf_is_a_normal_file(tmp_path):
    with running(tmp_path) as (client, _ctx, _cups):
        response = client.post("/admin/imports", files={"file": ("notes.pdf", pdf_bytes(), "application/pdf")})
        assert response.status_code == 201
        assert response.json()["job"]["name"] == "notes.pdf"
        job = _wait(client, "notes.pdf", {"ready"})
        assert job["can_print"] is True


def test_video_audio_and_junk_are_refused_before_they_join_the_list(tmp_path):
    with running(tmp_path) as (client, _ctx, _cups):
        video = client.post("/admin/imports", files={"file": ("clip.mp4", b"\x00\x00\x00\x18ftypisom" + b"\x00" * 16, "video/mp4")})
        assert video.status_code == 415 and video.json()["reason"] == "video"
        assert "video" in video.json()["message"].lower()
        audio = client.post("/admin/imports", files={"file": ("song.wav", b"RIFF\x00\x00\x00\x00WAVE", "audio/wav")})
        assert audio.status_code == 415 and audio.json()["reason"] == "audio"
        named = client.post("/admin/imports", files={"file": ("clip.mp4", b"%PDF-1.7\n" + pdf_bytes(), "application/octet-stream")})
        assert named.status_code == 201 and named.json()["job"]["name"] == "clip.mp4"
        junk = client.post("/admin/imports", files={"file": ("notes.bin", b"not-a-real-file", "application/octet-stream")})
        assert junk.status_code == 415 and junk.json()["reason"] == "unsupported" and "PDF" in junk.json()["message"]
        empty = client.post("/admin/imports", files={"file": ("a.pdf", b"", "application/pdf")})
        assert empty.status_code == 400 and "empty" in empty.json()["message"]
        names = [job["name"] for job in client.get("/admin/jobs").json()["jobs"]]
        assert names == ["clip.mp4"]


def test_counter_paste_is_not_limited_like_a_phone(tmp_path):
    with running(tmp_path, uploads_per_ip=1, uploads_global=1) as (client, _ctx, _cups):
        assert client.post("/upload", files={"file": ("a.pdf", pdf_bytes(), "application/pdf")}).status_code == 201
        limited = client.post("/upload", files={"file": ("b.pdf", pdf_bytes(), "application/pdf")})
        assert limited.status_code == 429
        pasted = client.post("/admin/imports", files={"file": ("c.pdf", pdf_bytes(), "application/pdf")})
        assert pasted.status_code == 201


def test_a_phone_cannot_paste_at_the_counter(tmp_path):
    with running(tmp_path, client_host="10.42.0.8") as (phone, _ctx, _cups):
        denied = phone.post("/admin/imports", files={"file": ("a.pdf", pdf_bytes(), "application/pdf")})
        assert denied.status_code == 404
        assert phone.post("/admin/imports/clipboard").status_code == 404
        assert phone.post("/admin/imports/notice", json={"tried": 1, "imported": 1}).status_code == 404


def test_clipboard_imports_the_printable_ones_and_says_what_was_left_out(tmp_path):
    with running(tmp_path) as (client, ctx, _cups):
        pdf = tmp_path / "letter.pdf"
        pdf.write_bytes(pdf_bytes())
        video = tmp_path / "clip.mp4"
        video.write_bytes(b"\x00\x00\x00\x18ftypisom" + b"\x00" * 16)
        ctx.paste.read_paths = lambda: [pdf, video]
        notice = client.post("/admin/imports/clipboard").json()["notice"]
        assert notice["form"] == "dialog"
        assert notice["message"] == "You tried to import 2 files. Only 1 was added. The others aren't supported."
        assert [job["name"] for job in client.get("/admin/jobs").json()["jobs"]] == ["letter.pdf"]
        ctx.paste.read_paths = lambda: [video]
        assert client.post("/admin/imports/clipboard").json()["notice"]["message"] == "This video isn't supported."
        ctx.paste.read_paths = lambda: [tmp_path]
        assert "inside" in client.post("/admin/imports/clipboard").json()["notice"]["message"]
        ctx.paste.read_paths = lambda: [tmp_path / "gone.pdf"]
        assert client.post("/admin/imports/clipboard").json()["notice"]["message"] == not_found()
        ctx.paste.read_paths = lambda: []
        assert client.post("/admin/imports/clipboard").json()["notice"] is None


def test_notice_route_and_a_file_that_is_too_big(tmp_path):
    with running(tmp_path) as (client, _ctx, _cups):
        note = client.post("/admin/imports/notice", json={"tried": 5, "imported": 3, "video": 2}).json()["notice"]
        assert note["message"] == "You tried to import 5 files. Only 3 were added. The others aren't supported."
    with running(tmp_path, max_upload_bytes=32) as (client, ctx, _cups):
        huge = tmp_path / "big.pdf"
        huge.write_bytes(b"%PDF-" + b"a" * 80)
        ctx.paste.read_paths = lambda: [huge]
        assert client.post("/admin/imports/clipboard").json()["notice"]["message"] == too_big()
        assert empty_file() == "That file is empty. Please choose the file again."
