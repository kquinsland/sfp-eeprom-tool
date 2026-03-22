from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha1
from pathlib import Path
from re import sub
from typing import Final

from sfp_tool.eeprom import Transport, read_module_chunks
from sfp_tool.models import AddressDump, DumpResult, ParsedEeprom, PasswordBytes
from sfp_tool.parser import parse_binary_dump
from sfp_tool.unlock import unlock_module

DIAGNOSTIC_DYNAMIC_START: Final[int] = 96
DIAGNOSTIC_DYNAMIC_END: Final[int] = 106


def dump_module(
    *,
    transport: Transport,
    base_address: int,
    output_dir: Path,
    explicit_name: str | None,
    per_address: bool,
    attempt_unlock: bool,
    ignore_failed_unlock: bool,
    unlock_password: PasswordBytes | None,
    password_map_file: Path,
) -> DumpResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    initial_chunks = read_module_chunks(transport, base_address)
    initial_parsed = parse_binary_dump(
        b"".join(chunk.data for chunk in initial_chunks), base_address=base_address
    )

    used_password: PasswordBytes | None = None
    unlock_attempted = False
    unlock_verified: bool | None = None

    if attempt_unlock:
        unlock_result = unlock_module(
            transport=transport,
            base_address=base_address,
            parsed=initial_parsed,
            explicit_password=unlock_password,
            password_map_file=password_map_file,
            verify=not ignore_failed_unlock,
            event_prefix="dump",
        )
        used_password = unlock_result.used_password
        unlock_attempted = unlock_result.attempted
        unlock_verified = unlock_result.verified
        if unlock_verified is False and not ignore_failed_unlock:
            raise RuntimeError("Unlock verification failed.")

    final_chunks = read_module_chunks(transport, base_address)
    parsed = parse_binary_dump(
        b"".join(chunk.data for chunk in final_chunks), base_address=base_address
    )
    paths = write_dump_files(
        chunks=final_chunks,
        parsed=parsed,
        output_dir=output_dir,
        explicit_name=explicit_name,
        per_address=per_address,
        unlock_verified=unlock_verified is True,
    )
    return DumpResult(
        paths=paths,
        parsed=parsed,
        unlock_attempted=unlock_attempted,
        unlock_verified=unlock_verified,
        used_password=used_password,
    )


def write_dump_files(
    *,
    chunks: tuple[AddressDump, ...],
    parsed: ParsedEeprom,
    output_dir: Path,
    explicit_name: str | None,
    per_address: bool,
    unlock_verified: bool,
) -> tuple[Path, ...]:
    stable_hash = _stable_dump_hash(chunks)
    if per_address:
        if explicit_name is not None:
            stem, suffix = _split_name(_sanitize_filename(explicit_name))
        else:
            stem = _sanitize_filename(
                _default_name(parsed, unlock_verified=unlock_verified)
            )
            suffix = ".bin"
        paths: list[Path] = []
        for chunk in chunks:
            hash_suffix = stable_hash if explicit_name is None else None
            file_stem = stem if hash_suffix is None else f"{stem}-{hash_suffix}"
            path = output_dir / f"{file_stem}-0x{chunk.address:02x}{suffix}"
            path.write_bytes(chunk.data)
            paths.append(path)
        return tuple(paths)

    payload = b"".join(chunk.data for chunk in chunks)
    if explicit_name is not None:
        file_name = (
            explicit_name if explicit_name.endswith(".bin") else f"{explicit_name}.bin"
        )
    else:
        base_name = _sanitize_filename(
            _default_name(parsed, unlock_verified=unlock_verified)
        )
        file_name = f"{base_name}-{stable_hash}.bin"
    path = output_dir / file_name
    path.write_bytes(payload)
    return (path,)


def _sanitize_filename(value: str) -> str:
    return sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-") or _timestamp_name()


def _default_name(parsed: ParsedEeprom, *, unlock_verified: bool) -> str:
    model_number = parsed.identity.model_number
    serial_number = parsed.identity.serial_number
    unlock_status = "unlocked" if unlock_verified else "locked"

    if model_number and serial_number:
        return f"{model_number}-{serial_number}-{unlock_status}"
    if model_number:
        return f"{model_number}-{unlock_status}"
    return f"{_timestamp_name()}-{unlock_status}"


def _timestamp_name() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha1_hex(data: bytes) -> str:
    return sha1(data, usedforsecurity=False).hexdigest()


def _stable_dump_hash(chunks: tuple[AddressDump, ...]) -> str:
    if not chunks:
        return _sha1_hex(b"")

    primary_address = chunks[0].address
    stable_bytes = bytearray()
    for chunk in chunks:
        stable_bytes.extend(_stable_chunk_bytes(primary_address, chunk))
    return _sha1_hex(bytes(stable_bytes))


def _stable_chunk_bytes(primary_address: int, chunk: AddressDump) -> bytes:
    # The A2h/0x51 DOM block contains live telemetry at 96:106 which changes
    # across reads. Exclude that window from the filename hash so repeated
    # dumps of the same locked module produce a stable name.
    if (
        chunk.address == primary_address + 1
        and len(chunk.data) >= DIAGNOSTIC_DYNAMIC_END
    ):
        return (
            chunk.data[:DIAGNOSTIC_DYNAMIC_START] + chunk.data[DIAGNOSTIC_DYNAMIC_END:]
        )
    return chunk.data


def _split_name(value: str) -> tuple[str, str]:
    path = Path(value)
    suffix = path.suffix or ".bin"
    stem = path.stem or _timestamp_name()
    return stem, suffix
