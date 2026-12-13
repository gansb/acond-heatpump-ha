"""End-to-end tests against the fake heat pump."""

from __future__ import annotations

import pytest
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.acond_heatpump.const import (
    CONF_BRINE,
    CONF_CIRCUIT2,
    CONF_DEVICE_ID,
    CONF_DHW_MAX_TEMP,
    CONF_DHW_MIN_TEMP,
    CONF_SCAN_INTERVAL,
    DOMAIN,
)


def _data(port: int) -> dict:
    return {
        CONF_HOST: "127.0.0.1",
        CONF_PORT: port,
        CONF_DEVICE_ID: 1,
        CONF_SCAN_INTERVAL: 10,
        CONF_CIRCUIT2: False,
        CONF_BRINE: False,
    }


async def _setup(hass: HomeAssistant, port: int) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data=_data(port), unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_config_flow(hass: HomeAssistant, fake_acond) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], _data(fake_acond.port))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Acond (127.0.0.1)"


async def test_config_flow_cannot_connect(hass: HomeAssistant, socket_enabled) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], _data(1))
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_entities(hass: HomeAssistant, fake_acond) -> None:
    await _setup(hass, fake_acond.port)

    s = hass.states.get("sensor.acond_okruh_1_aktualni")
    assert s.state == "20.8"
    assert s.attributes["friendly_name"] == "Acond Circuit 1 actual"
    assert hass.states.get("sensor.acond_venkovni_teplota").state == "-3.5"
    assert hass.states.get("sensor.acond_tuv_aktualni").state == "44.1"
    assert hass.states.get("sensor.acond_vystupni_voda").state == "33.1"
    assert hass.states.get("sensor.acond_rezim").state == "auto"
    assert hass.states.get("sensor.acond_typ_regulace").state == "acondtherm"
    assert hass.states.get("sensor.acond_heartbeat").state == "42"
    # optional entities are not created
    assert hass.states.get("sensor.acond_okruh_2_aktualni") is None
    assert hass.states.get("sensor.acond_solanka") is None

    assert hass.states.get("binary_sensor.acond_kompresor_bezi").state == "on"
    assert hass.states.get("binary_sensor.acond_porucha").state == "off"
    assert hass.states.get("binary_sensor.acond_chlazeni").state == "on"
    assert hass.states.get("binary_sensor.acond_ohrev_tuv").state == "off"

    climate = hass.states.get("climate.acond_okruh_1")
    assert climate.attributes["current_temperature"] == 20.8
    assert climate.attributes["temperature"] == 21.5
    assert climate.attributes["hvac_action"] == "heating"
    assert hass.states.get("climate.acond_tuv").attributes["hvac_action"] == "idle"

    assert hass.states.get("select.acond_rezim_tc").state == "auto"
    assert hass.states.get("select.acond_typ_regulace").state == "acondtherm"
    assert hass.states.get("number.acond_zpatecka_manual").state == "30.0"


async def test_writes(hass: HomeAssistant, fake_acond) -> None:
    await _setup(hass, fake_acond.port)

    await hass.services.async_call(
        "climate", "set_temperature",
        {"entity_id": "climate.acond_okruh_1", "temperature": 22.5}, blocking=True,
    )
    assert fake_acond.writes[-1] == (0, 225)
    assert hass.states.get("climate.acond_okruh_1").attributes["temperature"] == 22.5

    await hass.services.async_call(
        "climate", "set_temperature",
        {"entity_id": "climate.acond_tuv", "temperature": 50}, blocking=False,
    )
    await hass.async_block_till_done()

    # mode keeps summer bit 8, replaces mode bits
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": "select.acond_rezim_tc", "option": "off"}, blocking=True,
    )
    assert fake_acond.writes[-1] == (5, 0b1_0000_1000)

    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": "select.acond_typ_regulace", "option": "equitherm"}, blocking=True,
    )
    assert fake_acond.writes[-1] == (6, 1)

    await hass.services.async_call(
        "number", "set_value",
        {"entity_id": "number.acond_zpatecka_manual", "value": 35.5}, blocking=True,
    )
    assert fake_acond.writes[-1] == (7, 355)


