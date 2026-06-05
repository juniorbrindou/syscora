"""Tests import bancaire CSV, OFX et MT940."""
from decimal import Decimal
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def compte_gl_banque(db, sample_classe):
    from models import CompteGeneral, TypeCompteGeneral

    cg = CompteGeneral(
        numero="512000",
        libelle="Banque principale",
        type=TypeCompteGeneral.ACTIF,
        classe_id=sample_classe.id,
    )
    db.add(cg)
    db.commit()
    db.refresh(cg)
    return cg


@pytest.fixture()
def compte_bancaire(db, compte_gl_banque):
    from models import CompteBancaire

    cb = CompteBancaire(
        code="BNQ-IMPORT",
        libelle="Compte import test",
        compte_gl_id=compte_gl_banque.id,
    )
    db.add(cb)
    db.commit()
    db.refresh(cb)
    return cb


def _upload(client, url, filename, content, headers):
    return client.post(
        url,
        headers=headers,
        files={"file": (filename, content, "application/octet-stream")},
    )


def test_import_ofx_ok(api_client, auth_headers, compte_bancaire):
    content = (FIXTURES / "sample.ofx").read_bytes()
    url = f"/api/comptes-bancaires/{compte_bancaire.id}/import-ofx"

    resp = _upload(api_client, url, "sample.ofx", content, auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["imported"] == 2
    assert data["skipped"] == 0
    assert data["errors"] == []

    tx_resp = api_client.get(
        f"/api/comptes-bancaires/{compte_bancaire.id}/transactions",
        headers=auth_headers,
    )
    txs = tx_resp.json()["data"]
    assert len(txs) == 2

    debit = next(t for t in txs if t["sens"] == "DEBIT")
    assert debit["date_operation"] == "2025-01-15"
    assert debit["date_valeur"] == "2025-01-15"
    assert debit["montant"] == "150.00"
    assert "PAIEMENT FOURNISSEUR DEMO" in debit["libelle"]
    assert debit["reference_banque"] == "OFX-20250115-DEMO-001"

    credit = next(t for t in txs if t["sens"] == "CREDIT")
    assert credit["date_operation"] == "2025-01-20"
    assert credit["montant"] == "500.00"
    assert credit["reference_banque"] == "OFX-20250120-DEMO-002"


def test_import_mt940_ok(api_client, auth_headers, compte_bancaire):
    content = (FIXTURES / "sample.mt940").read_bytes()
    url = f"/api/comptes-bancaires/{compte_bancaire.id}/import-mt940"

    resp = _upload(api_client, url, "sample.sta", content, auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["imported"] == 2
    assert data["skipped"] == 0

    tx_resp = api_client.get(
        f"/api/comptes-bancaires/{compte_bancaire.id}/transactions",
        headers=auth_headers,
    )
    txs = tx_resp.json()["data"]
    assert len(txs) == 2

    debit = next(t for t in txs if t["sens"] == "DEBIT")
    assert debit["date_operation"] == "2025-01-15"
    assert debit["montant"] == "150.00"
    assert "PAIEMENT FOURNISSEUR DEMO" in debit["libelle"]
    assert debit["reference_banque"] == "MT940-STMT-DEMO-2025-001/NONREF/REF-DEMO-001"

    credit = next(t for t in txs if t["sens"] == "CREDIT")
    assert credit["date_operation"] == "2025-01-20"
    assert credit["montant"] == "500.00"


def test_import_ofx_skip_duplicates(api_client, auth_headers, compte_bancaire):
    content = (FIXTURES / "sample.ofx").read_bytes()
    url = f"/api/comptes-bancaires/{compte_bancaire.id}/import-ofx"

    first = _upload(api_client, url, "sample.ofx", content, auth_headers)
    assert first.json()["data"]["imported"] == 2

    second = _upload(api_client, url, "sample.ofx", content, auth_headers)
    assert second.status_code == 200
    data = second.json()["data"]
    assert data["imported"] == 0
    assert data["skipped"] == 2


def test_import_mt940_skip_duplicates(api_client, auth_headers, compte_bancaire):
    content = (FIXTURES / "sample.mt940").read_bytes()
    url = f"/api/comptes-bancaires/{compte_bancaire.id}/import-mt940"

    _upload(api_client, url, "sample.sta", content, auth_headers)
    second = _upload(api_client, url, "sample.sta", content, auth_headers)
    data = second.json()["data"]
    assert data["imported"] == 0
    assert data["skipped"] == 2


def test_import_ofx_malformed_returns_400(api_client, auth_headers, compte_bancaire):
    url = f"/api/comptes-bancaires/{compte_bancaire.id}/import-ofx"
    resp = _upload(api_client, url, "bad.ofx", b"not an ofx file", auth_headers)
    assert resp.status_code == 400
    body = resp.json()
    assert "OFX" in body.get("message", "") or "detail" in body


def test_import_mt940_malformed_returns_400(api_client, auth_headers, compte_bancaire):
    url = f"/api/comptes-bancaires/{compte_bancaire.id}/import-mt940"
    resp = _upload(api_client, url, "bad.sta", b"invalid swift content", auth_headers)
    assert resp.status_code == 400
    body = resp.json()
    assert "MT940" in body.get("message", "") or "detail" in body


def test_import_ofx_compte_inconnu_404(api_client, auth_headers):
    content = (FIXTURES / "sample.ofx").read_bytes()
    resp = _upload(api_client, "/api/comptes-bancaires/99999/import-ofx", "sample.ofx", content, auth_headers)
    assert resp.status_code == 404


def test_parse_ofx_rejects_billion_laughs_xml():
    from import_bancaire.ofx_parser import parse_ofx
    from import_bancaire.service import ImportParseError

    payload = b"""<?xml version="1.0"?>
<!DOCTYPE lolz [
 <!ENTITY lol "lol">
 <!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
 <!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">
]>
<OFX>
  <BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
    <STMTTRN><TRNAMT>-10.00</TRNAMT><DTPOSTED>20240115</DTPOSTED><FITID>1</FITID></STMTTRN>
  </BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1>
</OFX>"""
    with pytest.raises(ImportParseError):
        parse_ofx(payload)


def test_import_csv_regression(api_client, auth_headers, compte_bancaire):
    csv_content = (
        "date_operation,date_valeur,libelle,montant,sens\n"
        "2025-02-01,2025-02-01,Test CSV,75.50,DEBIT\n"
    ).encode("utf-8")
    url = f"/api/comptes-bancaires/{compte_bancaire.id}/import-csv"
    resp = _upload(api_client, url, "releve.csv", csv_content, auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["imported"] == 1

    tx_resp = api_client.get(
        f"/api/comptes-bancaires/{compte_bancaire.id}/transactions",
        headers=auth_headers,
    )
    tx = tx_resp.json()["data"][0]
    assert tx["libelle"] == "Test CSV"
    assert Decimal(tx["montant"]) == Decimal("75.50")
    assert tx["sens"] == "DEBIT"
