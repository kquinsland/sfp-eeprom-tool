from __future__ import annotations

from collections.abc import Iterator
from itertools import product
from pathlib import Path

from sfp_tool.dump import dump_module
from sfp_tool.eeprom import Transport, attempt_unlock, is_module_unlocked
from sfp_tool.logging import get_logger
from sfp_tool.models import CrackResult, PasswordBytes
from sfp_tool.passwords import format_password, load_dictionary_file


def crack_module(
    *,
    transport: Transport,
    base_address: int,
    dictionary_file: Path,
    brute_force: bool,
    dump_after_crack: bool,
    output_dir: Path,
    explicit_name: str | None,
    per_address: bool,
) -> CrackResult:
    logger = get_logger()
    if is_module_unlocked(transport, base_address=base_address) is True:
        raise RuntimeError(
            "Module is already unlocked. Power-cycle or relock it before cracking."
        )

    dictionary_candidates = load_dictionary_file(dictionary_file)
    logger.debug(
        "crack.dictionary_loaded",
        dictionary_file=str(dictionary_file),
        candidate_count=len(dictionary_candidates),
    )
    attempted = 0
    seen = set(dictionary_candidates)

    for candidate in dictionary_candidates:
        attempted += 1
        logger.debug(
            "crack.password_attempt",
            source="dictionary",
            attempted=attempted,
            password=format_password(candidate),
        )
        result = attempt_unlock(transport, base_address, candidate, verify=True)
        if result.already_unlocked:
            raise RuntimeError(
                "Module became unlocked during cracking. Power-cycle or relock it "
                "before retrying."
            )
        if result.verified:
            return _finalize_crack(
                transport=transport,
                base_address=base_address,
                password=candidate,
                source="dictionary",
                attempted=attempted,
                dump_after_crack=dump_after_crack,
                output_dir=output_dir,
                explicit_name=explicit_name,
                per_address=per_address,
            )

    if brute_force:
        logger.debug("crack.bruteforce_started", skipped=len(seen))
        for candidate in iterate_bruteforce_candidates(seen):
            attempted += 1
            result = attempt_unlock(transport, base_address, candidate, verify=True)
            if result.already_unlocked:
                raise RuntimeError(
                    "Module became unlocked during cracking. Power-cycle or relock it "
                    "before retrying."
                )
            if result.verified:
                return _finalize_crack(
                    transport=transport,
                    base_address=base_address,
                    password=candidate,
                    source="bruteforce",
                    attempted=attempted,
                    dump_after_crack=dump_after_crack,
                    output_dir=output_dir,
                    explicit_name=explicit_name,
                    per_address=per_address,
                )

    raise RuntimeError("Unable to find a working password.")


def iterate_bruteforce_candidates(
    skip: set[PasswordBytes] | None = None,
) -> Iterator[PasswordBytes]:
    skipped = skip or set()
    for candidate in product(range(256), repeat=4):
        if candidate in skipped:
            continue
        yield candidate


def _finalize_crack(
    *,
    transport: Transport,
    base_address: int,
    password: PasswordBytes,
    source: str,
    attempted: int,
    dump_after_crack: bool,
    output_dir: Path,
    explicit_name: str | None,
    per_address: bool,
) -> CrackResult:
    dump_result = None
    if dump_after_crack:
        dump_result = dump_module(
            transport=transport,
            base_address=base_address,
            output_dir=output_dir,
            explicit_name=explicit_name,
            per_address=per_address,
            attempt_unlock=True,
            ignore_failed_unlock=False,
            unlock_password=password,
            password_map_file=Path("passwords/passwords.yaml"),
        )
    return CrackResult(
        password=password,
        source=source,
        attempted=attempted,
        dump_result=dump_result,
    )
