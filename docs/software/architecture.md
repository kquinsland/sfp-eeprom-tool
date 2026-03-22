# Proposed Architecture

## design goals

- keep `sfp.py` as the user-facing entrypoint
- separate CLI concerns from EEPROM/I2C logic
- make offline parsing and testing possible without hardware
- centralize unlock and verification behavior so `dump` and `crack` do not drift
- keep the first version focused on common SFP EEPROM behavior while leaving room for bank/page expansion

## module diagram

```mermaid
flowchart TD
    CLI["sfp.py\nClick CLI entrypoint"]
    CFG["sfp_tool/config.py\nCLI/env/default resolution"]
    LOG["sfp_tool/logging.py\nstructlog setup"]
    MODELS["sfp_tool/models.py\nshared dataclasses/types"]
    RENDER["sfp_tool/render.py\nconsole + JSON/YAML output"]

    DUMP["sfp_tool/dump.py\ndump orchestration"]
    CRACK["sfp_tool/crack.py\ncrack orchestration"]
    PARSER["sfp_tool/parser.py\nEEPROM parsing"]
    PASS["sfp_tool/passwords.py\npassword loading/normalization"]
    EEPROM["sfp_tool/eeprom.py\nSFP-specific operations"]
    I2C["sfp_tool/i2c.py\nsmbus2 transport wrapper"]

    FILES["Dump files\npassword YAML\nparsed output"]
    BUS["I2C bus and SFP module"]

    CLI --> CFG
    CLI --> LOG
    CLI --> DUMP
    CLI --> CRACK
    CLI --> PARSER
    CLI --> RENDER

    DUMP --> MODELS
    DUMP --> PARSER
    DUMP --> PASS
    DUMP --> EEPROM
    DUMP --> FILES

    CRACK --> MODELS
    CRACK --> PASS
    CRACK --> EEPROM
    CRACK --> DUMP

    PARSER --> MODELS
    PARSER --> FILES
    PASS --> MODELS
    PASS --> FILES

    EEPROM --> MODELS
    EEPROM --> I2C
    I2C --> BUS
```

## proposed module layout

`sfp.py`

- Click entrypoint and command registration only
- initializes logging and hands off to helper modules

`sfp_tool/config.py`

- resolves settings from CLI options, environment variables, and defaults
- owns precedence rules: CLI > environment > built-in default
- validates common paths and option combinations

`sfp_tool/logging.py`

- configures `structlog`
- maps verbosity flags to log level and renderer choice

`sfp_tool/models.py`

- dataclasses and type aliases shared across the project
- examples: `BusTarget`, `ModuleIdentity`, `DumpRequest`, `DumpResult`, `PasswordCandidate`, `ParsedEeprom`

`sfp_tool/i2c.py`

- low-level transport wrapper around `smbus2`
- probe address, read ranges, write bytes, and page-select helpers
- contains no parsing or CLI-specific behavior

`sfp_tool/eeprom.py`

- SFP-specific hardware operations built on top of `i2c.py`
- read lower/upper pages
- select page/bank
- write password bytes
- verify unlock success
- enumerate the address set for a module

`sfp_tool/parser.py`

- parses binary EEPROM data into structured fields
- derives vendor, model/part number, serial number, revision, checksums, and capability hints
- supports both raw-address dumps and concatenated module dumps

`sfp_tool/passwords.py`

- loads and validates `passwords/passwords.yaml` and `passwords/guesses.yaml`
- normalizes string and byte-list passwords into a single 4-byte internal representation
- provides lookup by parsed vendor/model identity

`sfp_tool/dump.py`

- orchestrates dump flow
- resolves naming, output directory, per-address vs per-module layout, and optional unlock attempts
- writes binary files and returns metadata for user-facing output

`sfp_tool/crack.py`

- orchestrates dictionary-first cracking and optional brute-force fallback
- reports progress and stops on verified success
- can hand off to `dump.py` when `dump_after_crack` is enabled

`sfp_tool/render.py`

- human-readable console rendering
- JSON/YAML serialization for parsed output

## command flow

### `scan`

1. Resolve bus/base-address settings.
2. Probe bus addresses.
3. For likely SFP addresses, read enough EEPROM data to identify vendor/model.
4. Render discovered modules and participating addresses.

### `dump`

1. Resolve bus, base address, naming, output path, and unlock settings.
2. Read baseline EEPROM data from the module.
3. Parse identity fields for naming and password lookup.
4. If unlock is enabled:
   - use explicit password if provided
   - otherwise try the vendor/model mapping file when identity is known
5. Verify unlock unless the user disables failure handling.
6. Read requested addresses/pages.
7. Write either:
   - one file per address, or
   - one module file made by concatenating address dumps in ascending address order
8. Report what was dumped and whether unlock was attempted or skipped.

### `parse`

1. Resolve input file, defaulting to the newest dump in the default dump directory when appropriate.
2. Load the binary payload.
3. Parse EEPROM fields.
4. Render to console or serialize to JSON/YAML output file.

### `crack`

1. Resolve bus/base-address and dictionary settings.
2. Load and normalize dictionary candidates.
3. Try candidates in order, verifying unlock after each attempt.
4. If enabled and still locked, continue brute-force search.
5. On success, report the password and optionally trigger `dump`.

## data and file formats

### binary dumps

- per-address dump: one raw binary file per responsive EEPROM address such as `0x50.bin`
- per-module dump: a concatenated binary stream of the module’s address dumps in ascending address order, matching the clarified behavior in `problem.01.md`

### parsed representation

The internal parsed object should preserve:

- raw source metadata: file path, size, dump layout, participating addresses
- identity fields: vendor, model/part number, revision, serial number, date code
- integrity fields: checksum bytes, calculated checksum values, pass/fail state
- capability hints: which pages/addresses appear present and whether the module looks locked

### password representation

Normalize all passwords to a 4-byte value:

- string input like `0000` becomes the ASCII byte sequence for those characters
- list input like `[0x30, 0x31, 0x32, 0x33]` is used as-is after validation

## dependency expectations

Current dependencies already cover:

- `click`
- `structlog`

Likely additional runtime dependencies:

- `smbus2` for I2C access
- `PyYAML` for password-file loading and YAML parse output

The rest of the implementation should prefer the standard library.

## testing strategy

- parser, rendering, and password normalization should be fully testable offline
- command tests should invoke Click commands with mocked transport objects
- hardware integration should be isolated behind the I2C wrapper so most tests avoid live devices
- a small number of transport contract tests should verify page selection, sequential reads, and unlock verification behavior

## non-goals for the first pass

- full support for every vendor-specific page/bank scheme
- write/modify EEPROM content beyond the unlock writes needed for reading
- a persistent database of observed modules or cracked passwords
