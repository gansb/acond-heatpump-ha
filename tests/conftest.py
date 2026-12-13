"""Fixtures: a fake Acond Modbus TCP server."""

from __future__ import annotations

import asyncio
import struct

import pytest

pytest_plugins = ["pytest_homeassistant_custom_component"]


class FakeAcond:
    """Tiny Modbus TCP server with Acond-like register contents."""

    def __init__(self, extended: bool = True) -> None:
        self.extended = extended
        self.fail_inputs_once = False
        self.inputs = [0] * 76
        self.holding = [0] * 12
        # 30001.. values (x10)
        self.inputs[0] = 215  # circuit1 target
        self.inputs[1] = 208  # circuit1 actual
        self.inputs[4] = 460  # DHW target
        self.inputs[5] = 441  # DHW actual
        self.inputs[6] = 0b1_0000_0001_0011  # on, running, circ1, cooling(bit12)
        self.inputs[7] = 300
        self.inputs[8] = 285
        self.inputs[9] = (-35) & 0xFFFF  # -3.5 °C outdoor
        self.inputs[13] = 0  # auto
        self.inputs[14] = 0  # AcondTherm
        self.inputs[16] = 42
        self.inputs[17] = 331
        # extended registers (screenshots 30019-30076)
        self.inputs[18] = 200  # outlet setpoint 20.0 °C
        self.inputs[19] = 2988  # comp rpm max
        self.inputs[23] = 2896  # comp rpm actual
        self.inputs[26] = 1941  # compressor input power, W
        self.inputs[27] = 8891  # heating capacity, W
        self.inputs[28] = 46  # COP x10
        self.inputs[29] = 362  # T02 36.2 °C
        self.inputs[32] = 1320  # silent start 22:00
        self.inputs[33] = 360  # silent stop 06:00
        self.inputs[34], self.inputs[35] = 1, 13786  # TES 79322 -> 7932.2 kWh
        self.inputs[36], self.inputs[37] = 0, 19520  # EES -> 1952.0 kWh
        self.inputs[38] = 433  # TED
        self.inputs[39] = 102  # EED
        self.inputs[40] = 41  # SCOP x10
        self.inputs[41] = 430  # high pressure temp
        self.inputs[42] = (-6) & 0xFFFF  # low pressure temp -0.6 °C
        self.inputs[45] = 50  # fan speed %
        self.inputs[46] = 21  # EEV steps
        self.inputs[47] = 68  # suction 6.8 °C
        self.inputs[48] = 611  # discharge 61.1 °C
        self.inputs[49], self.inputs[50] = 0, 1077  # compressor hours
        self.inputs[51] = 56  # compressor minutes
        self.inputs[52], self.inputs[53] = 0, 1157  # fan hours
        self.inputs[54] = 33
        self.inputs[55], self.inputs[56] = 0, 19  # reversing valve hours
        self.inputs[57] = 42
        self.inputs[58], self.inputs[59] = 0, 2362  # pump hours
        self.inputs[60] = 10
        self.inputs[61], self.inputs[62] = 0, 1  # bivalence 1 hours
        self.inputs[63] = 10
        self.inputs[74], self.inputs[75] = 0, 981  # CSC
        self.holding[0] = 215
        self.holding[4] = 460
        self.holding[5] = 0b1_0000_0001  # summer bit 8 + auto bit 0
        self.writes: list[tuple[int, int]] = []
        self.server: asyncio.Server | None = None
        self.port = 0
        self._writers: set[asyncio.StreamWriter] = set()

    async def start(self) -> None:
        self.server = await asyncio.start_server(self._handle, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]

    async def stop(self) -> None:
        if self.server:
            self.server.close()
            for w in list(self._writers):
                w.close()
            await self.server.wait_closed()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._writers.add(writer)
        try:
            while True:
                header = await reader.readexactly(7)
                tid, _p, length, unit = struct.unpack(">HHHB", header)
                pdu = await reader.readexactly(length - 1)
                fc = pdu[0]
                if fc in (3, 4):
                    addr, count = struct.unpack(">HH", pdu[1:5])
                    regs = self.holding if fc == 3 else self.inputs
                    if fc == 4 and addr >= 18 and not self.extended:
                        # firmware variant without the extended registers
                        resp = bytes([fc | 0x80, 2])
                    elif fc == 4 and self.fail_inputs_once:
                        self.fail_inputs_once = False
                        resp = bytes([fc | 0x80, 4])
                    elif addr + count > len(regs):
                        resp = bytes([fc | 0x80, 2])
                    else:
                        data = regs[addr : addr + count]
                        resp = bytes([fc, count * 2]) + struct.pack(f">{count}H", *data)
                elif fc == 6:
                    addr, value = struct.unpack(">HH", pdu[1:5])
                    self.holding[addr] = value
                    self.writes.append((addr, value))
                    resp = pdu[:5]
                else:
                    resp = bytes([fc | 0x80, 1])
                writer.write(struct.pack(">HHHB", tid, 0, len(resp) + 1, unit) + resp)
                await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            self._writers.discard(writer)
            writer.close()


@pytest.fixture
async def fake_acond(socket_enabled):
    server = FakeAcond()
    await server.start()
    yield server
    await server.stop()


@pytest.fixture
async def fake_acond_base_only(socket_enabled):
    """Firmware variant that does not expose the extended registers (30019+)."""
    server = FakeAcond(extended=False)
    await server.start()
    yield server
    await server.stop()


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield
