"""Constants and register map for the Acond heat pump integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "acond_heatpump"
MANUFACTURER: Final = "Acond"
MODEL: Final = "Acond Therm"

CONF_DEVICE_ID: Final = "device_id"
CONF_CIRCUIT2: Final = "circuit2"
CONF_BRINE: Final = "brine"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_DHW_MIN_TEMP: Final = "dhw_min_temp"
CONF_DHW_MAX_TEMP: Final = "dhw_max_temp"

DEFAULT_PORT: Final = 502
DEFAULT_DEVICE_ID: Final = 1
# The heat pump drops back to its own regulation when no Modbus traffic
# arrives within MaxCommDataRefresh (30 s by default), so poll well below it.
DEFAULT_SCAN_INTERVAL: Final = 10
MIN_SCAN_INTERVAL: Final = 5
MAX_SCAN_INTERVAL: Final = 25

# DHW thermostat limits; configurable in the integration options because the
# safe range depends on the heat pump model.
DEFAULT_DHW_MIN_TEMP: Final = 10
DEFAULT_DHW_MAX_TEMP: Final = 46
MIN_DHW_TEMP: Final = 10
MAX_DHW_TEMP: Final = 70

STATIC_URL: Final = "/acond_heatpump"

# Block sizes / layout of the input space (0-based addresses)
BASE_INPUT_COUNT: Final = 18  # 30001..30018, available on every firmware
INPUT_COUNT: Final = 76  # 30001..30076, extended registers probe at startup
HOLDING_COUNT: Final = 12  # 40001..40012

# ---- Input registers (30001 = index 0) ----
IN_T_SET_INDOOR1: Final = 0
IN_T_ACT_INDOOR1: Final = 1
IN_T_SET_INDOOR2: Final = 2
IN_T_ACT_INDOOR2: Final = 3
IN_T_SET_DHW: Final = 4
IN_T_ACT_DHW: Final = 5
IN_STATUS: Final = 6
IN_T_SET_RETURN: Final = 7
IN_T_ACT_RETURN: Final = 8
IN_T_AIR: Final = 9
IN_T_SOLAR: Final = 10
IN_T_POOL: Final = 11
IN_T_SET_POOL: Final = 12
IN_MODE: Final = 13
IN_REGULATION: Final = 14
IN_T_BRINE: Final = 15
IN_HEARTBEAT: Final = 16
IN_T_OUTLET: Final = 17

# ---- Extended input registers (30001 = index 0, big-endian 32-bit word pairs) ----
IN_T_SET_OUTLET: Final = 18  # 30019 T_set_water_outlet
IN_COMP_RPM_MAX: Final = 19  # 30020
IN_ERR_NUMBER: Final = 20  # 30021
IN_ERR_NUMBER_SECMONO: Final = 21  # 30022
IN_ERR_NUMBER_DRIVER: Final = 22  # 30023
IN_COMP_RPM_ACT: Final = 23  # 30024
IN_OB_TC_PWM_MAN: Final = 24  # 30025
IN_OB_TC_MAN_PAN: Final = 25  # 30026
IN_EIPWR_TC: Final = 26  # 30027 electrical input power, W
IN_HEATING_CAP: Final = 27  # 30028 heating capacity, W
IN_COP_HEATING: Final = 28  # 30029 x10
IN_T02_PLC: Final = 29  # 30030
IN_MANUAL_EH: Final = 30  # 30031
IN_SILENT_MODE: Final = 31  # 30032
IN_SILENT_MODE_START: Final = 32  # 30033 minutes of day
IN_SILENT_MODE_STOP: Final = 33  # 30034 minutes of day
IN_TES: Final = 34  # 30035+30036 total energy supplied, x0.1 kWh
IN_EES: Final = 36  # 30037+30038 electrical energy supplied, x0.1 kWh
IN_TED: Final = 38  # 30039 thermal energy today, x0.1 kWh, resets at midnight
IN_EED: Final = 39  # 30040 electrical energy today, x0.1 kWh, resets at midnight
IN_SCOP: Final = 40  # 30041 x10
IN_T_ACT_HP: Final = 41  # 30042 high pressure side
IN_T_ACT_LP: Final = 42  # 30043 low pressure side
IN_THERMAL_POWER: Final = 43  # 30044 nominal capacity class, see THERMAL_POWER
IN_HP_COMPONENT_STATUS: Final = 44  # 30045 bit field
IN_FAN_SPEED_PERCENT: Final = 45  # 30046
IN_EEV_STEPS: Final = 46  # 30047
IN_T_ACT_SUCTION: Final = 47  # 30048
IN_T_ACT_DISCHARGE: Final = 48  # 30049
IN_COMP_HOURS: Final = 49  # 30050+30051 hours
IN_COMP_MIN: Final = 51  # 30052 minutes
IN_FAN_HOURS: Final = 52  # 30053+30054 hours
IN_FAN_MIN: Final = 54  # 30055 minutes
IN_RV_HOURS: Final = 55  # 30056+30057 reversing valve hours
IN_RV_MIN: Final = 57  # 30058 minutes
IN_PUMP_HOURS: Final = 58  # 30059+30060 hours
IN_PUMP_MIN: Final = 60  # 30061 minutes
IN_BIVALENCE1_HOURS: Final = 61  # 30062+30063 hours
IN_BIVALENCE1_MIN: Final = 63  # 30064 minutes
IN_BIVALENCE2_HOURS: Final = 64  # 30065+30066 hours
IN_BIVALENCE2_MIN: Final = 66  # 30067 minutes
IN_RESET_PLC: Final = 67  # 30068
IN_COOLING_ENERGY: Final = 68  # 30069+30070 x0.1 kWh (no sensor - untested)
IN_ECE: Final = 70  # 30071+30072 x0.1 kWh (no sensor - untested)
IN_CED: Final = 72  # 30073 x0.1 kWh, resets at midnight (no sensor - untested)
IN_EECD: Final = 73  # 30074 x0.1 kWh, resets at midnight (no sensor - untested)
IN_COMP_STARTS: Final = 74  # 30075+30076 compressor start count

# ---- Holding registers (40001 = index 0) ----
HR_T_SET_INDOOR1: Final = 0
HR_T_ACT_INDOOR1: Final = 1
HR_T_SET_INDOOR2: Final = 2
HR_T_ACT_INDOOR2: Final = 3
HR_T_SET_DHW: Final = 4
HR_TC_SET: Final = 5
HR_REGULATION: Final = 6
HR_T_SET_RETURN: Final = 7

# ---- TC_status bits (30007) ----
BIT_ON: Final = 0
BIT_RUNNING: Final = 1
BIT_FAULT: Final = 2
BIT_DHW: Final = 3
BIT_CIRC1: Final = 4
BIT_CIRC2: Final = 5
BIT_SOLAR: Final = 6
BIT_POOL: Final = 7
BIT_DEFROST: Final = 8
BIT_AUX: Final = 9
BIT_SUMMER: Final = 10
BIT_BRINE: Final = 11
BIT_COOLING: Final = 12

# ---- TC_set (40006) ----
# Bits 6-8 (solar, pool, summer/winter) are kept when the mode is changed.
TC_SET_KEEP_MASK: Final = 0b1_1100_0000
MODE_WRITE_BITS: Final = {
    "auto": 1 << 0,
    "heat_pump": 1 << 1,
    "backup": 1 << 2,
    "off": 1 << 3,
    "cooling": 1 << 4,
}
# rezim_pan (30014) -> option
MODE_READ: Final = {0: "auto", 1: "heat_pump", 3: "backup", 4: "off", 5: "manual", 6: "cooling"}
MODE_OPTIONS: Final = ["auto", "heat_pump", "backup", "off", "manual", "cooling"]

REGULATION_OPTIONS: Final = ["acondtherm", "equitherm", "manual"]

# 30044 Thermal_Power is a nominal capacity class, not a live measurement
THERMAL_POWER: Final = {1: "12 kW", 2: "5 kW", 6: "20 kW"}
