from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

type PasswordBytes = tuple[int, int, int, int]


@dataclass(frozen=True, slots=True)
class AddressDump:
    address: int
    data: bytes


@dataclass(frozen=True, slots=True)
class ModuleIdentity:
    identifier: int
    identifier_name: str
    vendor_name: str | None
    part_number: str | None
    revision: str | None
    serial_number: str | None
    date_code: str | None

    @property
    def model_number(self) -> str | None:
        return self.part_number


@dataclass(frozen=True, slots=True)
class ChecksumResult:
    name: str
    stored: int
    calculated: int
    valid: bool


@dataclass(frozen=True, slots=True)
class ParsedEeprom:
    source: Path | None
    base_address: int
    layout: str
    chunks: tuple[AddressDump, ...]
    identity: ModuleIdentity
    checksums: tuple[ChecksumResult, ...]
    looks_like_sfp: bool
    diagnostics: dict[str, Any] = field(default_factory=dict)

    @property
    def vendor_name(self) -> str | None:
        return self.identity.vendor_name

    @property
    def vendor_part_number(self) -> str | None:
        return self.identity.part_number

    @property
    def vendor_revision(self) -> str | None:
        return self.identity.revision

    @property
    def vendor_serial_number(self) -> str | None:
        return self.identity.serial_number

    @property
    def identifier(self) -> str:
        return self.identity.identifier_name

    def to_dict(self) -> dict[str, Any]:
        checksum_map = {
            checksum.name.removeprefix("cc_").replace("ext", "extended"): {
                "stored": checksum.stored,
                "calculated": checksum.calculated,
                "valid": checksum.valid,
            }
            for checksum in self.checksums
        }
        return {
            "source": str(self.source) if self.source is not None else None,
            "base_address": f"0x{self.base_address:02x}",
            "layout": self.layout,
            "identifier": self.identifier,
            "vendor_name": self.vendor_name,
            "vendor_part_number": self.vendor_part_number,
            "vendor_revision": self.vendor_revision,
            "vendor_serial_number": self.vendor_serial_number,
            "vendor_date_code": self.identity.date_code,
            "looks_like_sfp": self.looks_like_sfp,
            "addresses": [f"0x{chunk.address:02x}" for chunk in self.chunks],
            "identity": asdict(self.identity),
            "checksums": checksum_map,
            "diagnostics": self.diagnostics,
            "raw_sizes": {
                f"0x{chunk.address:02x}": len(chunk.data) for chunk in self.chunks
            },
        }


@dataclass(frozen=True, slots=True)
class ScannedModule:
    base_address: int
    addresses: tuple[int, ...]
    identity: ModuleIdentity | None


@dataclass(frozen=True, slots=True)
class DumpResult:
    paths: tuple[Path, ...]
    parsed: ParsedEeprom
    unlock_attempted: bool
    unlock_verified: bool | None
    used_password: PasswordBytes | None


@dataclass(frozen=True, slots=True)
class UnlockResult:
    attempted: bool
    verified: bool | None
    password: PasswordBytes
    already_unlocked: bool = False


@dataclass(frozen=True, slots=True)
class UnlockFlowResult:
    attempted: bool
    verified: bool | None
    used_password: PasswordBytes | None
    attempted_count: int
    already_unlocked: bool = False


@dataclass(frozen=True, slots=True)
class CrackResult:
    password: PasswordBytes
    source: str
    attempted: int
    dump_result: DumpResult | None
