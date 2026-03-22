#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

import click

from sfp_tool.config import (
    BASE_ADDRESS_ENVVAR,
    DEFAULT_DICTIONARY_FILE,
    DEFAULT_PASSWORD_MAP_FILE,
    I2C_BUS_ENVVAR,
    LOG_LEVEL_ENVVAR,
    OUTPUT_DIR_ENVVAR,
    coerce_i2c_address,
    coerce_password,
    coerce_python_bool,
    coerce_transport_bus,
    infer_output_format,
    newest_dump_file,
    resolve_output_dir,
)
from sfp_tool.crack import crack_module
from sfp_tool.dump import dump_module
from sfp_tool.eeprom import probe_bus_addresses, scan_modules
from sfp_tool.i2c import I2CTransport
from sfp_tool.logging import (
    DEFAULT_LOG_LEVEL,
    VALID_LOG_LEVELS,
    configure_logging,
    get_logger,
)
from sfp_tool.parser import parse_binary_dump
from sfp_tool.passwords import format_password
from sfp_tool.render import parsed_to_text, serialize_parsed


@click.group()
@click.option(
    "--log-level",
    envvar=LOG_LEVEL_ENVVAR,
    show_envvar=True,
    type=click.Choice(VALID_LOG_LEVELS, case_sensitive=False),
    default=DEFAULT_LOG_LEVEL,
    show_default=True,
    help="Set the logging level.",
)
def cli(log_level: str) -> None:
    configure_logging(log_level)


def transport_factory(bus: int) -> I2CTransport:
    return I2CTransport(bus)


@cli.command()
@click.option(
    "--device",
    "--bus",
    "bus",
    envvar=I2C_BUS_ENVVAR,
    show_envvar=True,
    default="/dev/i2c-1",
    show_default=True,
    callback=coerce_transport_bus,
    help="I2C bus device or bus number.",
)
def scan(bus: int) -> None:
    """Discover likely SFP modules on the configured I2C bus."""

    logger = get_logger()
    with transport_factory(bus) as transport:
        responsive_addresses = probe_bus_addresses(transport)
        modules = scan_modules(transport)

    if responsive_addresses:
        logger.info(
            "scan.addresses",
            responsive_addresses=[
                f"0x{address:02x}" for address in responsive_addresses
            ],
        )

    if not modules:
        logger.info("scan.no_modules_detected")
        return

    for module in modules:
        addresses = [f"0x{address:02x}" for address in module.addresses]
        if module.identity is None:
            logger.info(
                "scan.module_detected",
                base_address=f"0x{module.base_address:02x}",
                addresses=addresses,
                identity="unavailable",
            )
            continue
        logger.info(
            "scan.module_detected",
            base_address=f"0x{module.base_address:02x}",
            addresses=addresses,
            vendor=module.identity.vendor_name or "unknown",
            model=module.identity.part_number or "unknown",
            serial=module.identity.serial_number or "unknown",
        )

    logger.info("scan.completed", module_count=len(modules))


@cli.command()
@click.option(
    "--device",
    "--bus",
    "bus",
    envvar=I2C_BUS_ENVVAR,
    show_envvar=True,
    default="/dev/i2c-1",
    show_default=True,
    callback=coerce_transport_bus,
    help="I2C bus device or bus number.",
)
@click.option(
    "--base-address",
    envvar=BASE_ADDRESS_ENVVAR,
    show_envvar=True,
    default="0x50",
    show_default=True,
    callback=coerce_i2c_address,
    help="Base I2C address for the module.",
)
@click.option(
    "--output-dir",
    envvar=OUTPUT_DIR_ENVVAR,
    show_envvar=True,
    type=click.Path(path_type=Path, file_okay=False),
    default=None,
    help="Directory for binary dump output.",
)
@click.option("--name", type=str, default=None, help="Explicit output name or prefix.")
@click.option(
    "--per-address",
    "per_address",
    is_flag=True,
    help="Write one dump file per module address.",
)
@click.option(
    "--attempt-unlock",
    type=click.BOOL,
    default=True,
    show_default=True,
    callback=coerce_python_bool,
    help="Attempt to unlock before dumping.",
)
@click.option(
    "--ignore-failed-unlock",
    type=click.BOOL,
    default=False,
    show_default=True,
    callback=coerce_python_bool,
    help="Continue dumping even if unlock verification fails.",
)
@click.option(
    "--unlock-password",
    default=None,
    callback=coerce_password,
    help="Explicit password as 4 chars or a YAML-style byte list.",
)
@click.option(
    "--password-map-file",
    type=click.Path(path_type=Path, dir_okay=False),
    default=DEFAULT_PASSWORD_MAP_FILE,
    show_default=True,
    help="Vendor/model to password mapping file.",
)
def dump(
    bus: int,
    base_address: int,
    output_dir: Path | None,
    name: str | None,
    per_address: bool,
    attempt_unlock: bool,
    ignore_failed_unlock: bool,
    unlock_password: tuple[int, int, int, int] | None,
    password_map_file: Path,
) -> None:
    """Dump EEPROM contents from the configured module."""

    logger = get_logger()
    output_directory = resolve_output_dir(output_dir)
    with transport_factory(bus) as transport:
        result = dump_module(
            transport=transport,
            base_address=base_address,
            output_dir=output_directory,
            explicit_name=name,
            per_address=per_address,
            attempt_unlock=attempt_unlock,
            ignore_failed_unlock=ignore_failed_unlock,
            unlock_password=unlock_password,
            password_map_file=password_map_file,
        )

    if result.unlock_attempted:
        logger.info(
            "dump.unlock_attempted",
            password=(
                format_password(result.used_password)
                if result.used_password is not None
                else "n/a"
            ),
            verified=result.unlock_verified,
        )

    logger.info("dump.completed", files=[str(path) for path in result.paths])


