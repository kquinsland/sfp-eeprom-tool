from __future__ import annotations

from pathlib import Path

import pytest

from sfp_tool.dump import dump_module
from tests.helpers import FakeTransport


def test_dump_module_writes_per_module_file(tmp_path: Path) -> None:
    transport = FakeTransport()
    result = dump_module(
        transport=transport,
        base_address=0x50,
        output_dir=tmp_path,
        explicit_name=None,
        per_address=False,
        attempt_unlock=False,
        ignore_failed_unlock=False,
        unlock_password=None,
        password_map_file=Path("passwords/passwords.yaml"),
    )

    assert len(result.paths) == 1
    assert (
        result.paths[0].name
        == f"FTLX8571D3BCL-SN1234567890-locked-{_stable_hash_from_transport(transport)}.bin"
    )
    assert result.paths[0].read_bytes()[:16] == FakeTransport().memory[0x50][:16]


def test_dump_module_uses_model_only_when_serial_is_missing(tmp_path: Path) -> None:
    transport = FakeTransport()
    base_page = bytearray(transport.memory[0x50])
    base_page[68:84] = b" " * 16
    transport.memory[0x50] = bytes(base_page)

    result = dump_module(
        transport=transport,
        base_address=0x50,
        output_dir=tmp_path,
        explicit_name=None,
        per_address=False,
        attempt_unlock=False,
        ignore_failed_unlock=False,
        unlock_password=None,
        password_map_file=Path("passwords/passwords.yaml"),
    )

    assert (
        result.paths[0].name
        == f"FTLX8571D3BCL-locked-{_stable_hash_from_transport(transport)}.bin"
    )


def test_dump_module_requires_successful_explicit_unlock_by_default(
    tmp_path: Path,
) -> None:
    with pytest.raises(RuntimeError, match="Unlock verification failed"):
        dump_module(
            transport=FakeTransport(correct_password=(1, 2, 3, 4)),
            base_address=0x50,
            output_dir=tmp_path,
            explicit_name=None,
            per_address=False,
            attempt_unlock=True,
            ignore_failed_unlock=False,
            unlock_password=(0x30, 0x30, 0x30, 0x30),
            password_map_file=Path("passwords/passwords.yaml"),
        )


def test_dump_module_accepts_already_unlocked_module(tmp_path: Path) -> None:
    transport = FakeTransport()
    transport.unlocked = True
    transport.unlocked_hidden = bytes([0xFF]) * 128

    result = dump_module(
        transport=transport,
        base_address=0x50,
        output_dir=tmp_path,
        explicit_name=None,
        per_address=False,
        attempt_unlock=True,
        ignore_failed_unlock=False,
        unlock_password=(0x30, 0x30, 0x30, 0x30),
        password_map_file=Path("passwords/passwords.yaml"),
    )

    assert result.unlock_attempted is False
    assert result.unlock_verified is None
    assert (
        result.paths[0].name
        == f"FTLX8571D3BCL-SN1234567890-locked-{_stable_hash_from_transport(transport)}.bin"
    )


def test_dump_module_hash_ignores_dynamic_diag_bytes(tmp_path: Path) -> None:
    first_transport = FakeTransport()
    second_transport = FakeTransport()

    diag_page = bytearray(second_transport.memory[0x51])
    diag_page[96:106] = bytes([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    second_transport.memory[0x51] = bytes(diag_page)

    first_result = dump_module(
        transport=first_transport,
        base_address=0x50,
        output_dir=tmp_path / "first",
        explicit_name=None,
        per_address=False,
        attempt_unlock=False,
        ignore_failed_unlock=False,
        unlock_password=None,
        password_map_file=Path("passwords/passwords.yaml"),
    )
    second_result = dump_module(
        transport=second_transport,
        base_address=0x50,
        output_dir=tmp_path / "second",
        explicit_name=None,
        per_address=False,
        attempt_unlock=False,
        ignore_failed_unlock=False,
        unlock_password=None,
        password_map_file=Path("passwords/passwords.yaml"),
    )

    assert first_result.paths[0].name == second_result.paths[0].name
    assert first_result.paths[0].read_bytes() != second_result.paths[0].read_bytes()


def _stable_hash_from_transport(transport: FakeTransport) -> str:
    diag_page = transport.memory[0x51]
    stable_bytes = transport.memory[0x50] + diag_page[:96] + diag_page[106:]
    from hashlib import sha1

    return sha1(stable_bytes, usedforsecurity=False).hexdigest()
