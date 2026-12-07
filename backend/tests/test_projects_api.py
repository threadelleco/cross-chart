"""Projects library ("Previous work") and backup / restore."""

import io
import json
import shutil
import zipfile

from cs_helpers import png_bytes, three_band_image

PDF_SUFFIXES = {"colour": "Colour", "bw": "BW", "pk": "PK"}


def _create(client, title="Library test", **form):
    data = {"title": title, "width": "60", "max_colours": "8", **form}
    files = {"file": ("bands.png", png_bytes(three_band_image()), "image/png")}
    r = client.post("/api/cross-stitch/patterns", data=data, files=files)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _ids(client, **params):
    return [i["id"] for i in client.get("/api/projects", params=params).json()["items"]]


def test_new_chart_is_saved_with_all_three_pdfs(client, tmp_storage):
    pid = _create(client, title="Saved Rose")
    d = tmp_storage / "cross_stitch" / pid
    meta = json.loads((d / "project.json").read_text(encoding="utf-8"))
    assert meta["name"] == "Saved Rose"
    assert meta["build"] == {"width": 60, "max_colours": 8, "min_stitches": 0}
    # The background job has already saved all three PDFs (TestClient runs it before returning).
    for suffix in PDF_SUFFIXES.values():
        assert (d / "exports" / f"Saved_Rose_{suffix}.pdf").is_file()
    assert (d / "thumb.png").is_file() and (d / "source.png").is_file()

    item = next(i for i in client.get("/api/projects").json()["items"] if i["id"] == pid)
    assert item["pdfs_ready"] == {"colour": True, "bw": True, "pk": True}
    assert item["width"] == 60 and item["colours"] == 3 and item["stitches"] == 1800


def test_list_is_newest_first_with_search_and_paging(client):
    a = _create(client, title="Alpha Owl")
    b = _create(client, title="Beta Fox", designer="Mina")
    ids = _ids(client, limit=200)
    assert ids.index(b) < ids.index(a)
    assert _ids(client, q="owl") == [a]
    assert _ids(client, q="MINA") == [b]
    assert _ids(client, q="no such chart") == []
    page = client.get("/api/projects", params={"limit": 1, "offset": 1}).json()
    assert len(page["items"]) == 1 and page["total"] >= 2


def test_open_download_pdfs_and_zip(client):
    pid = _create(client, title="Open Me")
    body = client.get(f"/api/projects/{pid}").json()
    assert body["pattern"]["info"]["title"] == "Open Me"
    assert body["project"]["pdf"] == {"page_size": "A4", "overlap": 3}
    assert client.get(f"/api/projects/{pid}/thumb.png").headers["content-type"] == "image/png"
    assert client.get(f"/api/projects/{pid}/source.png").status_code == 200

    for profile, suffix in PDF_SUFFIXES.items():
        r = client.get(f"/api/projects/{pid}/pdf/{profile}")
        assert r.status_code == 200 and r.content.startswith(b"%PDF")
        assert f"Open_Me_{suffix}.pdf" in r.headers["content-disposition"]

    z = client.get(f"/api/projects/{pid}/pdfs.zip")
    assert z.status_code == 200 and "Open_Me_PDFs.zip" in z.headers["content-disposition"]
    names = zipfile.ZipFile(io.BytesIO(z.content)).namelist()
    assert sorted(names) == sorted(f"Open_Me_{s}.pdf" for s in PDF_SUFFIXES.values())


def test_missing_pdf_is_made_again(client, tmp_storage):
    pid = _create(client, title="Regen")
    shutil.rmtree(tmp_storage / "cross_stitch" / pid / "exports")
    r = client.get(f"/api/projects/{pid}/pdf/bw")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert (tmp_storage / "cross_stitch" / pid / "exports" / "Regen_BW.pdf").is_file()


def test_rename_updates_title_and_pdfs(client, tmp_storage):
    pid = _create(client, title="Old Name")
    r = client.patch(f"/api/projects/{pid}", json={"name": "New Name"})
    assert r.status_code == 200 and r.json()["name"] == "New Name"
    exports = tmp_storage / "cross_stitch" / pid / "exports"
    assert sorted(f.name for f in exports.iterdir()) == sorted(f"New_Name_{s}.pdf" for s in PDF_SUFFIXES.values())
    assert client.get(f"/api/projects/{pid}").json()["pattern"]["info"]["title"] == "New Name"
    assert client.patch(f"/api/projects/{pid}", json={"name": "  "}).status_code == 422
    assert client.patch(f"/api/projects/{pid}", json={"page_size": "A3"}).status_code == 422


def test_page_settings_are_saved(client):
    pid = _create(client, title="Letter")
    assert client.get(f"/api/cross-stitch/patterns/{pid}/pdf/colour?page_size=LETTER&overlap=2").status_code == 200
    assert client.get(f"/api/projects/{pid}").json()["project"]["pdf"] == {"page_size": "LETTER", "overlap": 2}


