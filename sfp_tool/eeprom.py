from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from sfp_tool.models import AddressDump, PasswordBytes, ScannedModule, UnlockResult
from sfp_tool.parser import parse_binary_dump

DEFAULT_MODULE_ADDRESSES = (0x50, 0x51)
PASSWORD_START_OFFSET = 0x7B
PAGE_SELECT_OFFSET = 0x7F
UNLOCK_CHECK_PAGE = 0x02


class Transport(Protocol):
    def probe(self, address: int) -> bool: ...
    def read_block(
        self, address: int, offset: int, length: int, *, chunk_size: int = 16
    ) -> bytes: ...
    def write_byte(self, address: int, offset: int, value: int) -> None: ...
    def write_bytes(
        self, address: int, offset: int, values: bytes | tuple[int, ...]
    ) -> None: ...


def probe_bus_addresses(transport: Transport) -> tuple[int, ...]:
    return tuple(address for address in range(0x03, 0x78) if transport.probe(address))


def scan_modules(transport: Transport) -> list[ScannedModule]:
    modules: list[ScannedModule] = []
    responsive_addresses = probe_bus_addresses(transport)
    if DEFAULT_MODULE_ADDRESSES[0] not in responsive_addresses:
        return modules

    chunks = read_module_chunks(
        transport,
        DEFAULT_MODULE_ADDRESSES[0],
        addresses=tuple(
            address
            for address in DEFAULT_MODULE_ADDRESSES
            if address in responsive_addresses
        ),
    )
    parsed = parse_binary_dump(
        b"".join(chunk.data for chunk in chunks),
        base_address=DEFAULT_MODULE_ADDRESSES[0],
    )
    modules.append(
        ScannedModule(
            base_address=DEFAULT_MODULE_ADDRESSES[0],
            addresses=tuple(chunk.address for chunk in chunks),
            identity=parsed.identity if parsed.looks_like_sfp else None,
        )
    )
    return modules


def read_module_chunks(
    transport: Transport, base_address: int, *, addresses: Iterable[int] | None = None
) -> tuple[AddressDump, ...]:
    target_addresses = tuple(addresses or (base_address, base_address + 1))
    chunks: list[AddressDump] = []
    for address in target_addresses:
        if not transport.probe(address):
            continue
        chunks.append(
            AddressDump(address=address, data=transport.read_block(address, 0, 256))
        )
    if not chunks:
        raise RuntimeError(
            f"No responsive EEPROM addresses found near 0x{base_address:02x}."
        )
    return tuple(chunks)


def read_hidden_page(
    transport: Transport,
    *,
    base_address: int = DEFAULT_MODULE_ADDRESSES[0],
    page: int = UNLOCK_CHECK_PAGE,
) -> bytes | None:
    address = base_address + 1
    if not transport.probe(address):
        return None
    try:
        transport.write_byte(address, PAGE_SELECT_OFFSET, page)
        return transport.read_block(address, 128, 128)
    except OSError:
        return None
    finally:
        try:
            transport.write_byte(address, PAGE_SELECT_OFFSET, 0x00)
        except OSError:
            pass


def is_module_unlocked(
    transport: Transport, *, base_address: int = DEFAULT_MODULE_ADDRESSES[0]
) -> bool | None:
    hidden_page = read_hidden_page(transport, base_address=base_address)
    if hidden_page is None:
        return None
    return _has_unlocked_page_content(hidden_page)


def attempt_unlock(
    transport: Transport,
    base_address: int,
    password: PasswordBytes,
    *,
    verify: bool = True,
) -> UnlockResult:
    before = read_hidden_page(transport, base_address=base_address) if verify else None
    if before is not None and _has_unlocked_page_content(before):
        return UnlockResult(
            attempted=False,
            verified=None,
            password=password,
            already_unlocked=True,
        )
    write_password(transport, base_address, password)
    verified: bool | None = None
    if verify:
        after = read_hidden_page(transport, base_address=base_address)
        if after is not None and before is not None:
            verified = not _has_unlocked_page_content(
                before
            ) and _has_unlocked_page_content(after)
    return UnlockResult(attempted=True, verified=verified, password=password)


def write_password(
    transport: Transport, base_address: int, password: PasswordBytes
) -> None:
    transport.write_bytes(base_address + 1, PASSWORD_START_OFFSET, password)


def _has_unlocked_page_content(data: bytes) -> bool:
    return any(data)
