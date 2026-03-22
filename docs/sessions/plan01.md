## plan01

### goals

Build a maintainable CLI that can:

- discover SFP-related I2C devices on a bus
- dump EEPROM contents per address or per module
- attempt unlocks from an explicit password or a vendor/model mapping
- parse binary dumps into human-readable, JSON, and YAML output
- crack passwords from a dictionary and optionally brute-force further

### implementation strategy

1. Establish the data model and module boundaries first.
   - Keep `sfp.py` as the entrypoint.
   - Move substantive logic into helper modules so the CLI layer stays thin.
   - Define shared dataclasses/types for module identity, dump layout, password values, and parsed EEPROM content before implementing commands.

2. Implement the offline path first.
   - Add EEPROM parsing for the base pages and enough field extraction to derive vendor, part/model number, serial number, and checksum state.
   - Add file loading plus human-readable, JSON, and YAML rendering.
   - This gives a fast feedback loop without requiring hardware and also provides the metadata needed for dump naming and password lookup.

3. Implement the hardware abstraction next.
   - Add a small I2C transport wrapper around `smbus2`.
   - Support probing addresses, sequential reads, random-address reads, and byte writes needed for page selection and password writes.
   - Keep unlock/check/read behavior centralized so `scan`, `dump`, and `crack` reuse the same primitives.

4. Implement `scan`.
   - Probe the configured bus, detect responsive addresses, and identify likely SFP modules from address presence and readable base EEPROM fields.
   - Present concise console output with enough detail for the user to choose a base address.

5. Implement `dump`.
   - Resolve settings from CLI, environment, and defaults.
   - Read the module layout, optionally attempt unlock, verify unlock unless explicitly told not to, and write either one file per address or one concatenated file per module.
   - Use parsed metadata for default file naming and fall back to a timestamp when metadata is insufficient.

6. Implement password loading and lookup.
   - Normalize passwords from YAML mapping files and dictionary files into a common internal format.
   - Support both string-style passwords like `0000` and explicit byte-list forms like `[0x30, 0x31, 0x32, 0x33]`.

7. Implement `crack`.
   - Try the dictionary file first.
   - If enabled and needed, continue into bounded brute-force iteration over the remaining password space.
   - Reuse the same unlock verification logic as `dump`.
   - If a password is found, optionally trigger an unlocked dump using the same dump pipeline.

8. Tighten usability and diagnostics.
   - Add `structlog` configuration, verbosity flags, and clear error messages.
   - Make command output explicit about what was attempted, which password source was used, whether unlock verification was skipped, and where files were written.

9. Add tests alongside each phase.
   - Parser tests for field extraction, checksum handling, and naming fallback.
   - Password normalization and lookup tests.
   - CLI/config resolution tests, especially CLI-over-environment precedence.
   - Mocked transport tests for scanning, dumping, unlock success/failure, and crack flow.

10. Run project hygiene before closing the implementation.
   - `uv run pytest`
   - `uv run ruff check .`
   - `uv run ruff format .`
   - `uv run ty check`

### milestones

#### milestone 1: offline foundation

- helper modules created
- parser implemented
- `parse` command working
- tests for parsing and output formats passing

#### milestone 2: bus access and scanning

- I2C transport wrapper implemented
- `scan` command working with mocked coverage
- logging and config resolution in place

#### milestone 3: dumping and unlock

- dump naming/output behavior implemented
- explicit password and mapping-file unlock paths implemented
- unlock verification and ignore-failure behavior implemented

#### milestone 4: cracking

- dictionary-first cracking implemented
- optional brute-force fallback implemented
- optional dump-after-crack flow implemented

### key risks

- Real modules may vary in page/bank behavior beyond the minimal flow described in `docs/theory.md`, so the first implementation should target the common 0x50/0x51 path and make page walking extensible.
- YAML input files are not currently normalized into a simple schema, so the loader should be defensive and validate input early.
- Brute force can be extremely slow, so the command should make progress and mode choice obvious to the user.
