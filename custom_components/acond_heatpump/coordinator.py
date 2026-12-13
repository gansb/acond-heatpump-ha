"""Data update coordinator for the Acond heat pump."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import BASE_INPUT_COUNT, DOMAIN, HOLDING_COUNT, INPUT_COUNT
from .modbus import AcondModbusClient, ModbusError, to_int16

_LOGGER = logging.getLogger(__name__)


@dataclass
class AcondData:
    """Raw register snapshot."""

    inputs: list[int]
    holding: list[int]

    def temp(self, index: int, holding: bool = False) -> float:
        """Temperature (int16 x10) as °C."""
        regs = self.holding if holding else self.inputs
        return to_int16(regs[index]) / 10

    def value32(self, high_index: int) -> int:
        """32-bit value from a big-endian pair of input registers."""
        return (self.inputs[high_index] << 16) | self.inputs[high_index + 1]

    def bit(self, index: int, bit: int) -> bool:
        """Bit of an input register."""
        return bool(self.inputs[index] >> bit & 1)


type AcondConfigEntry = ConfigEntry[AcondCoordinator]


class AcondCoordinator(DataUpdateCoordinator[AcondData]):
    """Polls supported input registers and holding 40001-40012.

    Extended registers (30019+) are probed once at startup, because different
    firmware variants do not expose every register (a missing one answers with
    a Modbus "illegal data address" exception). Polling then reads only the
    contiguous blocks that do exist.
    """

    config_entry: AcondConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: AcondConfigEntry,
        client: AcondModbusClient,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client
        self.supported: frozenset[int] = frozenset(range(BASE_INPUT_COUNT))
        self._ranges: list[tuple[int, int]] = [(0, BASE_INPUT_COUNT)]

    async def async_probe_registers(self) -> None:
        """Discover which input registers exist, once at startup.

        Each extended register is probed individually (one FC4 read, one
        retry). A Modbus exception only means "this firmware does not have
        this register" and is not an error. Raises ModbusError when the base
        block is unreachable, so the integration falls back to its usual
        retry-on-startup behaviour.
        """
        await self.client.read_input_registers(0, BASE_INPUT_COUNT)

        supported: set[int] = set(self.supported)
        for address in range(BASE_INPUT_COUNT, INPUT_COUNT):
            for attempt in (1, 2):
                try:
                    await self.client.read_input_registers(address, 1)
                except ModbusError as err:
                    _LOGGER.debug(
                        "Input %d unavailable (attempt %d): %s", address + 1, attempt, err
                    )
                    continue
                supported.add(address)
                break

        ranges: list[tuple[int, int]] = []
        for address in sorted(supported):
            if ranges and ranges[-1][0] + ranges[-1][1] == address:
                start, count = ranges[-1]
                ranges[-1] = (start, count + 1)
            else:
                ranges.append((address, 1))
        self.supported = frozenset(supported)
        self._ranges = ranges
        _LOGGER.debug("Polling input blocks %s", ranges)

    async def _async_update_data(self) -> AcondData:
        """Read the supported blocks; keep last known values on block errors."""
        inputs = [0] * INPUT_COUNT
        previous = self.data.inputs if self.data else [0] * INPUT_COUNT
        for start, count in self._ranges:
            try:
                inputs[start : start + count] = await self.client.read_input_registers(
                    start, count
                )
            except ModbusError as err:
                _LOGGER.debug(
                    "Keeping last values for input %d-%d: %s",
                    start + 1,
                    start + count,
                    err,
                )
                inputs[start : start + count] = previous[start : start + count]
        holding = await self.client.read_holding_registers(0, HOLDING_COUNT)
        return AcondData(inputs=inputs, holding=holding)

    async def async_write(self, address: int, value: int) -> None:
        """Write a holding register, update the snapshot and refresh."""
        try:
            await self.client.write_register(address, value)
        except ModbusError as err:
            raise HomeAssistantError(f"Write of holding register {address} failed: {err}") from err
        if self.data is not None:
            self.data.holding[address] = value & 0xFFFF
            self.async_update_listeners()
        await self.async_request_refresh()
