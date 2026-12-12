"""Tesseract languages: loaded at run time (DOCS_OCR_LANGS, tessdata.py) and chosen per document (reading.languages)."""
import io
import struct
from pathlib import Path

import httpx
import pytest

from test_core import API


def _traineddata(size: int = 64) -> bytes:
    body = b"\0" * size
    return struct.pack("<i", 2) + struct.pack("<qq", 20, -1) + body


@pytest.fixture()
def langs(tmp_path, monkeypatch):
    """A downloaded folder with deu, eng, osd, fra and jpn; the image's own folder with deu, eng, osd."""
    from app import tessdata
    fetched, builtin = tmp_path / "tessdata", tmp_path / "usr"
    for d, names in ((fetched, ("deu", "eng", "osd", "fra", "jpn")), (builtin, ("deu", "eng", "osd"))):
        d.mkdir()
        for n in names:
            (d / f"{n}.traineddata").write_bytes(_traineddata())
    monkeypatch.setenv("DOCS_TESSDATA_DIR", str(fetched))
    monkeypatch.setattr(tessdata, "builtin_dir", lambda: builtin)
    return fetched, builtin


GERMAN = "Sehr geehrte Damen und Herren, die Rechnung für den Monat ist nicht bezahlt. Bitte überweisen Sie den Betrag auf das Konto."
FRENCH = "Madame, Monsieur, nous vous remercions pour votre commande. Le montant est à payer dans les trente jours sur le compte."
ENGLISH = "Dear customer, thank you for your order. The amount is due within thirty days, please pay to the account from this letter."


def test_detect_the_language_of_a_text():
    from app.reading import detect
    assert detect(GERMAN) == "deu" and detect(FRENCH) == "fra" and detect(ENGLISH) == "eng"
    assert detect("Estimado cliente, le agradecemos su pedido. El importe se paga en treinta días por la cuenta de la empresa.") == "spa"
    assert detect("Gentile cliente, la ringraziamo per il suo ordine. Il pagamento della fattura è dovuto entro trenta giorni per il conto.") == "ita"
    assert detect("ご注文ありがとうございます。請求書をお送りします。") == "jpn"
    assert detect("感谢您的订购。请在三十天内支付发票金额到我们的银行账户。") == "chi_sim"
    assert detect("Rechnung 4711") is None and detect("") is None


def test_languages_follow_document_reader_and_what_is_installed(langs, monkeypatch):
    from app import reading
    from app.config import settings
    monkeypatch.setattr(settings, "ocr_languages", "")
    assert reading.languages("fr") == ["fra", "eng", "deu"]
    assert reading.languages("ja") == ["jpn", "eng", "deu"]
    assert reading.languages("es") == ["eng", "deu"]  # Spanish is not installed
    assert reading.languages("de") == ["deu", "eng"]
    assert reading.languages("en", sample=FRENCH) == ["fra", "eng", "deu"]  # the text layer says French
    assert reading.languages("eng; rm -rf /") == ["eng", "deu"]  # only language names
    monkeypatch.setattr(settings, "ocr_languages", "deu+fra")
    assert reading.languages("ja", sample=ENGLISH) == ["deu", "fra"]  # fixed by DOCS_OCR_LANGUAGES


def test_one_folder_per_tesseract_call(langs):
    from app import reading
    fetched, builtin = langs
    assert reading._tess_args(["fra", "eng", "deu"]) == ["-l", "fra+eng+deu", "--tessdata-dir", str(fetched)]
    (fetched / "fra.traineddata").unlink()
    for n in ("deu", "eng"):
        (fetched / f"{n}.traineddata").unlink()
    # nothing copied yet: the built-in folder with the languages it has
    assert reading._tess_args(["deu", "eng"]) == ["-l", "deu+eng", "--tessdata-dir", str(builtin)]
    assert sorted(reading.installed()) == ["deu", "eng", "jpn", "osd"]


