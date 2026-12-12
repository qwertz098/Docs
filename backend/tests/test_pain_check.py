"""pain.001: every generated file is checked (built-in structure check, optional official XSDs) before it is offered."""
import os
from datetime import date
from pathlib import Path

import pytest

from test_core import API
from test_security import login, two  # noqa: F401  (fixture)

OWN = "DE89370400440532013000"
ITEMS = [{"name": "Müller & Söhne", "iban": "DE75512108001245126199", "amount": 10.5, "purpose": "Kaution", "end_to_end": "DOCS-a-1"},
         {"name": "Stadtwerke Hannover AG", "iban": "DE02120300000000202051", "amount": 88.2, "purpose": "", "bic": "BYLADEM1001",
          "end_to_end": "DOCS-b-2"}]


class Acc:
    holder = "Kristian Muster"
    name = "Giro"
    iban = OWN
    bic: str | None = None


def _variants():
    for version in ("09", "03"):
        for batch in (True, False):
            for instant in (False, True):
                for bic in (None, "COBADEFFXXX"):
                    yield version, batch, instant, bic


def _make(version="09", batch=True, instant=False, bic=None, items=ITEMS):
    from app import banking
    a = Acc()
    a.bic = bic
    return banking.pain001(a, [dict(i) for i in items], date(2026, 12, 14), version, batch, instant)[0]  # type: ignore[arg-type]


@pytest.mark.parametrize("version,batch,instant,bic", list(_variants()))
def test_every_variant_passes_the_structure_check(version, batch, instant, bic):
    from app import pain_check
    xml = _make(version, batch, instant, bic)
    assert pain_check.structure(xml, version, instant) == []
    assert ("<BtchBookg>true</BtchBookg>" in xml) == batch and ("<Cd>INST</Cd>" in xml) == instant
    # without a purpose there is no empty Ustrd (min. length 1 in every schema)
    assert "<Ustrd />" not in xml and "<Ustrd></Ustrd>" not in xml


def test_the_structure_check_refuses_what_the_schemas_refuse():
    from app import pain_check
    good = _make()

    def bad(old, new, version="09"):
        x = good if version == "09" else _make("03")
        assert old in x, old
        return pain_check.structure(x.replace(old, new, 1), version)

    assert any("IBAN" in e for e in bad("<IBAN>DE75512108001245126199</IBAN>", "<IBAN>de75 5121</IBAN>"))
    assert any("CtrlSum" in e for e in bad("<CtrlSum>98.70</CtrlSum>", "<CtrlSum>98.71</CtrlSum>"))
    assert any("euro" in e for e in bad('Ccy="EUR"', 'Ccy="CHF"'))
    assert any("SEPA character set" in e for e in bad("<Ustrd>Kaution</Ustrd>", "<Ustrd>Kaution €</Ustrd>"))
    assert any("length" in e for e in bad("<Ustrd>Kaution</Ustrd>", "<Ustrd></Ustrd>"))
    assert any("length" in e for e in bad("<Nm>Stadtwerke Hannover AG</Nm>", "<Nm>" + "x" * 71 + "</Nm>"))
    assert any("not expected" in e for e in bad("<ChrgBr>SLEV</ChrgBr>", "<ChrgBr>SLEV</ChrgBr><Foo>1</Foo>"))
    assert any("SLEV" in e for e in bad("<ChrgBr>SLEV</ChrgBr>", "<ChrgBr>SHAR</ChrgBr>"))
    assert any("BIC" in e for e in bad("<BICFI>BYLADEM1001</BICFI>", "<BICFI>BYLA</BICFI>"))
    assert any("BICFI" in e for e in bad("<BIC>BYLADEM1001</BIC>", "<BICFI>BYLADEM1001</BICFI>", "03"))  # 03 says BIC
    assert any("ISO date" in e for e in bad("<Dt>2026-12-14</Dt>", "<Dt>14.12.2026</Dt>"))
    assert any("missing" in e or "out of order" in e for e in bad("<PmtMtd>TRF</PmtMtd>", ""))
    assert pain_check.structure(good, "03") != []  # wrong namespace for the version
    assert pain_check.structure(b"<!DOCTYPE x [<!ENTITY a 'b'>]><Document/>", "09") == ["a DTD is not allowed"]
    assert any("instant" in e for e in pain_check.structure(good, "09", instant=True))