@cli.command()
@click.option(
    "--input-file",
    type=click.Path(path_type=Path, dir_okay=False),
    default=None,
    help="Input binary dump file.",
)
@click.option(
    "--output-file",
    type=click.Path(path_type=Path, dir_okay=False),
    default=None,
    help="Optional output file for parsed data.",
)
@click.option(
    "--output-format",
    type=click.Choice(["human", "json", "yaml"]),
    default=None,
    help="Rendering format.",
)
@click.option(
    "--base-address",
    envvar=BASE_ADDRESS_ENVVAR,
    show_envvar=True,
    default="0x50",
    show_default=True,
    callback=coerce_i2c_address,
    help="Base address to assume when splitting concatenated dumps.",
)
@click.option(
    "--default-output-dir",
    envvar=OUTPUT_DIR_ENVVAR,
    show_envvar=True,
    type=click.Path(path_type=Path, file_okay=False),
    default=None,
    help="Directory searched when input-file is omitted.",
)
def parse(
    input_file: Path | None,
    output_file: Path | None,
    output_format: str | None,
    base_address: int,
    default_output_dir: Path | None,
) -> None:
    """Parse an existing binary dump."""

    input_path = input_file or newest_dump_file(resolve_output_dir(default_output_dir))
    effective_format = output_format or infer_output_format(output_file) or "human"
    if (
        output_file is not None
        and output_format is None
        and infer_output_format(output_file) is None
    ):
        raise click.ClickException(
            "Unable to infer output format from the output filename; specify --output-format."
        )

    parsed = parse_binary_dump(
        input_path.read_bytes(), base_address=base_address, source=input_path
    )
    rendered = (
        parsed_to_text(parsed)
        if effective_format == "human"
        else serialize_parsed(parsed, effective_format)
    )

    if output_file is None:
        click.echo(rendered)
        return

    output_file.write_text(rendered, encoding="utf-8")
    click.echo(output_file)


@cli.command()
@click.option(
    "--device",
    "--bus",
    "bus",
    envvar=I2C_BUS_ENVVAR,
    show_envvar=True,
    default="/dev/i2c-1",
    show_default=True,
    callback=coerce_transport_bus,
    help="I2C bus device or bus number.",
)
@click.option(
    "--base-address",
    envvar=BASE_ADDRESS_ENVVAR,
    show_envvar=True,
    default="0x50",
    show_default=True,
    callback=coerce_i2c_address,
    help="Base I2C address for the module.",
)
@click.option(
    "--dictionary-file",
    type=click.Path(path_type=Path, dir_okay=False),
    default=DEFAULT_DICTIONARY_FILE,
    show_default=True,
    help="Dictionary file of candidate passwords.",
)
@click.option(
    "--brute-force",
    type=click.BOOL,
    default=True,
    show_default=True,
    callback=coerce_python_bool,
    help="Continue into brute force after dictionary candidates fail.",
)
@click.option(
    "--dump-after-crack",
    type=click.BOOL,
    default=True,
    show_default=True,
    callback=coerce_python_bool,
    help="Write a dump after finding a password.",
)
@click.option(
    "--output-dir",
    envvar=OUTPUT_DIR_ENVVAR,
    show_envvar=True,
    type=click.Path(path_type=Path, file_okay=False),
    default=None,
    help="Directory for any dump output.",
)
@click.option("--name", type=str, default=None, help="Explicit output name or prefix.")
@click.option(
    "--per-address",
    "per_address",
    is_flag=True,
    help="Write one dump file per module address after cracking.",
)
def crack(
    bus: int,
    base_address: int,
    dictionary_file: Path,
    brute_force: bool,
    dump_after_crack: bool,
    output_dir: Path | None,
    name: str | None,
    per_address: bool,
) -> None:
    """Attempt to discover the unlock password."""

    logger = get_logger()
    output_directory = resolve_output_dir(output_dir)
    with transport_factory(bus) as transport:
        result = crack_module(
            transport=transport,
            base_address=base_address,
            dictionary_file=dictionary_file,
            brute_force=brute_force,
            dump_after_crack=dump_after_crack,
            output_dir=output_directory,
            explicit_name=name,
            per_address=per_address,
        )

    logger.info(
        "crack.password_found",
        password=format_password(result.password),
        source=result.source,
        attempted=result.attempted,
    )
    if result.dump_result is not None:
        logger.info(
            "crack.dump_written",
            files=[str(path) for path in result.dump_result.paths],
        )

    logger.info("crack.completed", source=result.source, attempted=result.attempted)


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