def test_a_page_in_another_language_is_read_again_with_it(langs, monkeypatch):
    from app import reading
    from app.config import settings
    monkeypatch.setattr(settings, "ocr_languages", "")
    monkeypatch.setattr(reading, "engine", lambda: "tesseract")
    calls = []

    def fake(image, langs=None):
        calls.append(list(langs or []))
        return FRENCH if langs and langs[0] == "fra" else FRENCH.replace("é", "e")

    monkeypatch.setattr(reading, "recognize_tesseract", fake)
    ls = reading._Langs("de")
    assert ls.read(b"png") == FRENCH and calls == [["deu", "eng"], ["fra", "deu", "eng"]]
    ls.read(b"page 2")
    assert calls[-1] == ["fra", "deu", "eng"] and len(calls) == 3  # settled: no second pass for the next pages


def test_upload_uses_the_readers_language_and_status_shows_languages(client, langs, monkeypatch):
    from PIL import Image
    from app import reading
    from app.config import settings
    monkeypatch.setattr(settings, "ocr_languages", "")
    monkeypatch.setattr(reading, "engine", lambda: "tesseract")
    seen = []
    monkeypatch.setattr(reading, "recognize_tesseract", lambda image, langs=None: seen.append(langs) or FRENCH)
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "white").save(buf, format="PNG")
    r = client.post(f"{API}/documents/upload", files={"files": ("lettre.png", buf.getvalue(), "image/png")}, headers={"Accept-Language": "fr-FR,fr;q=0.9"})
    assert r.status_code == 200, r.text
    assert seen[-1][0] == "fra"
    # a background job (no reader): the installation's country
    from app import db, region
    with db.SessionLocal() as s:
        s.add(region.m.Setting(key=region.KEY, value={"country": "JP"}))
        s.commit()
        assert reading.hint_for(s) == "jpn"
    monkeypatch.setenv("DOCS_OCR_LANGS", "fra jpn spa")
    monkeypatch.setattr("shutil.which", lambda name: f"/usr/bin/{name}")
    info = client.get(f"{API}/info").json()["ocr"]
    assert info["ocr_languages"] == ["deu", "eng", "fra", "jpn"] and info["ocr_languages_missing"] == ["spa"]


# --- tessdata-fetch ------------------------------------------------------------------------------------------------

def _server(files: dict[str, bytes], log: list[str]):
    def handler(req: httpx.Request) -> httpx.Response:
        log.append(str(req.url))
        name = req.url.path.rsplit("/", 1)[-1]
        return httpx.Response(200, content=files[name]) if name in files else httpx.Response(404)
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_fetch_downloads_checks_and_skips(tmp_path):
    from app import tessdata
    builtin = tmp_path / "usr"
    builtin.mkdir()
    for n in ("deu", "eng", "osd"):
        (builtin / f"{n}.traineddata").write_bytes(_traineddata(10))
    dest = tmp_path / "tessdata"
    log: list[str] = []
    files = {"abc.traineddata": _traineddata(), "fra.traineddata": _traineddata(), "bad.traineddata": b"<html>nope</html>"}
    out = tessdata.fetch(["abc", "fra", "bad", "zzz"], dest, client=_server(files, log), builtin=builtin)
    assert out["copied"] == ["deu", "eng", "osd"] and out["fetched"] == ["abc"]
    assert "checksum" in out["failed"]["fra"]  # pinned: tessdata_fast 4.1.0 checksum and size
    assert "traineddata" in out["failed"]["bad"] and "404" in out["failed"]["zzz"]
    assert log[0] == f"{tessdata.DEFAULT_URL}/abc.traineddata"
    assert sorted(p.name for p in dest.iterdir()) == ["abc.traineddata", "deu.traineddata", "eng.traineddata", "osd.traineddata"]
    log.clear()
    again = tessdata.fetch(["abc"], dest, client=_server(files, log), builtin=builtin)
    assert again["present"] == ["abc"] and again["copied"] == [] and log == []  # nothing loaded twice
    with pytest.raises(ValueError):
        tessdata.fetch(["abc"], dest, base_url="http://mirror.example/tessdata", client=_server(files, log), builtin=builtin)


