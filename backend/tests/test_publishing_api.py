"""Shop settings, per-project PDF extras (guide / license / watermark) and the pre-export checklist."""

import io
import json
import zipfile

import pymupdf
from test_projects_api import _create

ITEMS = ("title", "shop", "license", "watermark", "copyright", "guide", "colours")


def _text(pdf: bytes) -> str:
    return " ".join(" ".join(p.get_text().split()) for p in pymupdf.open(stream=pdf, filetype="pdf"))


def _meta(tmp_storage, pid):
    return json.loads((tmp_storage / "cross_stitch" / pid / "project.json").read_text(encoding="utf-8"))


def test_new_project_has_default_extras_and_open_checklist(client):
    pid = _create(client, title="Defaults")
    proj = client.get(f"/api/projects/{pid}").json()["project"]
    assert proj["export"] == {"guide": True, "license": True, "watermark": False}
    assert proj["checklist"]["status"] == "open"
    assert set(proj["checklist"]["items"]) == set(ITEMS) and not any(proj["checklist"]["items"].values())
    pdf = client.get(f"/api/projects/{pid}/pdf/colour").content
    text = _text(pdf)
    assert "Step-by-step guide" in text and "Terms of use" in text and "FREE SAMPLE" not in text


def test_watermark_choice_makes_sample_pdfs(client, tmp_storage):
    pid = _create(client, title="Sample Me")
    r = client.patch(f"/api/projects/{pid}", json={"export": {"watermark": True}})
    assert r.status_code == 200 and r.json()["export"]["watermark"] is True
    exports = tmp_storage / "cross_stitch" / pid / "exports"
    assert sorted(f.name for f in exports.iterdir()) == [
        "Sample_Me_BW_SAMPLE.pdf", "Sample_Me_Colour_SAMPLE.pdf", "Sample_Me_PK_SAMPLE.pdf"]
    d = client.get(f"/api/projects/{pid}/pdf/bw")
    assert "Sample_Me_BW_SAMPLE.pdf" in d.headers["content-disposition"]
    assert "FREE SAMPLE" in _text(d.content)

    client.patch(f"/api/projects/{pid}", json={"export": {"watermark": False, "guide": False}})
    text = _text(client.get(f"/api/projects/{pid}/pdf/colour").content)
    assert "FREE SAMPLE" not in text and "Step-by-step guide" not in text and "Terms of use" in text


def test_checklist_confirm_needs_every_item(client, tmp_storage):
    pid = _create(client, title="Checklist")
    r = client.patch(f"/api/projects/{pid}", json={"checklist": {"items": {"title": True}, "status": "confirmed"}})
    assert r.status_code == 422 and "missing" in r.json()["detail"]
    assert _meta(tmp_storage, pid).get("checklist", {}).get("status", "open") == "open"

    all_ticked = {k: True for k in ITEMS}
    r = client.patch(f"/api/projects/{pid}", json={"checklist": {"items": all_ticked, "status": "confirmed"}})
    assert r.status_code == 200 and r.json()["checklist"]["status"] == "confirmed"
    assert _meta(tmp_storage, pid)["checklist"]["status"] == "confirmed"  # saved with the project

    # Unticking reopens it; skipping is always allowed.
    r = client.patch(f"/api/projects/{pid}", json={"checklist": {"items": {"colours": False}}})
    assert r.json()["checklist"]["status"] == "open"
    r = client.patch(f"/api/projects/{pid}", json={"checklist": {"status": "skipped"}})
    assert r.json()["checklist"]["status"] == "skipped"

    assert client.patch(f"/api/projects/{pid}", json={"checklist": {"items": {"nope": True}}}).status_code == 422


def test_checklist_does_not_rebuild_pdfs(client, tmp_storage):
    pid = _create(client, title="Keep PDFs")
    rev = _meta(tmp_storage, pid)["revision"]
    client.patch(f"/api/projects/{pid}", json={"checklist": {"items": {"title": True}}})
    assert _meta(tmp_storage, pid)["revision"] == rev


def test_rebuilt_chart_reopens_a_confirmed_checklist(client):
    pid = _create(client, title="Rebuild")
    client.patch(f"/api/projects/{pid}",
                 json={"checklist": {"items": {k: True for k in ITEMS}, "status": "confirmed"}})
    r = client.post(f"/api/projects/{pid}/rebuild", data={"title": "Rebuild", "width": "40", "max_colours": "6"})
    assert r.status_code == 200, r.text
    cl = r.json()["project"]["checklist"]
    assert cl["status"] == "open" and cl["items"]["colours"] is False and cl["items"]["title"] is True


def test_shop_settings_change_every_pdf(client, tmp_storage):
    pid = _create(client, title="Shop Test")
    s = client.get("/api/settings/publishing").json()
    assert s["shop_name"] and "{shop}" in s["defaults"]["license_text"]

    r = client.put("/api/settings/publishing", json={
        "shop_name": "Fern & Floss", "license_text": "Only for you.\n• Never resell {shop} charts.",
        "connect_text": "Say hi to {shop}!", "watermark_text": "PREVIEW · {shop}"})
    assert r.status_code == 200 and r.json()["changed"] and r.json()["projects_updated"] >= 1
    assert json.loads((tmp_storage / "settings.json").read_text(encoding="utf-8"))["shop_name"] == "Fern & Floss"

    text = _text(client.get(f"/api/projects/{pid}/pdf/colour").content)
    assert "Never resell Fern & Floss charts." in text and "Say hi to Fern & Floss!" in text
    client.patch(f"/api/projects/{pid}", json={"export": {"watermark": True}})
    assert "PREVIEW · Fern & Floss" in _text(client.get(f"/api/projects/{pid}/pdf/pk").content)

    # same values again: nothing to rebuild; empty text means "back to the default"
    again = client.put("/api/settings/publishing", json={"shop_name": "Fern & Floss"}).json()
    assert again["changed"] is False
    back = client.put("/api/settings/publishing", json={
        "shop_name": "", "license_text": "", "connect_text": "", "watermark_text": ""}).json()
    assert back["shop_name"] == back["defaults"]["shop_name"]


def test_backup_carries_shop_settings(client, tmp_storage):
    _create(client, title="Backup Settings")
    client.put("/api/settings/publishing", json={"shop_name": "Backup Shop"})
    z = zipfile.ZipFile(io.BytesIO(client.get("/api/projects/export.zip").content))
    assert json.loads(z.read("settings.json"))["shop_name"] == "Backup Shop"
    client.put("/api/settings/publishing", json={"shop_name": ""})
