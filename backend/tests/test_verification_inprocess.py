"""Tests de vérification en processus : aucun serveur, aucune base réelle.

L'application FastAPI est appelée via TestClient ; la base est simulée par
mongomock_motor. Les clés d'un attaquant sont générées à chaque exécution.
"""
import asyncio
import base64
import copy
import os
import sys
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from mongomock_motor import AsyncMongoMockClient

# Configuration minimale avant l'import de server.py (clé maître éphémère, pas de connexion).
os.environ["FREK_MASTER_KEY"] = Fernet.generate_key().decode()
os.environ["MONGO_URL"] = "mongodb://127.0.0.1:1"
os.environ["DB_NAME"] = "frekansla_inprocess_test"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import frek_crypto as fc  # noqa: E402
import server  # noqa: E402

SESSION_PAYLOAD = {
    "title": "INPROC_Session",
    "bpm": 124,
    "source_type": "synth",
    "duration": 4.0,
    "macros": {"warm_analog": 10, "intention_morph_x": 0.5, "intention_morph_y": 0.5,
               "harmonic_aggression": 0, "spatial_depth": 0},
    "stems": [],
}


@pytest.fixture
def db(monkeypatch):
    mock_db = AsyncMongoMockClient()[os.environ["DB_NAME"]]
    monkeypatch.setattr(server, "db", mock_db)
    return mock_db


@pytest.fixture
def client(db):
    return TestClient(server.app)


@pytest.fixture
def certified(client):
    """Objet réellement émis par /api/certify, signé par l'identité serveur enregistrée."""
    session = client.post("/api/sessions", json=SESSION_PAYLOAD).json()
    r = client.post("/api/certify", json={"session_id": session["id"]})
    assert r.status_code == 200, r.text
    return r.json()


def verify_body(client, obj):
    r = client.post("/api/verify", json={"fk_object": obj})
    assert r.status_code == 200, r.text
    return r.json()


def resign(obj, private_key: Ed25519PrivateKey, embed_key: bool):
    """Re-signe l'objet avec une clé donnée, en gardant un contenu cohérent."""
    forged = copy.deepcopy(obj)
    payload = server.signable_payload(forged)
    raw_pub = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)
    sig = forged["proofs"]["signature"]
    sig["value"] = fc.b64e(private_key.sign(fc.canonical_json(payload)))
    sig["signed_fields_hash"] = fc.content_hash(payload)
    if embed_key:
        sig["public_key"] = fc.b64e(raw_pub)
    else:
        sig.pop("public_key", None)
    return forged


# ---------------- Objet légitime ----------------
def test_legitimate_object_is_authentic(client, certified):
    v = verify_body(client, certified)
    assert v["result"] == "AUTHENTIC"
    assert v["reason_code"] == "issuer_verified"
    assert v["tampered"] is False
    assert all(val is True for val in v["checks"].values()), v["checks"]


def test_stored_object_is_authentic(client, certified):
    r = client.get(f"/api/objects/{certified['object_id']}/verify")
    assert r.status_code == 200
    assert r.json()["result"] == "AUTHENTIC"


# ---------------- Clé d'un autre émetteur ----------------
def test_object_signed_by_other_key_under_known_did_is_not_authentic(client, certified):
    attacker = Ed25519PrivateKey.generate()
    forged = resign(certified, attacker, embed_key=True)
    v = verify_body(client, forged)
    assert v["result"] == "INVALID"
    assert v["reason_code"] == "issuer_key_mismatch"
    assert v["result"] != "AUTHENTIC"


def test_object_signed_by_other_key_without_embedded_key_is_not_authentic(client, certified):
    attacker = Ed25519PrivateKey.generate()
    forged = resign(certified, attacker, embed_key=False)
    v = verify_body(client, forged)
    assert v["result"] == "INVALID"
    assert v["reason_code"] == "signature_invalid"
    assert v["checks"]["signature_valid"] is False


def test_embedded_key_differs_from_registered_key(client, certified):
    other = Ed25519PrivateKey.generate()
    other_pub = fc.b64e(other.public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw))
    tampered = copy.deepcopy(certified)
    tampered["proofs"]["signature"]["public_key"] = other_pub
    v = verify_body(client, tampered)
    assert v["result"] == "INVALID"
    assert v["checks"]["issuer_key_match"] is False
    assert v["result"] != "AUTHENTIC"


# ---------------- DID inconnu, identité inactive, clé absente ----------------
def test_unknown_did_is_unverifiable(client, certified):
    unknown = copy.deepcopy(certified)
    unknown["proofs"]["signature"]["did"] = "did:frek:" + "0" * 40
    v = verify_body(client, unknown)
    assert v["result"] == "UNVERIFIABLE"
    assert v["reason_code"] == "issuer_unknown"
    assert v["checks"]["issuer_recognized"] is False


