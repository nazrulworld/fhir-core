"""Round-trip tests for non-ASCII (CJK, accented) text across JSON, YAML and XML."""

import json

import pytest

from tests.fixtures.resources.patient import Patient

# Synthetic data only.
PATIENT_DATA = {
    "resourceType": "Patient",
    "id": "synthetic-zh-tw",
    "active": True,
    "name": [
        {
            "use": "official",
            "text": "王小明",
            "family": "王",
            "given": ["小明"],
        },
        {"use": "nickname", "text": "Zoë Ñúñez-日本語"},
    ],
    "address": [
        {
            "text": "臺北市中正區範例路一段 1 號",
            "city": "臺北市",
            "country": "TW",
        }
    ],
    "text": {
        "status": "generated",
        "div": '<div xmlns="http://www.w3.org/1999/xhtml">合成範例：王小明</div>',
    },
}

EXPECTED_STRINGS = ("王小明", "小明", "Zoë Ñúñez-日本語", "臺北市中正區範例路一段 1 號")


def _patient():
    return Patient.model_validate(PATIENT_DATA)


def _assert_texts(patient):
    assert patient.name[0].text == "王小明"
    assert patient.name[0].given == ["小明"]
    assert patient.name[1].text == "Zoë Ñúñez-日本語"
    assert patient.address[0].text == "臺北市中正區範例路一段 1 號"


def test_json_roundtrip_keeps_non_ascii_text():
    patient = _patient()
    payload = patient.model_dump_json()
    for value in EXPECTED_STRINGS:
        assert value in payload
    assert "\\u" not in payload
    restored = Patient.model_validate_json(payload)
    _assert_texts(restored)
    assert "合成範例" in restored.text.div
    assert restored.model_dump() == patient.model_dump()


def test_json_roundtrip_from_utf8_bytes():
    raw = json.dumps(PATIENT_DATA, ensure_ascii=False).encode("utf-8")
    _assert_texts(Patient.model_validate_json(raw))


def test_json_roundtrip_from_ascii_escaped_input():
    escaped = json.dumps(PATIENT_DATA, ensure_ascii=True)
    assert "王" not in escaped
    _assert_texts(Patient.model_validate_json(escaped))


def test_yaml_roundtrip_keeps_non_ascii_text():
    pytest.importorskip("yaml")
    patient = _patient()
    payload = patient.model_dump_yaml()
    restored = Patient.model_validate_yaml(payload)
    _assert_texts(restored)
    assert restored.model_dump() == patient.model_dump()


def test_xml_roundtrip_keeps_non_ascii_text():
    pytest.importorskip("lxml")
    patient = _patient()
    payload = patient.model_dump_xml()
    text = payload.decode("utf-8") if isinstance(payload, bytes) else payload
    for value in ("王小明", "小明", "臺北市中正區範例路一段 1 號"):
        assert value in text
    restored = Patient.model_validate_xml(payload)
    _assert_texts(restored)
    assert restored.name[0].model_dump() == patient.name[0].model_dump()
    assert restored.address[0].model_dump() == patient.address[0].model_dump()
