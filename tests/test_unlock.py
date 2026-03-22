from __future__ import annotations

from pathlib import Path

from sfp_tool.eeprom import attempt_unlock, read_module_chunks
from sfp_tool.parser import parse_binary_dump
from sfp_tool.unlock import unlock_module
from tests.helpers import FakeTransport


def test_unlock_module_tries_multiple_password_map_candidates(tmp_path: Path) -> None:
    password_map_file = tmp_path / "passwords.yaml"
    password_map_file.write_text(
        """
version: 1
passwords:
  - FTLX8571D3BCL:
      - passwords:
          - [0x00, 0x00, 0x00, 0x01]
          - [0x9b, 0xb0, 0x3d, 0xfa]
""".strip(),
        encoding="utf-8",
    )
    transport = FakeTransport(correct_password=(0x9B, 0xB0, 0x3D, 0xFA))
    parsed = parse_binary_dump(
        b"".join(chunk.data for chunk in read_module_chunks(transport, 0x50)),
        base_address=0x50,
    )

    result = unlock_module(
        transport=transport,
        base_address=0x50,
        parsed=parsed,
        explicit_password=None,
        password_map_file=password_map_file,
        verify=True,
        event_prefix="test_unlock",
    )

    assert result.attempted is True
    assert result.verified is True
    assert result.used_password == (0x9B, 0xB0, 0x3D, 0xFA)
    assert result.attempted_count == 2
    assert transport.password_writes[:2] == [
        (0x00, 0x00, 0x00, 0x01),
        (0x9B, 0xB0, 0x3D, 0xFA),
    ]


def test_attempt_unlock_returns_unverified_when_module_is_already_unlocked() -> None:
    transport = FakeTransport()
    transport.unlocked = True

    result = attempt_unlock(transport, 0x50, (0x00, 0x00, 0x00, 0x99), verify=True)

    assert result.attempted is False
    assert result.verified is None
    assert result.already_unlocked is True
    assert transport.password_writes == []
