from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import cast

import yaml

from sfp_tool.models import ModuleIdentity, PasswordBytes


def parse_password_value(value: object) -> PasswordBytes:
    if isinstance(value, int):
        if not 0 <= value <= 9999:
            raise ValueError("Integer passwords must be in the range 0000-9999.")
        return _coerce_password_bytes(f"{value:04d}".encode("ascii"))
    if (
        isinstance(value, tuple)
        and len(value) == 4
        and all(isinstance(byte, int) for byte in value)
    ):
        return _coerce_password_bytes(cast(Sequence[int], value))
    if isinstance(value, bytes):
        return _coerce_password_bytes(value)
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("["):
            return parse_password_value(yaml.safe_load(stripped))
        encoded = stripped.encode("ascii")
        if len(encoded) != 4:
            raise ValueError("Password strings must be exactly 4 ASCII characters.")
        return _coerce_password_bytes(encoded)
    if isinstance(value, list):
        if len(value) != 4 or not all(isinstance(byte, int) for byte in value):
            raise ValueError("Password lists must contain only integers.")
        return _coerce_password_bytes(cast(Sequence[int], value))
    raise ValueError(f"Unsupported password value: {value!r}")


def load_dictionary_file(path: Path) -> list[PasswordBytes]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    values = payload.get("dictionary", [])
    return _deduplicate(parse_password_value(item) for item in values)


def load_password_map(path: Path) -> dict[str, list[PasswordBytes]]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    resolved: dict[str, list[PasswordBytes]] = {}
    for entry in payload.get("passwords", []):
        if not isinstance(entry, dict) or len(entry) != 1:
            continue
        model_name, details = next(iter(entry.items()))
        if not isinstance(details, list):
            continue
        candidates: list[PasswordBytes] = []
        for detail in details:
            if not isinstance(detail, dict):
                continue
            for raw_password in detail.get("passwords", []):
                candidates.append(parse_password_value(raw_password))
        if candidates:
            resolved[_normalize_lookup_key(str(model_name))] = _deduplicate(candidates)
    return resolved


def lookup_passwords(
    mapping: dict[str, list[PasswordBytes]], identity: ModuleIdentity
) -> list[PasswordBytes]:
    keys = [
        _normalize_lookup_key(identity.part_number or ""),
        _normalize_lookup_key(
            f"{identity.vendor_name or ''}:{identity.part_number or ''}"
        ),
    ]
    for key in keys:
        if key in mapping:
            return mapping[key]
    return []


def format_password(password: PasswordBytes) -> str:
    ascii_candidate = bytes(password)
    if all(32 <= byte <= 126 for byte in ascii_candidate):
        return f"{ascii_candidate.decode('ascii')} ({format_password_hex(password)})"
    return format_password_hex(password)


def format_password_hex(password: PasswordBytes) -> str:
    return "[" + ", ".join(f"0x{byte:02x}" for byte in password) + "]"


def _coerce_password_bytes(values: Sequence[int] | bytes) -> PasswordBytes:
    numbers = tuple(int(value) for value in values)
    if len(numbers) != 4:
        raise ValueError("Passwords must contain exactly 4 bytes.")
    if any(byte < 0 or byte > 0xFF for byte in numbers):
        raise ValueError("Password bytes must be in the range 0x00-0xFF.")
    return numbers  # type: ignore[return-value]


def _normalize_lookup_key(text: str) -> str:
    return " ".join(text.strip().lower().split())


def _deduplicate(values: Iterable[PasswordBytes]) -> list[PasswordBytes]:
    seen: set[PasswordBytes] = set()
    result: list[PasswordBytes] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def normalize_password(value: object) -> bytes:
    return bytes(parse_password_value(value))


def load_dictionary_passwords(path: Path) -> list[bytes]:
    return [bytes(value) for value in load_dictionary_file(path)]


def load_model_passwords(path: Path) -> dict[str, list[bytes]]:
    return {
        key: [bytes(value) for value in values]
        for key, values in load_password_map(path).items()
    }
