from __future__ import annotations

from pathlib import Path

import click

from sfp_tool.models import PasswordBytes
from sfp_tool.passwords import parse_password_value

I2C_BUS_ENVVAR = "SFP_I2C_BUS"
BASE_ADDRESS_ENVVAR = "SFP_I2C_BASE_ADDRESS"
OUTPUT_DIR_ENVVAR = "SFP_DUMP_OUTPUT_DIR"
LOG_LEVEL_ENVVAR = "SFP_LOG_LEVEL"

DEFAULT_BASE_ADDRESS = 0x50
DEFAULT_OUTPUT_DIR_NAME = "bin-dumps"
DEFAULT_PASSWORD_MAP_FILE = Path("passwords/passwords.yaml")
DEFAULT_DICTIONARY_FILE = Path("passwords/guesses.yaml")


def parse_transport_bus(value: str | int) -> int:
    if isinstance(value, int):
        return value
    text = value.strip()
    if text.isdigit():
        return int(text)
    if text.startswith("/dev/i2c-"):
        suffix = text.removeprefix("/dev/i2c-")
        if suffix.isdigit():
            return int(suffix)
    raise ValueError(f"Unsupported I2C bus value: {value}")


def parse_i2c_address(value: str | int) -> int:
    if isinstance(value, int):
        return value
    text = value.strip().lower()
    base = 16 if text.startswith("0x") else 10
    result = int(text, base)
    if not 0x03 <= result <= 0x77:
        raise ValueError(f"I2C address out of range: {value}")
    return result


def resolve_output_dir(output_dir: Path | None) -> Path:
    return output_dir or Path.cwd() / DEFAULT_OUTPUT_DIR_NAME


def newest_dump_file(output_dir: Path) -> Path:
    if not output_dir.exists():
        raise click.ClickException(f"Dump directory does not exist: {output_dir}")
    candidates = sorted(
        (path for path in output_dir.iterdir() if path.is_file()),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise click.ClickException(f"No dump files found in: {output_dir}")
    return candidates[0]


def infer_output_format(output_file: Path | None) -> str | None:
    if output_file is None:
        return None
    suffix = output_file.suffix.lower()
    if suffix == ".json":
        return "json"
    if suffix in {".yaml", ".yml"}:
        return "yaml"
    if suffix in {".txt", ".out"}:
        return "human"
    return None


def coerce_transport_bus(
    _ctx: click.Context, _param: click.Parameter, value: str | int
) -> int:
    try:
        return parse_transport_bus(value)
    except ValueError as exc:
        raise click.BadParameter(str(exc)) from exc


def coerce_i2c_address(
    _ctx: click.Context, _param: click.Parameter, value: str | int
) -> int:
    try:
        return parse_i2c_address(value)
    except ValueError as exc:
        raise click.BadParameter(str(exc)) from exc


def coerce_password(
    _ctx: click.Context, _param: click.Parameter, value: str | None
) -> PasswordBytes | None:
    if value is None:
        return None
    try:
        return parse_password_value(value)
    except ValueError as exc:
        raise click.BadParameter(str(exc)) from exc


def coerce_python_bool(
    _ctx: click.Context, _param: click.Parameter, value: bool
) -> bool:
    return bool(value)
