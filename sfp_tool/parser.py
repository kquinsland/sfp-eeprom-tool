from __future__ import annotations

from pathlib import Path

from sfp_tool.models import AddressDump, ChecksumResult, ModuleIdentity, ParsedEeprom

IDENTIFIER_NAMES = {
    0x00: "unknown",
    0x03: "SFP/SFP+/SFP28",
    0x0C: "QSFP",
    0x0D: "QSFP+",
    0x11: "QSFP28",
}


def split_dump_bytes(data: bytes, base_address: int = 0x50) -> tuple[AddressDump, ...]:
    if len(data) == 0 or len(data) % 256 != 0:
        raise ValueError("Binary dump size must be a non-zero multiple of 256 bytes.")
    return tuple(
        AddressDump(
            address=base_address + index, data=data[index * 256 : (index + 1) * 256]
        )
        for index in range(len(data) // 256)
    )


def parse_binary_dump(
    data: bytes, *, base_address: int = 0x50, source: Path | None = None
) -> ParsedEeprom:
    chunks = split_dump_bytes(data, base_address=base_address)
    primary = chunks[0].data
    identity = ModuleIdentity(
        identifier=primary[0],
        identifier_name=IDENTIFIER_NAMES.get(primary[0], f"0x{primary[0]:02x}"),
        vendor_name=_clean_ascii(primary[20:36]),
        part_number=_clean_ascii(primary[40:56]),
        revision=_clean_ascii(primary[56:60]),
        serial_number=_clean_ascii(primary[68:84]),
        date_code=_clean_ascii(primary[84:92]),
    )
    checksums = (
        ChecksumResult(
            name="cc_base",
            stored=primary[63],
            calculated=_checksum(primary[0:63]),
            valid=primary[63] == _checksum(primary[0:63]),
        ),
        ChecksumResult(
            name="cc_ext",
            stored=primary[95],
            calculated=_checksum(primary[64:95]),
            valid=primary[95] == _checksum(primary[64:95]),
        ),
    )
    diagnostics = {}
    if len(chunks) > 1:
        secondary = chunks[1].data
        diagnostics = {
            "monitoring_type": f"0x{secondary[92]:02x}",
            "enhanced_options": f"0x{secondary[93]:02x}",
            "compliance": f"0x{secondary[94]:02x}",
        }

    return ParsedEeprom(
        source=source,
        base_address=base_address,
        layout="per-module" if len(chunks) > 1 else "single-address",
        chunks=chunks,
        identity=identity,
        checksums=checksums,
        looks_like_sfp=primary[0] in IDENTIFIER_NAMES and primary[0] != 0x00,
        diagnostics=diagnostics,
    )


def _checksum(data: bytes) -> int:
    return sum(data) & 0xFF


def _clean_ascii(data: bytes) -> str | None:
    text = data.decode("ascii", errors="ignore").strip().strip("\x00")
    return text or None


def parse_dump(data: bytes, source: Path | None = None) -> ParsedEeprom:
    return parse_binary_dump(data, source=source)
