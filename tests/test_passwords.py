from __future__ import annotations

from pathlib import Path

from sfp_tool.models import ModuleIdentity
from sfp_tool.passwords import (
    load_dictionary_file,
    load_password_map,
    lookup_passwords,
    parse_password_value,
)


def test_parse_password_value_supports_ascii_and_byte_list() -> None:
    assert parse_password_value("1234") == (0x31, 0x32, 0x33, 0x34)
    assert parse_password_value("[0x30, 0x31, 0x32, 0x33]") == (0x30, 0x31, 0x32, 0x33)


def test_password_files_load_and_lookup() -> None:
    mapping = load_password_map(Path("passwords/passwords.yaml"))
    identity = ModuleIdentity(
        identifier=0x03,
        identifier_name="SFP/SFP+/SFP28",
        vendor_name="Acme",
        part_number="AOC-SFP10-5M",
        revision="A",
        serial_number="1234",
        date_code="240601",
    )

    candidates = lookup_passwords(mapping, identity)
    dictionary = load_dictionary_file(Path("passwords/guesses.yaml"))

    assert candidates == [(0x00, 0x00, 0x00, 0x11)]
    assert (0x30, 0x30, 0x30, 0x30) in dictionary
