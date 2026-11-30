"""Constants for Heishamon by Lutarym."""

import re

DOMAIN = "heishamon_lutarym"

CONF_HOST = "host"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_UPDATE_INTERVAL = "update_interval"
CONF_LISTENING_ONLY = "listening_only"
CONF_STABILIZE = "stabilize"
CONF_STABILIZE_COUNT = "stabilize_count"
# Optionaler externer Strommesser (etwa Shelly PM) fuer den gemessenen COP
CONF_POWER_ENTITY = "power_entity"
# Warmwasser zur waermsten Tageszeit
CONF_WEATHER_ENTITY = "weather_entity"
CONF_DHW_MAX_MINUTES = "dhw_max_minutes"
DEFAULT_DHW_MAX_MINUTES = 120
CONF_GRID_ENTITY = "grid_entity"
CONF_PRICE = "electricity_price"
DEFAULT_PRICE = 0.0
CONF_DHW_WINDOW_START = "dhw_window_start"
CONF_DHW_WINDOW_END = "dhw_window_end"
DEFAULT_DHW_WINDOW_START = 11
DEFAULT_DHW_WINDOW_END = 17
# SG-Ready: zwei Entities, die die Kontakte des Wechselrichters oder
# Energiemanagers abbilden (an = Kontakt geschlossen). Leer = aus.
CONF_SG_CONTACT_1 = "sg_ready_contact_1"
CONF_SG_CONTACT_2 = "sg_ready_contact_2"

# Legionellenschutz: Abstand zwischen zwei Sterilisationen in Tagen
DEFAULT_LEGIONELLA_DAYS = 7
MIN_LEGIONELLA_DAYS = 1
MAX_LEGIONELLA_DAYS = 30

# Standardtakt. HeishaMon fragt die Waermepumpe selbst etwa alle fuenf
# Sekunden ab, schneller liefert sie keine neuen Werte.
DEFAULT_UPDATE_INTERVAL = 5
MIN_UPDATE_INTERVAL = 1
MAX_UPDATE_INTERVAL = 300
DEFAULT_LISTENING_ONLY = True

# Temperaturen liefert die Waermepumpe nur ganzzahlig. Liegt der echte
# Wert zwischen zwei Gradschritten, springt die Anzeige staendig hin und
# her. Ein neuer Wert wird deshalb erst uebernommen, wenn er mehrfach
# hintereinander gemeldet wurde. Die Aufloesung bleibt dabei erhalten,
# es wird nichts gemittelt und nichts erfunden.
DEFAULT_STABILIZE = True
DEFAULT_STABILIZE_COUNT = 3
MIN_STABILIZE_COUNT = 2
MAX_STABILIZE_COUNT = 20

