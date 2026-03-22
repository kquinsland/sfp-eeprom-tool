from __future__ import annotations

import json
from importlib import import_module
from pathlib import Path
from typing import cast

import pytest
from click import Command
from click.testing import CliRunner


def _command() -> Command:
    sfp = import_module("sfp")
    if hasattr(sfp, "cli"):
        return cast(Command, sfp.cli)
    return cast(Command, sfp.main)


def _write_dump(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def test_parse_command_emits_json_to_stdout(
    sample_module_dump: bytes,
    tmp_path: Path,
) -> None:
    input_file = tmp_path / "sample.bin"
    _write_dump(input_file, sample_module_dump)

    runner = CliRunner()
    result = runner.invoke(
        _command(),
        ["parse", "--input-file", str(input_file), "--output-format", "json"],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["vendor_name"] == "FINISAR CORP."
    assert payload["vendor_part_number"] == "FTLX8571D3BCL"


def test_parse_command_infers_output_format_from_extension(
    sample_module_dump: bytes,
    tmp_path: Path,
) -> None:
    input_file = tmp_path / "sample.bin"
    output_file = tmp_path / "report.yaml"
    _write_dump(input_file, sample_module_dump)

    runner = CliRunner()
    result = runner.invoke(
        _command(),
        ["parse", "--input-file", str(input_file), "--output-file", str(output_file)],
    )

    assert result.exit_code == 0, result.output
    text = output_file.read_text()
    assert "vendor_name: FINISAR CORP." in text
    assert "vendor_part_number: FTLX8571D3BCL" in text


def test_parse_command_requires_explicit_format_for_ambiguous_output_file(
    sample_module_dump: bytes,
    tmp_path: Path,
) -> None:
    input_file = tmp_path / "sample.bin"
    output_file = tmp_path / "report"
    _write_dump(input_file, sample_module_dump)

    runner = CliRunner()
    result = runner.invoke(
        _command(),
        ["parse", "--input-file", str(input_file), "--output-file", str(output_file)],
    )

    assert result.exit_code != 0
    assert "output format" in result.output.lower()


def test_parse_command_defaults_to_latest_dump_in_default_directory(
    sample_module_dump: bytes,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dump_dir = tmp_path / "bin-dumps"
    older = dump_dir / "2024-06-01T12:00:00Z.bin"
    newer = dump_dir / "2024-06-02T12:00:00Z.bin"
    _write_dump(older, bytes(len(sample_module_dump)))
    _write_dump(newer, sample_module_dump)

    monkeypatch.chdir(tmp_path)

    runner = CliRunner()
    result = runner.invoke(_command(), ["parse", "--output-format", "json"])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["vendor_part_number"] == "FTLX8571D3BCL"