def test_inactive_identity_is_unverifiable(client, certified, db):
    asyncio.run(db.frek_identity.update_many({}, {"$set": {"active": False}}))
    v = verify_body(client, certified)
    assert v["result"] == "UNVERIFIABLE"
    assert v["reason_code"] == "issuer_inactive"


def test_registered_key_absent_is_unverifiable(client, certified, db):
    asyncio.run(db.frek_identity.update_many({}, {"$unset": {"public_key": ""}}))
    v = verify_body(client, certified)
    assert v["result"] == "UNVERIFIABLE"
    assert v["reason_code"] == "key_absent"


# ---------------- Altérations ----------------
def test_altered_signature_value_is_invalid(client, certified):
    altered = copy.deepcopy(certified)
    raw = bytearray(base64.b64decode(altered["proofs"]["signature"]["value"]))
    raw[0] ^= 0x01
    altered["proofs"]["signature"]["value"] = base64.b64encode(bytes(raw)).decode()
    v = verify_body(client, altered)
    assert v["result"] == "INVALID"
    assert v["reason_code"] == "signature_invalid"
    assert v["tampered"] is True


def test_content_changed_after_signing_is_invalid(client, certified):
    changed = copy.deepcopy(certified)
    changed["content"]["session"]["title"] = "HACKED"
    v = verify_body(client, changed)
    assert v["result"] == "INVALID"
    assert v["tampered"] is True
    assert v["checks"]["signature_valid"] is False
    assert v["checks"]["content_hash_match"] is False


def test_missing_signature_is_unverifiable(client, certified):
    obj = copy.deepcopy(certified)
    obj["proofs"].pop("signature")
    v = verify_body(client, obj)
    assert v["result"] == "UNVERIFIABLE"
    assert v["reason_code"] == "signature_missing"


# ---------------- Objets mal formés : réponse propre, jamais 500 ----------------
@pytest.mark.parametrize("obj", [
    {},
    {"proofs": "oops"},
    {"proofs": {"signature": "x"}},
    {"proofs": {"signature": {"did": ["not", "hashable"], "value": 1}}},
    {"proofs": {"signature": {"did": "did:frek:" + "0" * 40, "value": "AAAA"}}},
    {"proofs": {"signature": {"did": 42, "value": "AAAA", "alg": "Ed25519"}}},
])
def test_malformed_object_gets_clean_verdict(client, obj):
    r = client.post("/api/verify", json={"fk_object": obj})
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["result"] in {"UNVERIFIABLE", "INVALID"}
    assert v["reason_code"]
    assert v["reason"]


def test_malformed_signature_value_is_invalid_not_error(client, certified):
    broken = copy.deepcopy(certified)
    broken["proofs"]["signature"]["value"] = "!!not-base64!!"
    v = verify_body(client, broken)
    assert v["result"] == "INVALID"
    assert v["checks"]["signature_valid"] is False


def test_manifest_not_a_dict_does_not_crash(client, certified):
    broken = copy.deepcopy(certified)
    broken["manifest"] = "string"
    v = verify_body(client, broken)
    assert v["result"] == "INVALID"
    assert v["checks"]["content_hash_match"] is False


def test_diagnostics_on_malformed_object_is_400_not_500(client):
    r = client.post("/api/diagnostics", json={"command": "doctor", "fk_object": {"proofs": {}}})
    assert r.status_code == 400


def test_diagnostics_verify_uses_registry(client, certified):
    r = client.post("/api/diagnostics", json={"command": "verify", "fk_object": certified})
    assert r.status_code == 200
    assert any("RESULT: AUTHENTIC" in line for line in r.json()["lines"])


def test_unknown_object_verify_is_404(client):
    r = client.get("/api/objects/does-not-exist/verify")
    assert r.status_code == 404


# ---------------- Statuts externes honnêtes ----------------
def test_publish_reports_external_status_honestly(client, certified):
    r = client.post(f"/api/objects/{certified['object_id']}/publish")
    assert r.status_code == 200
    body = r.json()
    assert body["simulated"] is True
    assert body["status"] == {"FREKCORE": "not_connected", "DAW_SYNC": "not_connected",
                              "HARDWARE": "not_attested"}
    assert "synced" not in body["status"].values()
    assert "attested" not in body["status"].values()


def test_certified_hardware_credential_is_not_claimed_as_confirmed(certified):
    l2 = [c for c in certified["credentials"] if c["level"] == "L2"]
    assert len(l2) == 1
    assert l2[0]["status"] == "not_attested"
    assert l2[0]["simulated"] is True


def test_new_object_still_has_expected_top_level_form(certified):
    assert set(certified) >= {"fk_version", "object_id", "manifest", "identity", "content",
                              "rights", "credentials", "provenance", "proofs"}
    assert "signature" in certified["proofs"]