# Topic-Namen 1:1 aus HeishaMon decode.h (Firmware-Quellcode).
# "numeric": False bei den beiden Textwerten TOP44 (Error) und TOP92 (Heat_Pump_Model).
HEISHAMON_TOPICS = {
    "TOP0": {"name": "Heatpump_State", "type": "sensor", "unit": None, "icon": "mdi:power", "device_class": None, "numeric": True},
    "TOP1": {"name": "Pump_Flow", "type": "sensor", "unit": "l/min", "icon": "mdi:water", "device_class": None, "numeric": True},
    "TOP2": {"name": "Force_DHW_State", "type": "sensor", "unit": None, "icon": "mdi:water-boiler", "device_class": None, "numeric": True},
    "TOP3": {"name": "Quiet_Mode_Schedule", "type": "sensor", "unit": None, "icon": "mdi:volume-mute", "device_class": None, "numeric": True},
    "TOP4": {"name": "Operating_Mode_State", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP5": {"name": "Main_Inlet_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP6": {"name": "Main_Outlet_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP7": {"name": "Main_Target_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP8": {"name": "Compressor_Freq", "type": "sensor", "unit": "Hz", "icon": "mdi:sine-wave", "device_class": None, "numeric": True},
    "TOP9": {"name": "DHW_Target_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP10": {"name": "DHW_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP11": {"name": "Operations_Hours", "type": "sensor", "unit": "h", "icon": "mdi:clock", "device_class": None, "numeric": True, "state_class": "total_increasing"},
    "TOP12": {"name": "Operations_Counter", "type": "sensor", "unit": None, "icon": "mdi:counter", "device_class": None, "numeric": True, "state_class": "total_increasing"},
    "TOP13": {"name": "Main_Schedule_State", "type": "sensor", "unit": None, "icon": "mdi:calendar", "device_class": None, "numeric": True},
    "TOP14": {"name": "Outside_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP15": {"name": "Heat_Power_Production", "type": "sensor", "unit": "W", "icon": "mdi:flash", "device_class": "power", "numeric": True},
    "TOP16": {"name": "Heat_Power_Consumption", "type": "sensor", "unit": "W", "icon": "mdi:flash", "device_class": "power", "numeric": True},
    "TOP17": {"name": "Powerful_Mode_Time", "type": "sensor", "unit": "min", "icon": "mdi:timer", "device_class": None, "numeric": True},
    "TOP18": {"name": "Quiet_Mode_Level", "type": "sensor", "unit": None, "icon": "mdi:volume-mute", "device_class": None, "numeric": True},
    "TOP19": {"name": "Holiday_Mode_State", "type": "sensor", "unit": None, "icon": "mdi:beach", "device_class": None, "numeric": True},
    "TOP20": {"name": "ThreeWay_Valve_State", "type": "sensor", "unit": None, "icon": "mdi:valve", "device_class": None, "numeric": True},
    "TOP21": {"name": "Outside_Pipe_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP22": {"name": "DHW_Heat_Delta", "type": "sensor", "unit": "K", "icon": "mdi:delta", "device_class": None, "numeric": True},
    "TOP23": {"name": "Heat_Delta", "type": "sensor", "unit": "K", "icon": "mdi:delta", "device_class": None, "numeric": True},
    "TOP24": {"name": "Cool_Delta", "type": "sensor", "unit": "K", "icon": "mdi:delta", "device_class": None, "numeric": True},
    "TOP25": {"name": "DHW_Holiday_Shift_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP26": {"name": "Defrosting_State", "type": "sensor", "unit": None, "icon": "mdi:snowflake", "device_class": None, "numeric": True},
    "TOP27": {"name": "Z1_Heat_Request_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP28": {"name": "Z1_Cool_Request_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP29": {"name": "Z1_Heat_Curve_Target_High_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP30": {"name": "Z1_Heat_Curve_Target_Low_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP31": {"name": "Z1_Heat_Curve_Outside_High_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP32": {"name": "Z1_Heat_Curve_Outside_Low_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP33": {"name": "Room_Thermostat_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP34": {"name": "Z2_Heat_Request_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP35": {"name": "Z2_Cool_Request_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP36": {"name": "Z1_Water_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP37": {"name": "Z2_Water_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP38": {"name": "Cool_Power_Production", "type": "sensor", "unit": "W", "icon": "mdi:flash", "device_class": "power", "numeric": True},
    "TOP39": {"name": "Cool_Power_Consumption", "type": "sensor", "unit": "W", "icon": "mdi:flash", "device_class": "power", "numeric": True},
    "TOP40": {"name": "DHW_Power_Production", "type": "sensor", "unit": "W", "icon": "mdi:flash", "device_class": "power", "numeric": True},
    "TOP41": {"name": "DHW_Power_Consumption", "type": "sensor", "unit": "W", "icon": "mdi:flash", "device_class": "power", "numeric": True},
    "TOP42": {"name": "Z1_Water_Target_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP43": {"name": "Z2_Water_Target_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP44": {"name": "Error", "type": "sensor", "unit": None, "icon": "mdi:alert", "device_class": None, "numeric": False},
    "TOP45": {"name": "Room_Holiday_Shift_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP46": {"name": "Buffer_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP47": {"name": "Solar_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP48": {"name": "Pool_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP49": {"name": "Main_Hex_Outlet_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP50": {"name": "Discharge_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP51": {"name": "Inside_Pipe_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP52": {"name": "Defrost_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP53": {"name": "Eva_Outlet_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP54": {"name": "Bypass_Outlet_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP55": {"name": "Ipm_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP56": {"name": "Z1_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP57": {"name": "Z2_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP58": {"name": "DHW_Heater_State", "type": "sensor", "unit": None, "icon": "mdi:water-boiler", "device_class": None, "numeric": True},
    "TOP59": {"name": "Room_Heater_State", "type": "sensor", "unit": None, "icon": "mdi:radiator", "device_class": None, "numeric": True},
    "TOP60": {"name": "Internal_Heater_State", "type": "sensor", "unit": None, "icon": "mdi:radiator", "device_class": None, "numeric": True},
    "TOP61": {"name": "External_Heater_State", "type": "sensor", "unit": None, "icon": "mdi:radiator", "device_class": None, "numeric": True},
    "TOP62": {"name": "Fan1_Motor_Speed", "type": "sensor", "unit": "U/min", "icon": "mdi:fan", "device_class": None, "numeric": True},
    "TOP63": {"name": "Fan2_Motor_Speed", "type": "sensor", "unit": "U/min", "icon": "mdi:fan", "device_class": None, "numeric": True},
    "TOP64": {"name": "High_Pressure", "type": "sensor", "unit": "kgf/cm²", "icon": "mdi:gauge", "device_class": None, "numeric": True},
    "TOP65": {"name": "Pump_Speed", "type": "sensor", "unit": "U/min", "icon": "mdi:pump", "device_class": None, "numeric": True},
    "TOP66": {"name": "Low_Pressure", "type": "sensor", "unit": "kgf/cm²", "icon": "mdi:gauge", "device_class": None, "numeric": True},
    "TOP67": {"name": "Compressor_Current", "type": "sensor", "unit": "A", "icon": "mdi:flash", "device_class": "current", "numeric": True},
    "TOP68": {"name": "Force_Heater_State", "type": "sensor", "unit": None, "icon": "mdi:radiator", "device_class": None, "numeric": True},
    "TOP69": {"name": "Sterilization_State", "type": "sensor", "unit": None, "icon": "mdi:water-boiler", "device_class": None, "numeric": True},
    "TOP70": {"name": "Sterilization_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP71": {"name": "Sterilization_Max_Time", "type": "sensor", "unit": "min", "icon": "mdi:timer", "device_class": None, "numeric": True},
    "TOP72": {"name": "Z1_Cool_Curve_Target_High_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP73": {"name": "Z1_Cool_Curve_Target_Low_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP74": {"name": "Z1_Cool_Curve_Outside_High_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP75": {"name": "Z1_Cool_Curve_Outside_Low_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP76": {"name": "Heating_Mode", "type": "sensor", "unit": None, "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP77": {"name": "Heating_Off_Outdoor_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP78": {"name": "Heater_On_Outdoor_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP79": {"name": "Heat_To_Cool_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP80": {"name": "Cool_To_Heat_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP81": {"name": "Cooling_Mode", "type": "sensor", "unit": None, "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP82": {"name": "Z2_Heat_Curve_Target_High_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP83": {"name": "Z2_Heat_Curve_Target_Low_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP84": {"name": "Z2_Heat_Curve_Outside_High_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP85": {"name": "Z2_Heat_Curve_Outside_Low_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP86": {"name": "Z2_Cool_Curve_Target_High_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP87": {"name": "Z2_Cool_Curve_Target_Low_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP88": {"name": "Z2_Cool_Curve_Outside_High_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP89": {"name": "Z2_Cool_Curve_Outside_Low_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP90": {"name": "Room_Heater_Operations_Hours", "type": "sensor", "unit": "h", "icon": "mdi:clock", "device_class": None, "numeric": True, "state_class": "total_increasing"},
    "TOP91": {"name": "DHW_Heater_Operations_Hours", "type": "sensor", "unit": "h", "icon": "mdi:clock", "device_class": None, "numeric": True, "state_class": "total_increasing"},
    "TOP92": {"name": "Heat_Pump_Model", "type": "sensor", "unit": None, "icon": "mdi:information", "device_class": None, "numeric": False},
    "TOP93": {"name": "Pump_Duty", "type": "sensor", "unit": "%", "icon": "mdi:percent", "device_class": None, "numeric": True},
    "TOP94": {"name": "Zones_State", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP95": {"name": "Max_Pump_Duty", "type": "sensor", "unit": "%", "icon": "mdi:percent", "device_class": None, "numeric": True},
    "TOP96": {"name": "Heater_Delay_Time", "type": "sensor", "unit": "min", "icon": "mdi:timer", "device_class": None, "numeric": True},
    "TOP97": {"name": "Heater_Start_Delta", "type": "sensor", "unit": "K", "icon": "mdi:delta", "device_class": None, "numeric": True},
    "TOP98": {"name": "Heater_Stop_Delta", "type": "sensor", "unit": "K", "icon": "mdi:delta", "device_class": None, "numeric": True},
    "TOP99": {"name": "Buffer_Installed", "type": "sensor", "unit": None, "icon": "mdi:database", "device_class": None, "numeric": True},
    "TOP100": {"name": "DHW_Installed", "type": "sensor", "unit": None, "icon": "mdi:database", "device_class": None, "numeric": True},
    "TOP101": {"name": "Solar_Mode", "type": "sensor", "unit": None, "icon": "mdi:solar-panel", "device_class": None, "numeric": True},
    "TOP102": {"name": "Solar_On_Delta", "type": "sensor", "unit": "K", "icon": "mdi:delta", "device_class": None, "numeric": True},
    "TOP103": {"name": "Solar_Off_Delta", "type": "sensor", "unit": "K", "icon": "mdi:delta", "device_class": None, "numeric": True},
    "TOP104": {"name": "Solar_Frost_Protection", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP105": {"name": "Solar_High_Limit", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP106": {"name": "Pump_Flowrate_Mode", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP107": {"name": "Liquid_Type", "type": "sensor", "unit": None, "icon": "mdi:water", "device_class": None, "numeric": True},
    "TOP108": {"name": "Alt_External_Sensor", "type": "sensor", "unit": None, "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP109": {"name": "Anti_Freeze_Mode", "type": "sensor", "unit": None, "icon": "mdi:snowflake", "device_class": None, "numeric": True},
    "TOP110": {"name": "Optional_PCB", "type": "sensor", "unit": None, "icon": "mdi:circuit-board", "device_class": None, "numeric": True},
    "TOP111": {"name": "Z1_Sensor_Settings", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP112": {"name": "Z2_Sensor_Settings", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP113": {"name": "Buffer_Tank_Delta", "type": "sensor", "unit": "K", "icon": "mdi:delta", "device_class": None, "numeric": True},
    "TOP114": {"name": "External_Pad_Heater", "type": "sensor", "unit": None, "icon": "mdi:radiator", "device_class": None, "numeric": True},
    "TOP115": {"name": "Water_Pressure", "type": "sensor", "unit": "bar", "icon": "mdi:gauge", "device_class": None, "numeric": True},
    "TOP116": {"name": "Second_Inlet_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP117": {"name": "Economizer_Outlet_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP118": {"name": "Second_Room_Thermostat_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": "temperature", "numeric": True},
    "TOP119": {"name": "External_Control", "type": "sensor", "unit": None, "icon": "mdi:remote", "device_class": None, "numeric": True},
    "TOP120": {"name": "External_Heat_Cool_Control", "type": "sensor", "unit": None, "icon": "mdi:remote", "device_class": None, "numeric": True},
    "TOP121": {"name": "External_Error_Signal", "type": "sensor", "unit": None, "icon": "mdi:alert", "device_class": None, "numeric": True},
    "TOP122": {"name": "External_Compressor_Control", "type": "sensor", "unit": None, "icon": "mdi:remote", "device_class": None, "numeric": True},
    "TOP123": {"name": "Z2_Pump_State", "type": "sensor", "unit": None, "icon": "mdi:pump", "device_class": None, "numeric": True},
    "TOP124": {"name": "Z1_Pump_State", "type": "sensor", "unit": None, "icon": "mdi:pump", "device_class": None, "numeric": True},
    "TOP125": {"name": "TwoWay_Valve_State", "type": "sensor", "unit": None, "icon": "mdi:valve", "device_class": None, "numeric": True},
    "TOP126": {"name": "ThreeWay_Valve_State2", "type": "sensor", "unit": None, "icon": "mdi:valve", "device_class": None, "numeric": True},
    "TOP127": {"name": "Z1_Valve_PID", "type": "sensor", "unit": None, "icon": "mdi:valve", "device_class": None, "numeric": True},
    "TOP128": {"name": "Z2_Valve_PID", "type": "sensor", "unit": None, "icon": "mdi:valve", "device_class": None, "numeric": True},
    "TOP129": {"name": "Bivalent_Control", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP130": {"name": "Bivalent_Mode", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP131": {"name": "Bivalent_Start_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP132": {"name": "Bivalent_Advanced_Heat", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP133": {"name": "Bivalent_Advanced_DHW", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP134": {"name": "Bivalent_Advanced_Start_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP135": {"name": "Bivalent_Advanced_Stop_Temp", "type": "sensor", "unit": "°C", "icon": "mdi:thermometer", "device_class": None, "numeric": True},
    "TOP136": {"name": "Bivalent_Advanced_Start_Delay", "type": "sensor", "unit": "min", "icon": "mdi:timer", "device_class": None, "numeric": True},
    "TOP137": {"name": "Bivalent_Advanced_Stop_Delay", "type": "sensor", "unit": "min", "icon": "mdi:timer", "device_class": None, "numeric": True},
    "TOP138": {"name": "Bivalent_Advanced_DHW_Delay", "type": "sensor", "unit": "min", "icon": "mdi:timer", "device_class": None, "numeric": True},
    "TOP139": {"name": "Heating_Control", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP140": {"name": "Smart_DHW", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    "TOP141": {"name": "Quiet_Mode_Priority", "type": "sensor", "unit": None, "icon": "mdi:volume-mute", "device_class": None, "numeric": True},
    "TOP142": {"name": "Expansion_Valve", "type": "sensor", "unit": "steps", "icon": "mdi:valve", "device_class": None, "numeric": True},
    "TOP143": {"name": "DHW_Sensor_Selection", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True},
    # Ab Firmware 4.3.0 (Installateurmenue und Zustaende). Werden nur angelegt,
    # wenn die Platine sie liefert.
    "TOP144": {"name": "Dry_Concrete_State", "type": "sensor", "unit": None, "icon": "mdi:wall", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP145": {"name": "DHW_Capacity_Mode", "type": "sensor", "unit": None, "icon": "mdi:water-boiler", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP146": {"name": "Zone_Configuration", "type": "sensor", "unit": None, "icon": "mdi:home-group", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP147": {"name": "Internal_Heater_Capacity", "type": "sensor", "unit": 'kW', "icon": "mdi:heating-coil", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP148": {"name": "DHW_Heater_Type", "type": "sensor", "unit": None, "icon": "mdi:heating-coil", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP149": {"name": "SG_Ready_Control", "type": "sensor", "unit": None, "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP150": {"name": "Demand_Control", "type": "sensor", "unit": None, "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP151": {"name": "DHW_Defrost", "type": "sensor", "unit": None, "icon": "mdi:snowflake-melt", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP152": {"name": "Dry_Concrete_Target_Temp", "type": "sensor", "unit": '°C', "icon": "mdi:thermometer", "device_class": 'temperature', "numeric": True, "ab_firmware": "4.3.0"},
    "TOP153": {"name": "Pool_Delta", "type": "sensor", "unit": 'K', "icon": "mdi:pool", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP154": {"name": "SG_Ready_1_Heat_Capacity", "type": "sensor", "unit": '%', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP155": {"name": "SG_Ready_1_DHW_Capacity", "type": "sensor", "unit": '%', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP156": {"name": "SG_Ready_2_Heat_Capacity", "type": "sensor", "unit": '%', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP157": {"name": "SG_Ready_2_DHW_Capacity", "type": "sensor", "unit": '%', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP158": {"name": "Room_Operation_Max_Time", "type": "sensor", "unit": 'min', "icon": "mdi:timer-cog-outline", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP159": {"name": "DHW_Heatup_Max_Time", "type": "sensor", "unit": 'min', "icon": "mdi:timer-cog-outline", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP160": {"name": "Quiet_Mode_Actual_State", "type": "sensor", "unit": None, "icon": "mdi:volume-mute", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP161": {"name": "Powerful_Mode_Actual_State", "type": "sensor", "unit": None, "icon": "mdi:flash", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP162": {"name": "Heat_Cool_Switch_State", "type": "sensor", "unit": None, "icon": "mdi:sun-snowflake", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP163": {"name": "External_Switch_State", "type": "sensor", "unit": None, "icon": "mdi:electric-switch", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP164": {"name": "Bivalent_Boiler_Contact_State", "type": "sensor", "unit": None, "icon": "mdi:fire", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP165": {"name": "Z2_Active", "type": "sensor", "unit": None, "icon": "mdi:home-thermometer", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP166": {"name": "Z1_Active", "type": "sensor", "unit": None, "icon": "mdi:home-thermometer", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP167": {"name": "Backup_Heater_Enable", "type": "sensor", "unit": None, "icon": "mdi:heating-coil", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP168": {"name": "Cooling_Enable", "type": "sensor", "unit": None, "icon": "mdi:snowflake", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP169": {"name": "Heat_Request_Temp_With_Buffer", "type": "sensor", "unit": '°C', "icon": "mdi:thermometer", "device_class": 'temperature', "numeric": True, "ab_firmware": "4.3.0"},
    "TOP170": {"name": "Static_Pressure", "type": "sensor", "unit": None, "icon": "mdi:fan", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP171": {"name": "Heating_On_Outdoor_Temp", "type": "sensor", "unit": '°C', "icon": "mdi:thermometer", "device_class": 'temperature', "numeric": True, "ab_firmware": "4.3.0"},
    "TOP172": {"name": "Heating_On_Delay", "type": "sensor", "unit": 'min', "icon": "mdi:timer", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP173": {"name": "DHW_Booster_Delay", "type": "sensor", "unit": 'min', "icon": "mdi:timer", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP174": {"name": "Efficiency_Stage1_Time", "type": "sensor", "unit": 'min', "icon": "mdi:timer", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP175": {"name": "Efficiency_Stage2_Time", "type": "sensor", "unit": 'min', "icon": "mdi:timer", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP176": {"name": "Efficiency_Stage3_Time", "type": "sensor", "unit": 'min', "icon": "mdi:timer", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP177": {"name": "Sensor_Offset_Remote_Th1", "type": "sensor", "unit": 'K', "icon": "mdi:tune", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP178": {"name": "Sensor_Offset_Outdoor", "type": "sensor", "unit": 'K', "icon": "mdi:tune", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP179": {"name": "Anti_Stick_Mode", "type": "sensor", "unit": None, "icon": "mdi:valve", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP180": {"name": "Bivalent_Operating_Mode", "type": "sensor", "unit": None, "icon": "mdi:cog", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP181": {"name": "Bivalent_External_Pump", "type": "sensor", "unit": None, "icon": "mdi:pump", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP182": {"name": "Extra_Pump_Use", "type": "sensor", "unit": None, "icon": "mdi:pump", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP183": {"name": "Extra_Pump_Mode", "type": "sensor", "unit": None, "icon": "mdi:pump", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP184": {"name": "SG_Ready_1_DHW_Power", "type": "sensor", "unit": 'kW', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP185": {"name": "SG_Ready_1_Heat_Power", "type": "sensor", "unit": 'kW', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP186": {"name": "SG_Ready_1_Cool_Power", "type": "sensor", "unit": 'kW', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP187": {"name": "SG_Ready_2_DHW_Power", "type": "sensor", "unit": 'kW', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP188": {"name": "SG_Ready_2_Heat_Power", "type": "sensor", "unit": 'kW', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP189": {"name": "SG_Ready_2_Cool_Power", "type": "sensor", "unit": 'kW', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP190": {"name": "SG_Ready_Stop_Power", "type": "sensor", "unit": 'kW', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP191": {"name": "SG_Ready_1_Cool_Capacity", "type": "sensor", "unit": '°C', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP192": {"name": "SG_Ready_2_Cool_Capacity", "type": "sensor", "unit": '°C', "icon": "mdi:transmission-tower", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP193": {"name": "Sensor_Offset_Return", "type": "sensor", "unit": 'K', "icon": "mdi:tune", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP194": {"name": "Defrost_Signal", "type": "sensor", "unit": None, "icon": "mdi:snowflake-alert", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP195": {"name": "Sensor_Offset_DHW_Tank", "type": "sensor", "unit": 'K', "icon": "mdi:tune", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP196": {"name": "Sensor_Offset_Flow", "type": "sensor", "unit": 'K', "icon": "mdi:tune", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP197": {"name": "Heat_Pump_Capacity", "type": "sensor", "unit": 'kW', "icon": "mdi:information-outline", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
    "TOP198": {"name": "Heat_Pump_Type", "type": "sensor", "unit": None, "icon": "mdi:information-outline", "device_class": None, "numeric": True, "ab_firmware": "4.3.0"},
}

# Steuerbefehle, verifiziert aus HeishaMon commands.h, commands.cpp und
# MQTT-Topics.md (github.com/heishamon/HeishaMon).
#
# Wichtig: Die Platine antwortet auf /command immer mit HTTP 200, auch wenn
# sie einen Wert verwirft. Alle Werte werden deshalb vor dem Senden geprueft.

SWITCH_COMMANDS = {
    "SetHeatpump": {"icon": "mdi:power"},
    "SetPump": {"icon": "mdi:pump"},
    "SetForceDHW": {"icon": "mdi:water-boiler"},
    "SetForceDefrost": {"icon": "mdi:snowflake"},
    "SetForceSterilization": {"icon": "mdi:water-boiler"},
    "SetForceHeater": {"icon": "mdi:radiator"},
    "SetHolidayMode": {"icon": "mdi:beach"},
    "SetMainSchedule": {"icon": "mdi:calendar"},
    "SetAltExternalSensor": {"icon": "mdi:thermometer"},
    "SetBuffer": {"icon": "mdi:database"},
    "SetExternalControl": {"icon": "mdi:remote"},
    "SetExternalError": {"icon": "mdi:alert"},
    "SetExternalCompressorControl": {"icon": "mdi:remote"},
    "SetExternalHeatCoolControl": {"icon": "mdi:remote"},
    "SetBivalentControl": {"icon": "mdi:cog"},
    "SetDHWHeaterState": {"icon": "mdi:water-boiler"},
    "SetRoomHeaterState": {"icon": "mdi:radiator"},
    # Ab Firmware 4.3.0
    "SetQuietModeSchedule": {"icon": "mdi:volume-mute", "ab_firmware": "4.3.0"},
}

# Schalter-Kommando -> Topic, das den Zustand zurueckmeldet.
# SetPump fehlt bewusst: HeishaMon meldet fuer die Pumpe keinen
# eigenen Ein-Aus-Zustand zurueck, der Schalter bleibt daher zustandslos.
STATE_TOPICS = {
    "SetHeatpump": "TOP0",
    "SetForceDHW": "TOP2",
    "SetHolidayMode": "TOP19",
    "SetMainSchedule": "TOP13",
    "SetForceDefrost": "TOP26",
    "SetForceSterilization": "TOP69",
    "SetForceHeater": "TOP68",
    "SetAltExternalSensor": "TOP108",
    "SetBuffer": "TOP99",
    "SetExternalControl": "TOP119",
    "SetExternalError": "TOP121",
    "SetExternalCompressorControl": "TOP122",
    "SetExternalHeatCoolControl": "TOP120",
    "SetBivalentControl": "TOP129",
    "SetDHWHeaterState": "TOP58",
    "SetRoomHeaterState": "TOP59",
    "SetQuietModeSchedule": "TOP3",
}

# Auswahllisten. Optionen sind mode_0, mode_1, ... in der Reihenfolge der
# Befehlswerte. "zuordnung" bildet Rueckmeldewerte ab, die es als Befehl
# nicht gibt: Die Waermepumpe meldet in TOP4 auch 7 = Auto (Kuehlen) und
# 8 = Auto (Kuehlen) + Warmwasser, gesetzt werden beide als Auto.
SELECT_COMMANDS = {
    "SetOperationMode": {
        "icon": "mdi:cog",
        "option_count": 7,
        "state_topic": "TOP4",
        "zuordnung": {7: 2, 8: 6},
    },
    "SetQuietMode": {"icon": "mdi:volume-mute", "option_count": 4, "state_topic": "TOP18"},
    "SetPowerfulMode": {"icon": "mdi:flash", "option_count": 4, "state_topic": "TOP17"},
    # Laut commands.cpp nur drei Werte: 0 nur Zone 1, 1 nur Zone 2, 2 beide.
    "SetZones": {"icon": "mdi:home-thermometer", "option_count": 3, "state_topic": "TOP94"},
    "SetExternalPadHeater": {"icon": "mdi:radiator", "option_count": 3, "state_topic": "TOP114"},
    "SetBivalentMode": {"icon": "mdi:cog", "option_count": 3, "state_topic": "TOP130"},
    "SetHeatingControl": {"icon": "mdi:tune", "option_count": 2, "state_topic": "TOP139"},
    "SetSmartDHW": {"icon": "mdi:water-boiler", "option_count": 2, "state_topic": "TOP140"},
    "SetQuietModePriority": {"icon": "mdi:volume-mute", "option_count": 2, "state_topic": "TOP141"},
    "SetPumpFlowrateMode": {"icon": "mdi:pump", "option_count": 2, "state_topic": "TOP106"},
    "SetDHWSensorSelection": {"icon": "mdi:thermometer", "option_count": 2, "state_topic": "TOP143"},
}

# Einstellbare Werte, Schluessel ist das Topic mit der Rueckmeldung.
# "undokumentiert": Die HeishaMon-Doku nennt keinen Bereich, die Grenzen
# sind die der Kodierung in commands.cpp (Wert + 1 bzw. Wert + 128 in
# einem Byte). Die zulaessigen Werte der Waermepumpe sind nicht bekannt.
NUMBER_COMMANDS = {
    "TOP9": {"command": "SetDHWTemp", "min": 40, "max": 75, "unit": "°C"},
    # Zonen: Verschiebung -5 bis 5 bei Heizkurve, sonst direkte Temperatur.
    # Welcher Fall gilt, melden TOP76 (Heizen) und TOP81 (Kuehlen).
    "TOP27": {"command": "SetZ1HeatRequestTemperature", "zone": "heizen", "unit": "°C"},
    "TOP28": {"command": "SetZ1CoolRequestTemperature", "zone": "kuehlen", "unit": "°C"},
    "TOP34": {"command": "SetZ2HeatRequestTemperature", "zone": "heizen", "unit": "°C"},
    "TOP35": {"command": "SetZ2CoolRequestTemperature", "zone": "kuehlen", "unit": "°C"},
    "TOP77": {"command": "SetHeatingOffOutdoorTemp", "min": 5, "max": 35, "unit": "°C"},
    "TOP78": {"command": "SetHeaterOnOutdoorTemp", "min": -15, "max": 20, "unit": "°C"},
    "TOP95": {"command": "SetMaxPumpDuty", "min": 64, "max": 254, "unit": None, "box": True},
    "TOP23": {"command": "SetFloorHeatDelta", "min": 1, "max": 15, "unit": "K"},
    "TOP24": {"command": "SetFloorCoolDelta", "min": 1, "max": 15, "unit": "K"},
    "TOP22": {"command": "SetDHWHeatDelta", "min": -12, "max": -2, "unit": "K"},
    "TOP96": {"command": "SetHeaterDelayTime", "min": 0, "max": 254, "unit": "min", "box": True, "undokumentiert": True},
    "TOP97": {"command": "SetHeaterStartDelta", "min": -127, "max": 127, "unit": "K", "box": True, "undokumentiert": True},
    "TOP98": {"command": "SetHeaterStopDelta", "min": -127, "max": 127, "unit": "K", "box": True, "undokumentiert": True},
    "TOP113": {"command": "SetBufferDelta", "min": 0, "max": 10, "unit": "K"},
    "TOP131": {"command": "SetBivalentStartTemp", "min": -15, "max": 35, "unit": "°C"},
    "TOP134": {"command": "SetBivalentAPStartTemp", "min": -15, "max": 35, "unit": "°C"},
    "TOP135": {"command": "SetBivalentAPStopTemp", "min": -15, "max": 35, "unit": "°C"},
    "TOP70": {"command": "SetSterilizationTemp", "min": 55, "max": 75, "unit": "°C"},
    "TOP71": {"command": "SetSterilizationMaxTime", "min": 5, "max": 60, "step": 5, "unit": "min"},
    # Ab Firmware 4.3.0, Bereiche laut commands.h (CMD_CHECKED). Die Firmware
    # verwirft Werte ausserhalb, ohne einen Befehl zu senden.
    "TOP79": {"command": "SetHeatToCoolTemp", "min": -127, "max": 127, "unit": "°C", "box": True, "ab_firmware": "4.3.0"},
    "TOP80": {"command": "SetCoolToHeatTemp", "min": -127, "max": 127, "unit": "°C", "box": True, "ab_firmware": "4.3.0"},
    "TOP158": {"command": "SetRoomOperationMaxTime", "min": 30, "max": 7620, "step": 30, "unit": "min", "box": True, "ab_firmware": "4.3.0"},
    "TOP159": {"command": "SetDHWHeatupMaxTime", "min": 1, "max": 254, "unit": "min", "box": True, "ab_firmware": "4.3.0"},
}

# Heiz- und Kuehlkurven. Gesendet wird je Wert ein eigenes SetCurves mit
# nur diesem Wert. Die kleine Platine (ESP8266) hat fuer eine Anfrage nur
# 128 Byte Puffer, die ganze Kurve auf einmal passt nicht hinein.
# Zuordnung Topic -> JSON-Pfad laut set_curves in commands.cpp und den
# Bytes in decode.h.
KURVEN = {
    "TOP29": ("zone1", "heat", "target", "high"),
    "TOP30": ("zone1", "heat", "target", "low"),
    "TOP31": ("zone1", "heat", "outside", "high"),
    "TOP32": ("zone1", "heat", "outside", "low"),
    "TOP72": ("zone1", "cool", "target", "high"),
    "TOP73": ("zone1", "cool", "target", "low"),
    "TOP74": ("zone1", "cool", "outside", "high"),
    "TOP75": ("zone1", "cool", "outside", "low"),
    "TOP82": ("zone2", "heat", "target", "high"),
    "TOP83": ("zone2", "heat", "target", "low"),
    "TOP84": ("zone2", "heat", "outside", "high"),
    "TOP85": ("zone2", "heat", "outside", "low"),
    "TOP86": ("zone2", "cool", "target", "high"),
    "TOP87": ("zone2", "cool", "target", "low"),
    "TOP88": ("zone2", "cool", "outside", "high"),
    "TOP89": ("zone2", "cool", "outside", "low"),
}
for _topic, _pfad in KURVEN.items():
    NUMBER_COMMANDS[_topic] = {
        "command": "SetCurves",
        "kurve": _pfad,
        "min": -127,
        "max": 127,
        "unit": "°C",
        "box": True,
        "undokumentiert": True,
    }

# Zonen-Sollwerte laut MQTT-Topics.md (TOP27, TOP28, SET5 bis SET8)
ZONE_VERSCHIEBUNG = (-5, 5)
ZONE_DIREKT = {
    # 20 bis Maximum. Das Maximum nennt die Doku nicht. 75 ist der hoechste
    # Wassersollwert, den HeishaMon dokumentiert (SetDHWTemp).
    "heizen": (20, 75),
    "kuehlen": (5, 20),
}
ZONE_MODUS_TOPIC = {"heizen": "TOP76", "kuehlen": "TOP81"}

# Optional-Platine (nur wenn die Emulation in HeishaMon aktiv ist, erkennbar
# an OPT0 bis OPT6 im JSON). Die Platine meldet die gesetzten Werte nicht
# zurueck, die Entitaeten merken sich den zuletzt gesetzten Wert.
OPTIONAL_SWITCHES = {
    "SetHeatCoolMode": {"icon": "mdi:sun-snowflake"},
    "SetCompressorState": {"icon": "mdi:engine"},
}
OPTIONAL_SELECTS = {
    # SmartGrid: 0 normal, 1 Kapazitaet 1, 2 Waermepumpe/Warmwasser aus,
    # 3 Kapazitaet 2 (Bits laut OptionalPCB.md)
    "SetSmartGridMode": {"icon": "mdi:transmission-tower", "option_count": 4},
    # Thermostat: 0 keine Anforderung, 1 Kuehlen, 2 Heizen, 3 beides
    "SetExternalThermostat1State": {"icon": "mdi:thermostat", "option_count": 4},
    "SetExternalThermostat2State": {"icon": "mdi:thermostat", "option_count": 4},
}
# Temperaturen: temp2hex in commands.cpp rechnet von -78 bis 120 °C.
OPTIONAL_NUMBERS = {
    "SetDemandControl": {"min": 43, "max": 234, "step": 1, "unit": None},
    "SetPoolTemp": {"min": -78, "max": 120, "step": 0.5, "unit": "°C"},
    "SetBufferTemp": {"min": -78, "max": 120, "step": 0.5, "unit": "°C"},
    "SetZ1RoomTemp": {"min": -78, "max": 120, "step": 0.5, "unit": "°C"},
    "SetZ1WaterTemp": {"min": -78, "max": 120, "step": 0.5, "unit": "°C"},
    "SetZ2RoomTemp": {"min": -78, "max": 120, "step": 0.5, "unit": "°C"},
    "SetZ2WaterTemp": {"min": -78, "max": 120, "step": 0.5, "unit": "°C"},
    "SetSolarTemp": {"min": -78, "max": 120, "step": 0.5, "unit": "°C"},
}

# Genaue Leistungswerte (K/L-Serie und neuer) und Optional-Platine
EXTRA_TOPICS = {
    "XTOP0": {"unit": "W", "device_class": "power"},
    "XTOP1": {"unit": "W", "device_class": "power"},
    "XTOP2": {"unit": "W", "device_class": "power"},
    "XTOP3": {"unit": "W", "device_class": "power"},
    "XTOP4": {"unit": "W", "device_class": "power"},
    "XTOP5": {"unit": "W", "device_class": "power"},
}
OPT_TOPICS = ("OPT0", "OPT1", "OPT2", "OPT3", "OPT4", "OPT5", "OPT6")

# Schluessel fuer 1-Wire- und S0-Werte im flachen Datensatz
EINWIRE_PRAEFIX = "1W_"
S0_PRAEFIX = "S0_"


def slug_host(host: str) -> str:
    """Macht aus der Adresse ein fuer Entity-IDs gueltiges Kuerzel.

    Nur Kleinbuchstaben, Ziffern und Unterstriche sind in einer Entity-ID
    erlaubt. Aus 192.168.1.50 wird 192_168_1_50, aus einem Hostnamen mit
    Bindestrich ein Unterstrich. So bleibt die ID auch bei mehreren
    HeishaMon-Geraeten eindeutig.
    """
    return re.sub(r"[^a-z0-9]+", "_", str(host).lower()).strip("_")



# Topics, die es erst ab Firmware 4.3.0 gibt. Liefert die Platine eines
# davon, gilt die Firmware als 4.3.0 oder neuer.
NEUE_FIRMWARE_TOPICS = tuple(
    topic for topic, info in HEISHAMON_TOPICS.items() if info.get("ab_firmware") == "4.3.0"
)


def firmware_ab_4_3(data: dict | None) -> bool:
    """True, wenn die Platine Werte von Firmware 4.3.0 oder neuer liefert.

    Aeltere Firmware kennt die neuen Befehle nicht. Sie antwortet trotzdem
    mit HTTP 200, der Befehl wuerde unbemerkt ins Leere gehen.
    """
    return bool(data) and any(topic in data for topic in NEUE_FIRMWARE_TOPICS)