XSD = """<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns="urn:iso:std:iso:20022:tech:xsd:pain.001.001.09" xmlns:xs="http://www.w3.org/2001/XMLSchema"
           targetNamespace="urn:iso:std:iso:20022:tech:xsd:pain.001.001.09" elementFormDefault="qualified">
  <xs:element name="Document"><xs:complexType><xs:sequence>
    <xs:element name="CstmrCdtTrfInitn"><xs:complexType><xs:sequence>
      <xs:any processContents="skip" minOccurs="0" maxOccurs="unbounded"/>
    </xs:sequence></xs:complexType></xs:element>
  </xs:sequence></xs:complexType></xs:element>
</xs:schema>"""
STRICT = XSD.replace('<xs:any processContents="skip" minOccurs="0" maxOccurs="unbounded"/>', '<xs:element name="Nothing" type="xs:string"/>')


def test_official_schemas_in_the_xsd_folder_are_used(client, monkeypatch, tmp_path):
    """The official XSDs are not shipped (licence); an administrator's copies in DOCS_PAIN_XSD_DIR are applied – here
    stand-ins written for the test: one that accepts, then a strict one that refuses (the file is then not offered)."""
    from app import pain_check
    d = tmp_path / "xsd"
    d.mkdir()
    monkeypatch.setenv("DOCS_PAIN_XSD_DIR", str(d))
    acc = client.post(f"{API}/accounts", json={"name": "Giro", "iban": OWN, "holder": "Kristian Muster"}).json()
    body = {"account_id": acc["id"], "execution_date": "2026-12-14", "items": [{k: v for k, v in ITEMS[0].items() if k != "end_to_end"}]}
    t = client.post(f"{API}/transfers", json=body).json()
    assert t["checked_with"] == ["structure"]
    (d / "pain.001.001.09.xsd").write_text(XSD)
    (d / "pain.001.001.03.xsd").write_text(XSD.replace("001.001.09", "001.001.03"))  # other version: not applied
    (d / "EPC122-16_SCTinst_pain.001.001.09.xsd").write_text(STRICT)  # instant only
    t = client.post(f"{API}/transfers", json=body).json()
    assert t["checked_with"] == ["structure", "pain.001.001.09.xsd"]
    assert client.get(f"{API}/transfers/{t['id']}/file").status_code == 200
    r = client.post(f"{API}/transfers", json={**body, "instant": True})
    assert r.status_code == 422 and r.json()["code"] == "pain_invalid" and "EPC122" in r.json()["detail"]
    (d / "pain.001.001.09.xsd").write_text(STRICT)
    r = client.post(f"{API}/transfers", json=body, headers={"Accept-Language": "de"})
    assert r.status_code == 422 and "besteht die Prüfung" in r.json()["detail"]
    assert client.get(f"{API}/transfers/{t['id']}/file").json()["code"] == "pain_invalid"  # checked again before download
    (d / "broken.xsd").write_text('<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="urn:iso:std:iso:20022:tech:xsd:pain.001.001.09"><oops')
    assert any("cannot be loaded" in e for e in pain_check.official(_make(), "09", False)[1])


def test_variants_through_the_api_and_chf_refused(client):
    acc = client.post(f"{API}/accounts", json={"name": "Giro", "iban": OWN, "holder": "Kristian Muster"}).json()
    items = [{k: v for k, v in i.items() if k != "end_to_end"} for i in ITEMS]
    for version in ("09", "03"):
        for batch in (True, False):
            for instant in (False, True):
                r = client.post(f"{API}/transfers", json={"account_id": acc["id"], "execution_date": "2026-12-14", "version": version,
                                                          "batch_booking": batch, "instant": instant, "items": items})
                assert r.status_code == 200, r.text
                assert r.json()["checked_with"][0] == "structure"
                f = client.get(f"{API}/transfers/{r.json()['id']}/file")
                assert f.status_code == 200 and f"pain.001.001.{version}".encode() in f.content
    r = client.post(f"{API}/transfers", json={"account_id": acc["id"], "items": [{**items[0], "currency": "CHF"}]})
    assert r.status_code == 400 and r.json()["code"] == "not_euro"
    r = client.post(f"{API}/transfers", json={"account_id": acc["id"], "items": [{**items[0], "name": "株式会社"}]})
    assert r.status_code == 422 and r.json()["code"] == "pain_invalid"  # nothing left in the SEPA character set


