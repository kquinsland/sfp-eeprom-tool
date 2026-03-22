from __future__ import annotations

from pathlib import Path
from typing import cast

from sfp_tool.models import PasswordBytes


def make_base_page() -> bytes:
    data = bytearray(256)
    data[0] = 0x03
    data[20:36] = _fixed_ascii("FINISAR CORP.", 16)
    data[40:56] = _fixed_ascii("FTLX8571D3BCL", 16)
    data[56:60] = _fixed_ascii("A", 4)
    data[68:84] = _fixed_ascii("SN1234567890", 16)
    data[84:92] = _fixed_ascii("240601", 8)
    data[63] = sum(data[0:63]) & 0xFF
    data[95] = sum(data[64:95]) & 0xFF
    return bytes(data)


def make_diag_page() -> bytes:
    data = bytearray(256)
    data[92] = 0x68
    data[93] = 0xF0
    data[94] = 0x03
    return bytes(data)


def make_module_dump() -> bytes:
    return make_base_page() + make_diag_page()


class FakeTransport:
    def __init__(
        self, correct_password: PasswordBytes = (0x30, 0x30, 0x30, 0x30)
    ) -> None:
        self.correct_password = correct_password
        self.page = 0x00
        self.unlocked = False
        self.password_writes: list[PasswordBytes] = []
        self.memory = {
            0x50: make_base_page(),
            0x51: make_diag_page(),
        }
        self.locked_hidden = bytes(128)
        self.unlocked_hidden = bytes(range(128))

    def __enter__(self) -> FakeTransport:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def probe(self, address: int) -> bool:
        return address in self.memory

    def read_block(
        self, address: int, offset: int, length: int, *, chunk_size: int = 16
    ) -> bytes:
        if address == 0x51 and offset == 128 and length == 128 and self.page == 0x02:
            return self.unlocked_hidden if self.unlocked else self.locked_hidden
        return self.memory[address][offset : offset + length]

    def write_byte(self, address: int, offset: int, value: int) -> None:
        if address == 0x51 and offset == 0x7F:
            self.page = value

    def write_bytes(
        self, address: int, offset: int, values: bytes | tuple[int, ...]
    ) -> None:
        if address != 0x51 or offset != 0x7B:
            return

        password = cast(PasswordBytes, tuple(values))
        self.password_writes.append(password)
        if password == self.correct_password:
            self.unlocked = True
            return
        if self.unlocked:
            self.correct_password = password


def write_dump(path: Path) -> Path:
    path.write_bytes(make_module_dump())
    return path


def _fixed_ascii(text: str, width: int) -> bytes:
    return text.encode("ascii").ljust(width, b" ")[:width]
