# Repository Guidelines

## Project Structure & Module Organization

`/sfp.py` is the current CLI entrypoint and main implementation target. Keep new EEPROM, I2C, and parsing logic in small helper modules if the script grows beyond a single file. Use `/docs/` for protocol notes, hardware setup, and session writeups; `/docs/reference/` holds vendor and standards PDFs, and `/docs/_files/` stores images used by the docs. Password and guess data live in `/passwords/` as YAML files.

## Build, Test, and Development Commands

This repository is set up for `uv`.

- `uv sync --dev`: install runtime and development dependencies from `pyproject.toml` and `uv.lock`.
- `uv run python sfp.py`: run the current CLI entrypoint locally.
- `uv run pytest`: run the test suite.
- `uv run ruff check .`: lint Python code.
- `uv run ruff format .`: apply formatting.
- `uv run ty check`: run static type checks.

If hardware-dependent features are added, keep unit tests separate from live-device checks.

## Coding Style & Naming Conventions

Target Python `>=3.14` and prefer standard-library solutions unless a dependency clearly improves the CLI or hardware workflow. Follow `ruff` formatting defaults: 4-space indentation, double quotes, and import sorting handled by the tool. Use `snake_case` for functions, variables, and module names. Keep Click commands verb-first and explicit, for example `scan`, `dump`, `parse`, and `crack`.

## Testing Guidelines

Use `pytest` for all new tests. Place tests under `/tests/` and name files `test_*.py`. Favor fast, isolated tests for EEPROM parsing, naming, and password-selection logic; mock I2C access instead of requiring hardware in CI. Add regression tests for any bug fix or parsing edge case.

## Commit & Pull Request Guidelines

The current history only shows `initial commit` variants, so adopt short, imperative commit messages going forward, such as `Add EEPROM dump filename fallback`. Keep each commit focused. Pull requests should include a brief description, test notes, and any hardware assumptions. Include sample command lines or output when CLI behavior changes.

## Security & Configuration Tips

Do not commit real device dumps, secrets, or personally derived password lists unless they are intentionally shareable. Prefer environment variables for local defaults such as bus paths, and document new hardware requirements in `/docs/reader.md`.