def test_fetch_checks_pinned_files_and_size_limit(tmp_path, monkeypatch):
    import hashlib
    from app import tessdata
    data = _traineddata(100)
    monkeypatch.setitem(tessdata.PINNED, "fra", (hashlib.sha256(data).hexdigest(), len(data)))
    dest = tmp_path / "t"
    log: list[str] = []
    assert tessdata.fetch(["fra"], dest, client=_server({"fra.traineddata": data}, log), builtin=tmp_path)["fetched"] == ["fra"]
    (dest / "fra.traineddata").write_bytes(b"changed")  # a damaged file is loaded again
    assert tessdata.fetch(["fra"], dest, client=_server({"fra.traineddata": data}, log), builtin=tmp_path)["fetched"] == ["fra"]
    monkeypatch.setattr(tessdata, "MAX_BYTES", 50)
    monkeypatch.delitem(tessdata.PINNED, "fra")
    (dest / "fra.traineddata").unlink()
    assert "too large" in tessdata.fetch(["fra"], dest, client=_server({"fra.traineddata": data}, log), builtin=tmp_path)["failed"]["fra"]


def test_fetch_command_reads_the_environment(tmp_path, monkeypatch, capsys):
    from app import tessdata
    monkeypatch.setenv("DOCS_OCR_LANGS", "fra, chi_sim +JPN ../etc/passwd")
    assert tessdata.requested() == ["fra", "chi_sim", "jpn"] and tessdata.invalid() == ["../etc/passwd"]
    monkeypatch.setenv("DOCS_TESSDATA_DIR", str(tmp_path / "t"))
    got = {}

    def fake(langs, dest, base_url=tessdata.DEFAULT_URL, client=None, builtin=None, pinned_only=False, progress=None):
        got.update(langs=langs, dest=dest, url=base_url)
        return {"copied": [], "present": [], "fetched": langs, "failed": {"jpn": "HTTP 404"}}

    monkeypatch.setattr(tessdata, "fetch", fake)
    assert tessdata.main(["fetch"]) == 0  # a failed language does not stop Docs from starting
    assert got == {"langs": ["fra", "chi_sim", "jpn"], "dest": Path(tmp_path / "t"), "url": tessdata.DEFAULT_URL}
    out = capsys.readouterr().out
    assert "'../etc/passwd' is not a Tesseract language name" in out and "jpn not loaded: HTTP 404" in out
    assert tessdata.main([]) == 2


def test_plausible_header():
    from app import tessdata
    assert tessdata.plausible(_traineddata())
    assert not tessdata.plausible(b"<html></html>") and not tessdata.plausible(struct.pack("<i", 2) + struct.pack("<qq", -1, -1))


# --- commands: Settings › Administration › Text recognition languages (and the desktop app) ---------------------------

def _wait():
    from app import tessdata
    if tessdata._thread is not None:
        tessdata._thread.join(10)


def test_install_and_remove_languages_as_a_job(client, langs, monkeypatch):
    import hashlib
    from app import tessdata
    fetched, _ = langs
    good = _traineddata(300)
    monkeypatch.setitem(tessdata.PINNED, "ita", (hashlib.sha256(good).hexdigest(), len(good)))
    monkeypatch.setitem(tessdata.PINNED, "spa", ("0" * 64, len(good)))  # the server sends something else
    log: list[str] = []
    monkeypatch.setattr(tessdata, "TRANSPORT", _server({"ita.traineddata": good, "spa.traineddata": good}, log)._transport)
    monkeypatch.setattr(tessdata, "_job", {"state": "idle"})
    r = client.get(f"{API}/ocr/languages").json()
    assert r["builtin"] == ["deu", "eng", "osd"] and r["writable"] and r["job"]["state"] == "idle"
    assert {x["lang"] for x in r["installed"]} == {"deu", "eng", "osd", "fra", "jpn"}
    ita = next(x for x in r["available"] if x["lang"] == "ita")
    assert ita["size"] == len(good) and not ita["installed"]
    r = client.post(f"{API}/ocr/languages", json={"langs": ["ita"]})
    assert r.status_code == 200 and r.json()["job"]["state"] in ("running", "done")
    _wait()
    r = client.get(f"{API}/ocr/languages").json()
    assert r["job"]["state"] == "done" and r["job"]["fetched"] == ["ita"] and r["job"]["done_bytes"] == len(good)
    assert (fetched / "ita.traineddata").read_bytes() == good and next(x for x in r["available"] if x["lang"] == "ita")["installed"]
    # checksum mismatch: nothing written, the job says why
    client.post(f"{API}/ocr/languages", json={"langs": ["spa"]})
    _wait()
    job = client.get(f"{API}/ocr/languages").json()["job"]
    assert job["state"] == "failed" and "checksum" in job["failed"]["spa"] and not (fetched / "spa.traineddata").exists()
    # only checked languages, only names, never the built-in ones
    assert client.post(f"{API}/ocr/languages", json={"langs": ["abc"]}).json()["code"] == "unknown_language"
    assert client.post(f"{API}/ocr/languages", json={"langs": ["../x"]}).json()["code"] == "bad_language"
    assert client.post(f"{API}/ocr/languages/remove", json={"langs": ["eng"]}).json()["code"] == "builtin_language"
    r = client.post(f"{API}/ocr/languages/remove", json={"langs": ["ita", "fra"]}).json()
    assert {x["lang"] for x in r["installed"]} == {"deu", "eng", "osd", "jpn"}


