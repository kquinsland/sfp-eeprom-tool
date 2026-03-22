from __future__ import annotations

from contextlib import AbstractContextManager

from smbus2 import SMBus, i2c_msg


class I2CTransport(AbstractContextManager["I2CTransport"]):
    def __init__(self, bus_number: int) -> None:
        self.bus_number = bus_number
        self._bus: SMBus | None = None

    def __enter__(self) -> I2CTransport:
        self._bus = SMBus(self.bus_number)
        return self

    def __exit__(self, *args: object) -> None:
        if self._bus is not None:
            self._bus.close()
            self._bus = None

    @property
    def bus(self) -> SMBus:
        if self._bus is None:
            raise RuntimeError("I2C transport is not open.")
        return self._bus

    def probe(self, address: int) -> bool:
        try:
            read = i2c_msg.read(address, 1)
            self.bus.i2c_rdwr(read)
            return True
        except OSError:
            return False

    def read_block(
        self, address: int, offset: int, length: int, *, chunk_size: int = 16
    ) -> bytes:
        chunks: list[bytes] = []
        remaining = length
        cursor = offset
        while remaining > 0:
            size = min(chunk_size, remaining)
            write = i2c_msg.write(address, [cursor & 0xFF])
            read = i2c_msg.read(address, size)
            self.bus.i2c_rdwr(write, read)
            chunks.append(bytes(read))
            remaining -= size
            cursor += size
        return b"".join(chunks)

    def write_byte(self, address: int, offset: int, value: int) -> None:
        self.bus.write_byte_data(address, offset, value)

    def write_bytes(
        self, address: int, offset: int, values: bytes | tuple[int, ...]
    ) -> None:
        self.bus.write_i2c_block_data(address, offset, list(values))
