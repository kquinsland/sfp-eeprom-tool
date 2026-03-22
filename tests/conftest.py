from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _bytes_from_prefix(hex_prefix: str) -> bytes:
    prefix = bytes.fromhex(hex_prefix)
    return prefix + bytes(256 - len(prefix))


@pytest.fixture
def sample_0x50_dump() -> bytes:
    return _bytes_from_prefix(
        "03040710000000000000000667000000"
        "0803001e46494e4953415220434f5250"
        "2e2020200000906546544c5838353731"
        "443342434c2020204120202003520048"
        "001a0000415247324143542020202020"
        "20202020313430343138202068f003eb"
    )


@pytest.fixture
def sample_0x51_dump() -> bytes:
    return _bytes_from_prefix(
        "4e00f3004900f800908871488ca07530"
        "19c807d0189c09c4271009d01f070c5a"
        "271000641f07009e0000000000000000"
        "00000000000000000000000000000000"
        "000000003f8000000000000001000000"
        "0100000001000000010000000000001b"
    )


@pytest.fixture
def sample_module_dump(sample_0x50_dump: bytes, sample_0x51_dump: bytes) -> bytes:
    return sample_0x50_dump + sample_0x51_dump


@pytest.fixture
def repo_root() -> Path:
    return ROOT
