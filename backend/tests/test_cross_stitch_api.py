from cs_helpers import png_bytes, three_band_image


def _create(client, **form):
    data = {"title": "API test", "width": "60", "max_colours": "8", **form}
    files = {"file": ("bands.png", png_bytes(three_band_image()), "image/png")}
    return client.post("/api/cross-stitch/patterns", data=data, files=files)


def test_options(client):
    r = client.get("/api/cross-stitch/options")
    assert r.status_code == 200
    assert {p["key"] for p in r.json()["profiles"]} == {"colour", "bw", "pk"}


def test_create_get_and_export(client, tmp_storage):
    r = _create(client)
    assert r.status_code == 201, r.text
    body = r.json()
    pid = body["id"]
    assert body["summary"]["stitches"] == 1800
    assert {p["code"] for p in body["pattern"]["palette"]} == {"310", "321", "White"}
    assert all(c["ok"] for c in body["checks"])
    assert (tmp_storage / "cross_stitch" / pid / "pattern.json").is_file()

    assert client.get(f"/api/cross-stitch/patterns/{pid}").json()["pattern"]["grid"] == body["pattern"]["grid"]
    img = client.get(f"/api/cross-stitch/patterns/{pid}/preview.png")
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"

    for profile, suffix in (("colour", "Colour"), ("bw", "BW"), ("pk", "PK")):
        pdf = client.get(f"/api/cross-stitch/patterns/{pid}/pdf/{profile}")
        assert pdf.status_code == 200
        assert pdf.content.startswith(b"%PDF")
        assert f'API_test_{suffix}.pdf' in pdf.headers["content-disposition"]
        assert (tmp_storage / "cross_stitch" / pid / "exports" / f"API_test_{suffix}.pdf").is_file()


def test_bad_requests(client):
    r = client.post("/api/cross-stitch/patterns", data={"width": "60"},
                    files={"file": ("x.png", b"garbage", "image/png")})
    assert r.status_code == 422
    assert _create(client, width="5").status_code == 422
    assert client.get("/api/cross-stitch/patterns/../../etc").status_code == 404
    assert client.get("/api/cross-stitch/patterns/" + "0" * 32).status_code == 404
    pid = _create(client).json()["id"]
    assert client.get(f"/api/cross-stitch/patterns/{pid}/pdf/nope").status_code == 404
    assert client.get(f"/api/cross-stitch/patterns/{pid}/pdf/bw?overlap=9").status_code == 422