def test_installing_needs_a_writable_folder(client, tmp_path, monkeypatch):
    from app import tessdata
    monkeypatch.setattr(tessdata, "_job", {"state": "idle"})
    monkeypatch.setattr(tessdata, "_writable", lambda d: False)
    r = client.post(f"{API}/ocr/languages", json={"langs": ["fra"]})
    assert r.status_code == 409 and r.json()["code"] == "tessdata_read_only"


def test_second_person_and_agents_must_not_change_languages(client, people, langs):
    from test_security import _agent_token, login
    login(client, "anna")
    for method, path, body in (("GET", "/ocr/languages", None), ("POST", "/ocr/languages", {"langs": ["fra"]}),
                               ("POST", "/ocr/languages/remove", {"langs": ["fra"]})):
        r = client.request(method, f"{API}{path}", json=body)
        assert r.status_code == 403 and r.json()["code"] == "admin_required", path
    agent = _agent_token(people["me"])
    client.cookies.clear()
    r = client.post(f"{API}/ocr/languages/remove", json={"langs": ["fra"]}, headers=agent)
    assert r.status_code == 403 and r.json()["code"] == "people_only"
    assert (langs[0] / "fra.traineddata").exists()


def test_unchecked_languages_only_from_an_own_mirror(tmp_path, monkeypatch, capsys):
    from app import tessdata
    monkeypatch.setenv("DOCS_TESSDATA_DIR", str(tmp_path / "t"))
    monkeypatch.setenv("DOCS_OCR_LANGS", "fra abc")
    seen = {}
    real = tessdata.fetch

    def spy(langs, dest, base_url=tessdata.DEFAULT_URL, client=None, builtin=None, pinned_only=False, progress=None):
        seen["pinned_only"], seen["url"] = pinned_only, base_url
        log: list[str] = []
        files = {"fra.traineddata": b"x", "abc.traineddata": _traineddata()}
        return real(langs, dest, base_url, client=_server(files, log), builtin=tmp_path, pinned_only=pinned_only)

    monkeypatch.setattr(tessdata, "fetch", spy)
    monkeypatch.delenv("DOCS_TESSDATA_URL", raising=False)
    assert tessdata.main(["fetch"]) == 0
    out = capsys.readouterr().out
    assert seen == {"pinned_only": True, "url": tessdata.DEFAULT_URL}
    assert "abc not loaded: not in the list of checked languages" in out and not (tmp_path / "t" / "abc.traineddata").exists()
    monkeypatch.setenv("DOCS_TESSDATA_URL", "https://mirror.example.org/tessdata_fast/4.1.0")
    assert tessdata.main(["fetch", "abc"]) == 0
    assert seen == {"pinned_only": False, "url": "https://mirror.example.org/tessdata_fast/4.1.0"}
    assert (tmp_path / "t" / "abc.traineddata").exists()
