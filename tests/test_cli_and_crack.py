from __future__ import annotations

import re
from pathlib import Path

from click.testing import CliRunner

import sfp
from sfp_tool.crack import crack_module
from sfp_tool.eeprom import probe_bus_addresses
from tests.helpers import FakeTransport, write_dump


def test_parse_command_renders_json(tmp_path: Path) -> None:
    runner = CliRunner()
    dump_path = write_dump(tmp_path / "module.bin")

    result = runner.invoke(
        sfp.cli, ["parse", "--input-file", str(dump_path), "--output-format", "json"]
    )

    assert result.exit_code == 0
    assert '"vendor_name": "FINISAR CORP."' in result.output


def test_scan_command_reports_detected_module(monkeypatch) -> None:
    monkeypatch.setattr(sfp, "transport_factory", lambda _bus: FakeTransport())

    runner = CliRunner()
    result = runner.invoke(sfp.cli, ["scan", "--device", "/dev/i2c-12"])

    assert result.exit_code == 0
    assert "scan.module_detected" in result.output
    assert "0x50" in result.output
    assert "FTLX8571D3BCL" in result.output


def test_help_shows_envvar_mappings() -> None:
    runner = CliRunner()

    root_help = runner.invoke(sfp.cli, ["--help"])
    scan_help = runner.invoke(sfp.cli, ["scan", "--help"])
    dump_help = runner.invoke(sfp.cli, ["dump", "--help"])
    parse_help = runner.invoke(sfp.cli, ["parse", "--help"])

    assert root_help.exit_code == 0
    assert "SFP_LOG_LEVEL" in root_help.output

    assert scan_help.exit_code == 0
    assert "SFP_I2C_BUS" in scan_help.output

    assert dump_help.exit_code == 0
    assert "SFP_I2C_BUS" in dump_help.output
    assert "SFP_I2C_BASE_ADDRESS" in dump_help.output
    assert "SFP_DUMP_OUTPUT_DIR" in dump_help.output

    assert parse_help.exit_code == 0
    assert "SFP_I2C_BASE_ADDRESS" in parse_help.output
    assert "SFP_DUMP_OUTPUT_DIR" in parse_help.output


def test_log_level_flag_is_passed_to_configure_logging(monkeypatch) -> None:
    captured: list[str] = []
    monkeypatch.setattr(sfp, "configure_logging", lambda level: captured.append(level))
    monkeypatch.setattr(sfp, "transport_factory", lambda _bus: FakeTransport())

    runner = CliRunner()
    result = runner.invoke(
        sfp.cli, ["--log-level", "DEBUG", "scan", "--device", "/dev/i2c-12"]
    )

    assert result.exit_code == 0
    assert captured == ["DEBUG"]


def test_log_level_envvar_overrides_default(monkeypatch) -> None:
    captured: list[str] = []
    monkeypatch.setattr(sfp, "configure_logging", lambda level: captured.append(level))
    monkeypatch.setattr(sfp, "transport_factory", lambda _bus: FakeTransport())

    runner = CliRunner()
    result = runner.invoke(
        sfp.cli,
        ["scan", "--device", "/dev/i2c-12"],
        env={"SFP_LOG_LEVEL": "debug"},
    )

    assert result.exit_code == 0
    assert captured == ["DEBUG"]


def test_crack_module_uses_dictionary_and_dumps(tmp_path: Path) -> None:
    result = crack_module(
        transport=FakeTransport(),
        base_address=0x50,
        dictionary_file=Path("passwords/guesses.yaml"),
        brute_force=False,
        dump_after_crack=True,
        output_dir=tmp_path,
        explicit_name="after-crack.bin",
        per_address=False,
    )

    assert result.source == "dictionary"
    assert result.password == (0x30, 0x30, 0x30, 0x30)
    assert result.dump_result is not None
    assert result.dump_result.paths[0].name == "after-crack.bin"


def test_crack_command_logs_structured_output(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(sfp, "transport_factory", lambda _bus: FakeTransport())

    runner = CliRunner()
    result = runner.invoke(
        sfp.cli,
        [
            "crack",
            "--device",
            "/dev/i2c-12",
            "--brute-force",
            "false",
            "--output-dir",
            str(tmp_path),
        ],
    )

    assert result.exit_code == 0
    output = _strip_ansi(result.output)
    assert "crack.password_found" in output
    assert "source=dictionary" in output
    assert "attempted=" in output
    assert "crack.dump_written" in output
    assert "crack.completed" in output


def test_dump_command_warns_when_unlock_was_requested_but_not_attempted(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(sfp, "transport_factory", lambda _bus: FakeTransport())
    password_map_file = tmp_path / "passwords.yaml"
    password_map_file.write_text("version: 1\npasswords: []\n", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(
        sfp.cli,
        [
            "dump",
            "--device",
            "/dev/i2c-12",
            "--attempt-unlock",
            "true",
            "--output-dir",
            str(tmp_path),
            "--password-map-file",
            str(password_map_file),
        ],
    )

    assert result.exit_code == 0
    output = _strip_ansi(result.output)
    assert "dump.unlock_not_attempted" in output
    assert "reason=no_password_candidate_found" in output
    assert "dump.completed" in output


def test_dump_command_logs_password_map_lookup_at_debug(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(sfp, "transport_factory", lambda _bus: FakeTransport())
    password_map_file = tmp_path / "passwords.yaml"
    password_map_file.write_text("version: 1\npasswords: []\n", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(
        sfp.cli,
        [
            "--log-level",
            "DEBUG",
            "dump",
            "--device",
            "/dev/i2c-12",
            "--attempt-unlock",
            "true",
            "--output-dir",
            str(tmp_path),
            "--password-map-file",
            str(password_map_file),
        ],
    )

    assert result.exit_code == 0
    output = _strip_ansi(result.output)
    assert "dump.password_map_loaded" in output
    assert "dump.password_candidates_resolved" in output
    assert "candidate_count=0" in output


def test_probe_bus_addresses_reports_all_responsive_devices() -> None:
    transport = FakeTransport()
    transport.memory[0x60] = bytes(256)

    assert probe_bus_addresses(transport) == (0x50, 0x51, 0x60)


def test_dump_command_does_not_claim_unlock_when_module_is_already_unlocked(
    monkeypatch, tmp_path: Path
) -> None:
    transport = FakeTransport()
    transport.unlocked = True
    monkeypatch.setattr(sfp, "transport_factory", lambda _bus: transport)

    runner = CliRunner()
    result = runner.invoke(
        sfp.cli,
        [
            "--log-level",
            "DEBUG",
            "dump",
            "--device",
            "/dev/i2c-12",
            "--attempt-unlock",
            "true",
            "--output-dir",
            str(tmp_path),
        ],
    )

    assert result.exit_code == 0
    output = _strip_ansi(result.output)
    assert "dump.already_unlocked" in output
    assert "dump.unlock_succeeded" not in output


def _strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)
