from __future__ import annotations

from sfp_tool.parser import parse_binary_dump
from sfp_tool.render import parsed_to_text, serialize_parsed
from tests.helpers import make_module_dump


def test_parse_binary_dump_extracts_identity_and_checksums() -> None:
    parsed = parse_binary_dump(make_module_dump())

    assert parsed.identity.vendor_name == "FINISAR CORP."
    assert parsed.identity.part_number == "FTLX8571D3BCL"
    assert parsed.identity.serial_number == "SN1234567890"
    assert parsed.looks_like_sfp is True
    assert all(checksum.valid for checksum in parsed.checksums)
    assert parsed.diagnostics["monitoring_type"] == "0x68"


def test_renderers_include_key_fields() -> None:
    parsed = parse_binary_dump(make_module_dump())

    human = parsed_to_text(parsed)
    payload = serialize_parsed(parsed, "json")

    assert "FINISAR CORP." in human
    assert '"part_number": "FTLX8571D3BCL"' in payload