async def test_extended_sensors(hass: HomeAssistant, fake_acond) -> None:
    await _setup(hass, fake_acond.port)

    assert hass.states.get("sensor.acond_vystupni_voda_zadana").state == "20.0"
    assert hass.states.get("sensor.acond_otacky_kompresoru_aktualni").state == "2896"
    assert hass.states.get("sensor.acond_prikon_kompresoru").state == "1941"
    assert hass.states.get("sensor.acond_topny_vykon").state == "8891"
    assert hass.states.get("sensor.acond_cop").state == "4.6"
    assert hass.states.get("sensor.acond_scop").state == "4.1"
    assert hass.states.get("sensor.acond_energie_celkem").state == "7932.2"
    assert hass.states.get("sensor.acond_energie_el").state == "1952.0"
    assert hass.states.get("sensor.acond_energie_ted").state == "43.3"
    assert hass.states.get("sensor.acond_energie_eed").state == "10.2"
    assert hass.states.get("sensor.acond_hodiny_kompresoru").state == "1077"
    assert hass.states.get("sensor.acond_hodiny_ventilatoru").state == "1157"
    assert hass.states.get("sensor.acond_hodiny_cerpadla").state == "2362"
    assert hass.states.get("sensor.acond_otacky_ventilatoru").state == "50"
    assert hass.states.get("sensor.acond_saci_teplota").state == "6.8"
    assert hass.states.get("sensor.acond_vystlacna_teplota").state == "61.1"
    assert hass.states.get("sensor.acond_tichy_rezim_od").state == "1320"
    assert hass.states.get("sensor.acond_pocet_startu").state == "981"
    assert hass.states.get("sensor.acond_stav_komponent").state == "0"
    assert hass.states.get("sensor.acond_trida_vykonu").state == "unknown"
    assert hass.states.get("sensor.acond_energie_chlazeni") is None
    assert hass.states.get("sensor.acond_energie_ece") is None
    assert hass.states.get("sensor.acond_energie_ced") is None
    assert hass.states.get("sensor.acond_energie_eecd") is None
    assert hass.states.get("sensor.acond_otacky_ventilatoru").attributes["unit_of_measurement"] == "%"


async def test_options_add_circuit2(hass: HomeAssistant, fake_acond) -> None:
    entry = await _setup(hass, fake_acond.port)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SCAN_INTERVAL: 15,
            CONF_CIRCUIT2: True,
            CONF_BRINE: True,
            CONF_DHW_MIN_TEMP: 10,
            CONF_DHW_MAX_TEMP: 46,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get("climate.acond_okruh_2") is not None
    assert hass.states.get("sensor.acond_solanka") is not None


async def test_dhw_limits_default(hass: HomeAssistant, fake_acond) -> None:
    await _setup(hass, fake_acond.port)

    assert hass.states.get("climate.acond_tuv").attributes["min_temp"] == 10
    assert hass.states.get("climate.acond_tuv").attributes["max_temp"] == 46

    # Above the max -> the climate service refuses the value
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "climate", "set_temperature",
            {"entity_id": "climate.acond_tuv", "temperature": 60}, blocking=True,
        )


async def test_dhw_limits_from_options(hass: HomeAssistant, fake_acond) -> None:
    entry = await _setup(hass, fake_acond.port)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SCAN_INTERVAL: 10,
            CONF_CIRCUIT2: False,
            CONF_BRINE: False,
            CONF_DHW_MIN_TEMP: 15,
            CONF_DHW_MAX_TEMP: 60,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    climate = hass.states.get("climate.acond_tuv")
    assert climate.attributes["min_temp"] == 15
    assert climate.attributes["max_temp"] == 60

    await hass.services.async_call(
        "climate", "set_temperature",
        {"entity_id": "climate.acond_tuv", "temperature": 55}, blocking=True,
    )
    assert fake_acond.writes[-1] == (4, 550)


async def test_options_invalid_dhw_range(hass: HomeAssistant, fake_acond) -> None:
    entry = await _setup(hass, fake_acond.port)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SCAN_INTERVAL: 10,
            CONF_CIRCUIT2: False,
            CONF_BRINE: False,
            CONF_DHW_MIN_TEMP: 60,
            CONF_DHW_MAX_TEMP: 50,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_dhw_range"}


async def test_firmware_without_extended_registers(hass: HomeAssistant, fake_acond_base_only) -> None:
    entry = await _setup(hass, fake_acond_base_only.port)
    coordinator = entry.runtime_data
    assert list(coordinator._ranges) == [(0, 18)]
    assert 18 not in coordinator.supported

    # base entities still there
    assert hass.states.get("sensor.acond_heartbeat").state == "42"
    assert hass.states.get("climate.acond_tuv") is not None
    # extended entities are not created
    assert hass.states.get("sensor.acond_prikon_kompresoru") is None
    assert hass.states.get("sensor.acond_hodiny_kompresoru") is None
    assert hass.states.get("sensor.acond_pocet_startu") is None


async def test_extended_block_carry_forward(hass: HomeAssistant, fake_acond) -> None:
    entry = await _setup(hass, fake_acond.port)
    assert hass.states.get("sensor.acond_hodiny_kompresoru").state == "1077"

    # the extended block answers with an exception once; last values are kept
    fake_acond.fail_inputs_once = True
    await entry.runtime_data.async_refresh()
    assert hass.states.get("sensor.acond_hodiny_kompresoru").state == "1077"

    # next poll works again
    await entry.runtime_data.async_refresh()
    assert hass.states.get("sensor.acond_hodiny_kompresoru").state == "1077"


async def test_unload(hass: HomeAssistant, fake_acond) -> None:
    entry = await _setup(hass, fake_acond.port)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