def test_second_person_must_not_download_the_file(client, two):  # noqa: F811
    login(client, "me")
    acc = client.post(f"{API}/accounts", json={"name": "Giro", "iban": OWN, "holder": "Admin"}).json()
    t = client.post(f"{API}/transfers", json={"account_id": acc["id"], "items": [{k: v for k, v in ITEMS[0].items() if k != "end_to_end"}]}).json()
    login(client, "bob")
    assert client.get(f"{API}/transfers/{t['id']}/file").status_code == 404


OFFICIAL = os.environ.get("DOCS_TEST_PAIN_XSD_DIR", "")


@pytest.mark.skipif(not OFFICIAL, reason="DOCS_TEST_PAIN_XSD_DIR not set (official ISO/EPC/DK XSDs are not shipped)")
@pytest.mark.parametrize("version,batch,instant,bic", list(_variants()))
def test_every_variant_against_the_official_schemas(version, batch, instant, bic, monkeypatch):
    """Run with DOCS_TEST_PAIN_XSD_DIR=<folder with pain.001.001.09.xsd, pain.001.001.03.xsd, EPC132-08_…xsd,
    pain.001.001.09_GBIC_5.xsd …> to compare the built-in check with the official schemas."""
    from app import pain_check
    monkeypatch.setenv("DOCS_PAIN_XSD_DIR", OFFICIAL)
    xml = _make(version, batch, instant, bic)
    used, errors = pain_check.official(xml, version, instant)
    assert used and errors == []
    assert pain_check.structure(xml, version, instant) == []
    # what the built-in check refuses, the official schemas refuse as well
    for old, new in (("<Ustrd>Kaution</Ustrd>", "<Ustrd></Ustrd>"), ("<IBAN>DE75512108001245126199</IBAN>", "<IBAN>de75</IBAN>"),
                     ("<ChrgBr>SLEV</ChrgBr>", "<ChrgBr>SLEV</ChrgBr><Foo>1</Foo>")):
        broken = xml.replace(old, new, 1)
        assert pain_check.structure(broken, version, instant) and pain_check.official(broken, version, instant)[1]


def test_xsd_dir_default_is_in_the_data_folder(client, monkeypatch):
    from app import pain_check
    from app.config import settings
    monkeypatch.delenv("DOCS_PAIN_XSD_DIR", raising=False)
    assert pain_check.xsd_dir() == Path(settings.data_dir) / "xsd"


def test_schema_folder_and_official_links(client, monkeypatch, tmp_path, two):  # noqa: F811
    d = tmp_path / "xsd"
    d.mkdir()
    monkeypatch.setenv("DOCS_PAIN_XSD_DIR", str(d))
    (d / "pain.001.001.09.xsd").write_text(XSD)
    (d / "EPC122-16_SCTinst_pain.001.001.09.xsd").write_text(XSD)
    (d / "camt.053.xsd").write_text(XSD.replace("pain.001.001.09", "camt.053.001.08"))
    login(client, "me")
    r = client.get(f"{API}/transfers/schemas").json()
    assert r["folder"] == str(d)
    assert [(f["name"], f["version"], f["applies"], f["ok"]) for f in r["files"]] == [
        ("EPC122-16_SCTinst_pain.001.001.09.xsd", "09", "instant", True), ("camt.053.xsd", None, "all", False),
        ("pain.001.001.09.xsd", "09", "all", True)]
    urls = [x["url"] for x in r["links"]]
    assert all(u.startswith("https://www.") for u in urls)
    assert any("iso20022.org" in u for u in urls) and any("europeanpaymentscouncil.eu" in u for u in urls) and any("ebics.de" in u for u in urls)
    login(client, "bob")
    assert client.get(f"{API}/transfers/schemas").status_code == 403
