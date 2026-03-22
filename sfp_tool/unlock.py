from __future__ import annotations

from pathlib import Path

from sfp_tool.eeprom import Transport, attempt_unlock, is_module_unlocked
from sfp_tool.logging import get_logger
from sfp_tool.models import ParsedEeprom, PasswordBytes, UnlockFlowResult
from sfp_tool.passwords import format_password, load_password_map, lookup_passwords


def unlock_module(
    *,
    transport: Transport,
    base_address: int,
    parsed: ParsedEeprom,
    explicit_password: PasswordBytes | None,
    password_map_file: Path,
    verify: bool,
    event_prefix: str,
) -> UnlockFlowResult:
    logger = get_logger()
    if verify:
        unlocked = is_module_unlocked(transport, base_address=base_address)
        if unlocked is True:
            logger.warning(f"{event_prefix}.already_unlocked")
            return UnlockFlowResult(
                attempted=False,
                verified=None,
                used_password=None,
                attempted_count=0,
                already_unlocked=True,
            )

    candidates, source = _resolve_unlock_candidates(
        parsed=parsed,
        explicit_password=explicit_password,
        password_map_file=password_map_file,
        event_prefix=event_prefix,
    )
    if not candidates or source is None:
        return UnlockFlowResult(
            attempted=False,
            verified=None,
            used_password=None,
            attempted_count=0,
            already_unlocked=False,
        )

    for attempt_number, candidate in enumerate(candidates, start=1):
        logger.debug(
            f"{event_prefix}.unlock_candidate_selected",
            source=source,
            password=format_password(candidate),
            attempt=attempt_number,
            candidate_count=len(candidates),
        )
        logger.debug(
            f"{event_prefix}.unlock_attempt_started",
            password=format_password(candidate),
            verify=verify,
            attempt=attempt_number,
            candidate_count=len(candidates),
        )
        result = attempt_unlock(transport, base_address, candidate, verify=verify)
        if result.verified is True:
            logger.info(
                f"{event_prefix}.unlock_succeeded", password=format_password(candidate)
            )
            return UnlockFlowResult(
                attempted=True,
                verified=True,
                used_password=candidate,
                attempted_count=attempt_number,
                already_unlocked=False,
            )
        if result.verified is None:
            logger.warning(
                f"{event_prefix}.unlock_unverified",
                password=format_password(candidate),
                reason=(
                    "already_unlocked"
                    if result.already_unlocked
                    else "verification_skipped"
                ),
            )
            return UnlockFlowResult(
                attempted=result.attempted,
                verified=None,
                used_password=candidate if result.attempted else None,
                attempted_count=attempt_number,
                already_unlocked=result.already_unlocked,
            )
        logger.warning(
            f"{event_prefix}.unlock_failed",
            password=format_password(candidate),
            attempt=attempt_number,
            candidate_count=len(candidates),
        )

    return UnlockFlowResult(
        attempted=True,
        verified=False,
        used_password=candidates[-1],
        attempted_count=len(candidates),
        already_unlocked=False,
    )


def _resolve_unlock_candidates(
    *,
    parsed: ParsedEeprom,
    explicit_password: PasswordBytes | None,
    password_map_file: Path,
    event_prefix: str,
) -> tuple[list[PasswordBytes], str | None]:
    logger = get_logger()
    if explicit_password is not None:
        return [explicit_password], "cli"

    if not password_map_file.exists():
        logger.warning(
            f"{event_prefix}.unlock_not_attempted",
            reason="password_map_file_missing",
            password_map_file=str(password_map_file),
        )
        return [], None

    mapping = load_password_map(password_map_file)
    logger.debug(
        f"{event_prefix}.password_map_loaded",
        password_map_file=str(password_map_file),
        entry_count=len(mapping),
    )
    candidates = lookup_passwords(mapping, parsed.identity)
    logger.debug(
        f"{event_prefix}.password_candidates_resolved",
        password_map_file=str(password_map_file),
        vendor=parsed.identity.vendor_name or "unknown",
        model=parsed.identity.part_number or "unknown",
        candidate_count=len(candidates),
    )
    if not candidates:
        logger.warning(
            f"{event_prefix}.unlock_not_attempted",
            reason="no_password_candidate_found",
            password_map_file=str(password_map_file),
            vendor=parsed.identity.vendor_name or "unknown",
            model=parsed.identity.part_number or "unknown",
        )
        return [], None
    return candidates, "password_map"
