"""Sensors (input registers 30001-30076)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import const as c
from .coordinator import AcondConfigEntry, AcondCoordinator, AcondData
from .entity import AcondEntity


@dataclass(frozen=True, kw_only=True)
class AcondSensorDescription(SensorEntityDescription):
    """Sensor description."""

    object_id: str
    value_fn: Callable[[AcondData], float | int | str | None]
    # Input registers this entity depends on; empty = always available
    registers: tuple[int, ...] = ()
    option: str | None = None  # CONF_CIRCUIT2 / CONF_BRINE when optional


def _temp(key: str, object_id: str, index: int, *, measurement: bool = True, option: str | None = None) -> AcondSensorDescription:
    return AcondSensorDescription(
        key=key,
        translation_key=key,
        object_id=object_id,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT if measurement else None,
        suggested_display_precision=1,
        registers=(index,),
        value_fn=lambda d, i=index: d.temp(i),
        option=option,
    )


def _power(key: str, object_id: str, index: int) -> AcondSensorDescription:
    return AcondSensorDescription(
        key=key,
        translation_key=key,
        object_id=object_id,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        registers=(index,),
        value_fn=lambda d, i=index: d.inputs[i],
    )


def _ratio(key: str, object_id: str, index: int) -> AcondSensorDescription:
    """COP / SCOP (x10) without a unit."""
    return AcondSensorDescription(
        key=key,
        translation_key=key,
        object_id=object_id,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        registers=(index,),
        value_fn=lambda d, i=index: d.inputs[i] / 10,
    )


def _raw(key: str, object_id: str, index: int, *, measurement: bool = True, diagnostic: bool = False) -> AcondSensorDescription:
    return AcondSensorDescription(
        key=key,
        translation_key=key,
        object_id=object_id,
        state_class=SensorStateClass.MEASUREMENT if measurement else None,
        entity_category=EntityCategory.DIAGNOSTIC if diagnostic else None,
        registers=(index,),
        value_fn=lambda d, i=index: d.inputs[i],
    )


def _energy32(key: str, object_id: str, index: int) -> AcondSensorDescription:
    """32-bit big-endian value, x0.1 kWh."""
    return AcondSensorDescription(
        key=key,
        translation_key=key,
        object_id=object_id,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
        registers=(index, index + 1),
        value_fn=lambda d, i=index: d.value32(i) / 10,
    )


def _energy_day(key: str, object_id: str, index: int) -> AcondSensorDescription:
    """Daily energy (x0.1 kWh), resets at midnight."""
    return AcondSensorDescription(
        key=key,
        translation_key=key,
        object_id=object_id,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=1,
        registers=(index,),
        value_fn=lambda d, i=index: d.inputs[i] / 10,
    )


def _hours32(key: str, object_id: str, index: int) -> AcondSensorDescription:
    return AcondSensorDescription(
        key=key,
        translation_key=key,
        object_id=object_id,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        registers=(index, index + 1),
        value_fn=lambda d, i=index: d.value32(i),
    )


def _minutes(key: str, object_id: str, index: int) -> AcondSensorDescription:
    return AcondSensorDescription(
        key=key,
        translation_key=key,
        object_id=object_id,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        registers=(index,),
        value_fn=lambda d, i=index: d.inputs[i],
    )


SENSORS: tuple[AcondSensorDescription, ...] = (
    _temp("circuit1_target", "okruh_1_zadana", c.IN_T_SET_INDOOR1, measurement=False),
    _temp("circuit1_actual", "okruh_1_aktualni", c.IN_T_ACT_INDOOR1),
    _temp("circuit2_target", "okruh_2_zadana", c.IN_T_SET_INDOOR2, measurement=False, option=c.CONF_CIRCUIT2),
    _temp("circuit2_actual", "okruh_2_aktualni", c.IN_T_ACT_INDOOR2, option=c.CONF_CIRCUIT2),
    _temp("dhw_target", "tuv_zadana", c.IN_T_SET_DHW, measurement=False),
    _temp("dhw_actual", "tuv_aktualni", c.IN_T_ACT_DHW),
    _temp("return_target", "zpatecka_zadana", c.IN_T_SET_RETURN, measurement=False),
    _temp("return_actual", "zpatecka_aktualni", c.IN_T_ACT_RETURN),
    _temp("outdoor", "venkovni_teplota", c.IN_T_AIR),
    _temp("brine", "solanka", c.IN_T_BRINE, option=c.CONF_BRINE),
    _temp("flow", "vystupni_voda", c.IN_T_OUTLET),
    # ---- Extended registers (30019-30076) ----
    _temp("outlet_set", "vystupni_voda_zadana", c.IN_T_SET_OUTLET, measurement=False),
    _raw("comp_rpm_max", "otacky_kompresoru_max", c.IN_COMP_RPM_MAX),
    _raw("comp_rpm_actual", "otacky_kompresoru_aktualni", c.IN_COMP_RPM_ACT),
    _raw("err_number", "cislo_poruchy", c.IN_ERR_NUMBER, diagnostic=True),
    _raw("err_number_secmono", "cislo_poruchy_secmono", c.IN_ERR_NUMBER_SECMONO, diagnostic=True),
    _raw("err_number_driver", "cislo_poruchy_driver", c.IN_ERR_NUMBER_DRIVER, diagnostic=True),
    _power("eipwr_tc", "prikon_kompresoru", c.IN_EIPWR_TC),
    _power("heating_cap", "topny_vykon", c.IN_HEATING_CAP),
    _ratio("cop_heating", "cop", c.IN_COP_HEATING),
    _temp("t02_plc", "teplota_t02", c.IN_T02_PLC),
    _raw("manual_eh", "manualni_eh", c.IN_MANUAL_EH, diagnostic=True),
    _raw("silent_mode", "tichy_rezim", c.IN_SILENT_MODE, diagnostic=True),
    _minutes("silent_mode_start", "tichy_rezim_od", c.IN_SILENT_MODE_START),
    _minutes("silent_mode_stop", "tichy_rezim_do", c.IN_SILENT_MODE_STOP),
    _energy32("tes", "energie_celkem", c.IN_TES),
    _energy32("ees", "energie_el", c.IN_EES),
    _energy_day("ted", "energie_ted", c.IN_TED),
    _energy_day("eed", "energie_eed", c.IN_EED),
    _ratio("scop", "scop", c.IN_SCOP),
    _temp("hp_temp", "teplota_vysokeho_tlaku", c.IN_T_ACT_HP),
    _temp("lp_temp", "teplota_nizkeho_tlaku", c.IN_T_ACT_LP),
    AcondSensorDescription(
        key="thermal_power",
        translation_key="thermal_power",
        object_id="trida_vykonu",
        registers=(c.IN_THERMAL_POWER,),
        value_fn=lambda d: c.THERMAL_POWER.get(d.inputs[c.IN_THERMAL_POWER]),
    ),
    _raw("hp_component_status", "stav_komponent", c.IN_HP_COMPONENT_STATUS, diagnostic=True),
    AcondSensorDescription(
        key="fan_speed_percent",
        translation_key="fan_speed_percent",
        object_id="otacky_ventilatoru",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        registers=(c.IN_FAN_SPEED_PERCENT,),
        value_fn=lambda d: d.inputs[c.IN_FAN_SPEED_PERCENT],
    ),
    _raw("eev_steps", "kroky_eev", c.IN_EEV_STEPS),
    _temp("suction_temp", "saci_teplota", c.IN_T_ACT_SUCTION),
    _temp("discharge_temp", "vystlacna_teplota", c.IN_T_ACT_DISCHARGE),
    _hours32("compressor_hours", "hodiny_kompresoru", c.IN_COMP_HOURS),
    _minutes("compressor_min", "minuty_kompresoru", c.IN_COMP_MIN),
    _hours32("fan_hours", "hodiny_ventilatoru", c.IN_FAN_HOURS),
    _minutes("fan_min", "minuty_ventilatoru", c.IN_FAN_MIN),
    _hours32("rv_hours", "hodiny_reverzniho_ventilu", c.IN_RV_HOURS),
    _minutes("rv_min", "minuty_reverzniho_ventilu", c.IN_RV_MIN),
    _hours32("pump_hours", "hodiny_cerpadla", c.IN_PUMP_HOURS),
    _minutes("pump_min", "minuty_cerpadla", c.IN_PUMP_MIN),
    _hours32("bivalence_1_hours", "hodiny_bivalence_1", c.IN_BIVALENCE1_HOURS),
    _minutes("bivalence_1_min", "minuty_bivalence_1", c.IN_BIVALENCE1_MIN),
    _hours32("bivalence_2_hours", "hodiny_bivalence_2", c.IN_BIVALENCE2_HOURS),
    _minutes("bivalence_2_min", "minuty_bivalence_2", c.IN_BIVALENCE2_MIN),
    _raw("reset_plc", "reset_plc", c.IN_RESET_PLC, diagnostic=True),
    AcondSensorDescription(
        key="compressor_starts",
        translation_key="compressor_starts",
        object_id="pocet_startu",
        state_class=SensorStateClass.TOTAL_INCREASING,
        registers=(c.IN_COMP_STARTS, c.IN_COMP_STARTS + 1),
        value_fn=lambda d: d.value32(c.IN_COMP_STARTS),
    ),    AcondSensorDescription(
        key="mode",
        translation_key="mode",
        object_id="rezim",
        device_class=SensorDeviceClass.ENUM,
        options=c.MODE_OPTIONS,
        value_fn=lambda d: c.MODE_READ.get(d.inputs[c.IN_MODE]),
    ),
    AcondSensorDescription(
        key="regulation",
        translation_key="regulation",
        object_id="typ_regulace",
        device_class=SensorDeviceClass.ENUM,
        options=c.REGULATION_OPTIONS,
        value_fn=lambda d: c.REGULATION_OPTIONS[d.inputs[c.IN_REGULATION]]
        if d.inputs[c.IN_REGULATION] < len(c.REGULATION_OPTIONS)
        else None,
    ),
    AcondSensorDescription(
        key="status",
        translation_key="status",
        object_id="tc_status",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.inputs[c.IN_STATUS],
    ),
    AcondSensorDescription(
        key="tc_set",
        translation_key="tc_set",
        object_id="tc_set_raw",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.holding[c.HR_TC_SET],
    ),
    AcondSensorDescription(
        key="heartbeat",
        translation_key="heartbeat",
        object_id="heartbeat",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.inputs[c.IN_HEARTBEAT],
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AcondConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = entry.runtime_data
    opts = {**entry.data, **entry.options}
    supported = coordinator.supported
    async_add_entities(
        AcondSensor(coordinator, desc)
        for desc in SENSORS
        if (desc.option is None or opts.get(desc.option))
        and all(r in supported for r in desc.registers)
    )


class AcondSensor(AcondEntity, SensorEntity):
    """Register backed sensor."""

    entity_description: AcondSensorDescription

    def __init__(self, coordinator: AcondCoordinator, description: AcondSensorDescription) -> None:
        super().__init__(coordinator, description.key, description.object_id, "sensor")
        self.entity_description = description

    @property
    def native_value(self) -> float | int | str | None:
        return self.entity_description.value_fn(self.coordinator.data)
