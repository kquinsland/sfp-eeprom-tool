from __future__ import annotations

import json

import yaml

from sfp_tool.models import ParsedEeprom


def parsed_to_text(parsed: ParsedEeprom) -> str:
    lines = [
        f"source: {parsed.source if parsed.source is not None else 'n/a'}",
        f"layout: {parsed.layout}",
        f"base_address: 0x{parsed.base_address:02x}",
        f"addresses: {', '.join(f'0x{chunk.address:02x}' for chunk in parsed.chunks)}",
        f"identifier: {parsed.identity.identifier_name} (0x{parsed.identity.identifier:02x})",
        f"vendor: {parsed.identity.vendor_name or 'unknown'}",
        f"model: {parsed.identity.part_number or 'unknown'}",
        f"revision: {parsed.identity.revision or 'unknown'}",
        f"serial: {parsed.identity.serial_number or 'unknown'}",
        f"date_code: {parsed.identity.date_code or 'unknown'}",
    ]
    for checksum in parsed.checksums:
        lines.append(
            f"{checksum.name}: stored=0x{checksum.stored:02x} "
            f"calculated=0x{checksum.calculated:02x} valid={checksum.valid}"
        )
    for key, value in parsed.diagnostics.items():
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


def serialize_parsed(parsed: ParsedEeprom, output_format: str) -> str:
    payload = parsed.to_dict()
    if output_format == "json":
        return json.dumps(payload, indent=2, sort_keys=True)
    if output_format == "yaml":
        return yaml.safe_dump(payload, sort_keys=False)
    raise ValueError(f"Unsupported output format: {output_format}")