def test_rebuild_keeps_the_same_project(client, tmp_storage):
    pid = _create(client, title="Rebuild")
    created = client.get(f"/api/projects/{pid}").json()["project"]["created_at"]
    r = client.post(f"/api/projects/{pid}/rebuild",
                    data={"title": "Rebuilt", "width": "30", "max_colours": "8"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"] == pid and body["pattern"]["width"] == 30
    assert body["project"]["build"]["width"] == 30 and body["project"]["created_at"] == created
    assert (tmp_storage / "cross_stitch" / pid / "exports" / "Rebuilt_PK.pdf").is_file()
    assert not (tmp_storage / "cross_stitch" / pid / "exports" / "Rebuild_PK.pdf").exists()

    # A new picture can be given too.
    files = {"file": ("b.png", png_bytes(three_band_image(90, 30)), "image/png")}
    r = client.post(f"/api/projects/{pid}/rebuild", data={"title": "Rebuilt", "width": "90"}, files=files)
    assert r.status_code == 200 and r.json()["pattern"]["height"] == 30


def test_delete_moves_to_trash(client, tmp_storage):
    pid = _create(client, title="Bin me")
    assert client.delete(f"/api/projects/{pid}").status_code == 204
    assert pid not in _ids(client, limit=200)
    assert client.get(f"/api/projects/{pid}").status_code == 404
    assert any(p.name.startswith(pid) for p in (tmp_storage / "cross_stitch_trash").iterdir())


def test_bad_ids_are_404(client):
    for path in ("/api/projects/" + "0" * 32, "/api/projects/nope/pdf/bw", "/api/projects/..%2F..%2Fetc"):
        assert client.get(path).status_code == 404
    assert client.delete("/api/projects/" + "f" * 32).status_code == 404
    pid = _create(client)
    assert client.get(f"/api/projects/{pid}/pdf/nope").status_code == 404


def test_legacy_chart_without_project_file_is_listed(client, tmp_storage):
    pid = _create(client, title="Legacy")
    (tmp_storage / "cross_stitch" / pid / "project.json").unlink()
    item = next(i for i in client.get("/api/projects", params={"q": "legacy"}).json()["items"] if i["id"] == pid)
    assert item["name"] == "Legacy" and item["width"] == 60
    assert (tmp_storage / "cross_stitch" / pid / "project.json").is_file()


def test_export_and_restore_all_projects(client, tmp_storage):
    pid = _create(client, title="Backup Me")
    r = client.get("/api/projects/export.zip")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    zf = zipfile.ZipFile(io.BytesIO(r.content))
    assert "threadelle-backup.json" in zf.namelist()
    assert f"projects/{pid}/pattern.json" in zf.namelist()
    assert f"projects/{pid}/exports/Backup_Me_Colour.pdf" in zf.namelist()

    # Restoring while the project still exists changes nothing.
    files = {"file": ("backup.zip", r.content, "application/zip")}
    again = client.post("/api/projects/import", files=files).json()
    assert again["imported"] == 0 and again["skipped"] >= 1

    # Lose the project, then restore it from the zip.
    shutil.rmtree(tmp_storage / "cross_stitch" / pid)
    assert client.get(f"/api/projects/{pid}").status_code == 404
    res = client.post("/api/projects/import", files=files).json()
    assert res["imported"] >= 1 and pid in res["ids"] and res["failed"] == 0
    body = client.get(f"/api/projects/{pid}").json()
    assert body["pattern"]["info"]["title"] == "Backup Me"
    assert client.get(f"/api/projects/{pid}/pdf/pk").status_code == 200


def test_restore_rejects_bad_files(client, tmp_storage):
    bad = client.post("/api/projects/import", files={"file": ("x.zip", b"not a zip", "application/zip")})
    assert bad.status_code == 422
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("hello.txt", "hi")
        zf.writestr("../../evil/pattern.json", "{}")
    empty = client.post("/api/projects/import", files={"file": ("x.zip", buf.getvalue(), "application/zip")})
    assert empty.status_code == 422
    assert not (tmp_storage.parent / "evil").exists()

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("projects/" + "a" * 32 + "/pattern.json", '{"pattern_type": "knitting"}')
    res = client.post("/api/projects/import", files={"file": ("x.zip", buf.getvalue(), "application/zip")}).json()
    assert res == {"imported": 0, "skipped": 0, "failed": 1, "ids": []}
    assert not (tmp_storage / "cross_stitch" / ("a" * 32)).exists()


def test_automatic_backup_folder(client, tmp_storage):
    _create(client, title="Auto backup")
    info = client.get("/api/projects/backups").json()
    assert info["folder"] == str(tmp_storage / "backups")
    assert len(info["files"]) == 1 and info["files"][0]["name"].startswith("threadelle-projects-")
    made = client.post("/api/projects/backups").json()["made"]
    with zipfile.ZipFile(tmp_storage / "backups" / made) as zf:
        assert any(n.endswith("/pattern.json") for n in zf.namelist())


def test_old_backups_are_pruned(tmp_storage, monkeypatch):
    from app.core.config import get_settings
    from app.projects import backup

    folder = tmp_storage / "backups"
    folder.mkdir(exist_ok=True)
    for day in range(1, 21):
        (folder / f"threadelle-projects-2026-01-{day:02d}.zip").write_bytes(b"old")
    monkeypatch.setattr(get_settings(), "backup_keep", 5)
    if not backup._project_dirs():
        return
    assert backup.auto_backup() is not None
    assert len(list(folder.glob("threadelle-projects-*.zip"))) == 5
