# Heishamon by Lutarym

**English** · [Deutsch](README.de.md) · [Français](README.fr.md) · [日本語](README.ja.md)

Home Assistant integration for Panasonic Aquarea heat pumps through HeishaMon, without MQTT, straight over the HTTP interface.

Version 1.9.0

## What the integration does

It reads `http://<ip>/json` and creates one sensor for each of the 144 HeishaMon topics. If the board supplies them, it adds the precise power values (XTOP), the optional PCB values (OPT), 1-Wire temperature sensors and S0 meters. Writing commands go through `http://<ip>/command?Command=Value`.

All topic names, commands, value ranges and encodings are taken from the HeishaMon firmware source and documentation (`decode.h`, `commands.h`, `commands.cpp`, `MQTT-Topics.md`, `OptionalPCB.md` in [heishamon/HeishaMon](https://github.com/heishamon/HeishaMon)), not guessed.

## Requirements

- Home Assistant 2024.11.0 or later
- HeishaMon board reachable on the network

## Installation

### Manual

1. Copy the folder `custom_components/heishamon_lutarym` into `<config>/custom_components/`
2. Restart Home Assistant
3. Settings, Devices and Services, Add Integration, "Heishamon by Lutarym"

### HACS

Add the project as a Custom Repository with category **Integration**, then install it and restart Home Assistant.

## Configuration

| Field | Meaning |
|---|---|
| IP address | Address of the HeishaMon board |
| Username, password | only needed if set on the HeishaMon |
| Update interval | interval in seconds, default 5, range 1 to 300 |
| Read only | on: sensors only. Off: controls in addition |
| Steady readings | smooths the jitter of integer temperature values |
| Required repetitions | how often a new value must be confirmed, 2 to 20 |
| External power meter | optional, power sensor for the heat pump only, for example a Shelly |
| Maximum charge duration | for the forced hot water charge, minutes, default 120, range 15 to 240 |
| Earliest and latest start | time window for the start of the hot water charge, full hours, default 11 to 17, the latest hour still counts. If it does not fit the time of need, the time of need takes priority |
| SG Ready contact 1 and 2 | optional, two entities (switch, binary sensor or helper) that mirror the SG Ready contacts of the inverter or energy manager, on = closed. Select both or leave both empty, see section SG Ready |

Interval, control mode, steady readings and power meter can be changed later through "Configure". Address, username and password through "Reconfigure". If the address changes, device, entities and history are kept.

## Entities

One device, containing:

| Kind | Count | When |
|---|---|---|
| Sensors TOP0 to TOP143 | 144 | always |
| Sensors XTOP0 to XTOP5 (precise power values) | 6 | if the heat pump sends them (K/L series and newer) |
| Sensors OPT0 to OPT6 | 7 | if optional PCB emulation is enabled in HeishaMon |
| 1-Wire temperature sensors | one per sensor | if 1-Wire is enabled in HeishaMon |
| S0 meters, power and meter reading | two per port | if S0 is enabled in HeishaMon |
| COP heating, COP hot water | 2 | always |
| Select COP source | 1 | with an external power meter, also in read only mode |
| Adjustable values (Number) | 36 | only with control |
| Switches | 17 | only with control |
| Select lists | 11 | only with control |
| Button "Reset error" | 1 | only with control |
| Optional PCB: 8 values, 2 switches, 3 selects | 13 | only with control and active emulation |

XTOP, OPT, 1-Wire and S0 are detected when the integration loads. If they are added later, reload the integration.

The display names follow the language setting of Home Assistant. Available are German, English, French and Japanese. If the language is not among them, English is used. The entity ID contains the address of the board and the TOP number and stays language independent, so automations do not break on a language change.

Example for topic TOP5 at address 192.168.1.50 (`sensor.heishamon_192_168_1_50_top5`):

| Language | Display name |
|---|---|
| German | TOP5 Rücklauftemperatur |
| English | TOP5 Return water temperature |
| French | TOP5 Température retour d'eau |
| Japanese | TOP5 戻り水温度 |

The names are deliberately phrased to be easy to understand rather than translated word for word. `Ipm_Temp`, for example, becomes "Power electronics temperature", `Sterilization_State` becomes "Sterilisation running".

The plain text description that HeishaMon supplies is available as the attribute `beschreibung` on every entity.

### COP

Heating and hot water are calculated separately. The COP is the heat energy divided by the electrical energy of the current run, however long the run takes. A run starts when the compressor starts and ends when the compressor stops or the three way valve (TOP20) changes the operating mode. After that the state is "unknown". Defrosting is part of the run, because it uses electricity and takes heat from the water. Cooling is not covered.

The energy is summed up at every poll as power times the time since the previous poll.

The COP source select decides where the displayed value comes from. Switching takes effect immediately, both calculations always run in the background. The choice is kept after a restart.

| COP source | Heat energy | Electrical energy |
|---|---|---|
| Heat pump | as reported by the heat pump | as reported by the heat pump |
| Measured (power meter) | volume flow × density × heat capacity × (outlet − inlet) | external power meter |

Density and heat capacity of water are taken from table values at the mean water temperature. With glycol in the circuit the measured COP is therefore not correct.

Units of the K/L series and newer report precise power values (XTOP0 to XTOP5), which are then used. Older units report power only in steps of 200 W, so the COP from the heat pump is correspondingly coarse there. The attribute `werte` shows which values are used (XTOP or TOP).

The power meter must measure the heat pump only and report in W, kW, mW or MW.

If the COP is above the Carnot limit (theoretical maximum from outlet and outdoor temperature), it is physically impossible and is shown as "unknown".

Attributes on the sensor: `quelle`, `waermemenge_kwh`, `strommenge_kwh`, `laufzeit_min`.

## Control

Important: the HeishaMon board answers every command with "OK", even if it discards a value. The integration therefore checks every value before sending and shows an error in the UI if it is outside the valid range. If the board cannot be reached, an error is shown as well.

### Adjustable values

| Topic | Command | Range |
|---|---|---|
| TOP9 | SetDHWTemp | 40 to 75 °C |
| TOP27, TOP34 | SetZ1/Z2HeatRequestTemperature | see zones |
| TOP28, TOP35 | SetZ1/Z2CoolRequestTemperature | see zones |
| TOP77 | SetHeatingOffOutdoorTemp | 5 to 35 °C |
| TOP78 | SetHeaterOnOutdoorTemp | -15 to 20 °C |
| TOP95 | SetMaxPumpDuty | 64 to 254 |
| TOP23 | SetFloorHeatDelta | 1 to 15 K |
| TOP24 | SetFloorCoolDelta | 1 to 15 K |
| TOP22 | SetDHWHeatDelta | -12 to -2 K |
| TOP113 | SetBufferDelta | 0 to 10 K |
| TOP131 | SetBivalentStartTemp | -15 to 35 °C |
| TOP134 | SetBivalentAPStartTemp | -15 to 35 °C |
| TOP135 | SetBivalentAPStopTemp | -15 to 35 °C |
| TOP70 | SetSterilizationTemp | 55 to 75 °C |
| TOP71 | SetSterilizationMaxTime | 5 to 60 min in steps of 5 |
| TOP96 | SetHeaterDelayTime (J series only) | 0 to 254 min * |
| TOP97 | SetHeaterStartDelta (J series only) | -127 to 127 K * |
| TOP98 | SetHeaterStopDelta (J series only) | -127 to 127 K * |
| TOP29 to TOP32, TOP72 to TOP75, TOP82 to TOP89 | SetCurves (heating and cooling curves, zone 1 and 2) | -127 to 127 °C * |

\* The HeishaMon documentation gives no range. The limits are those of the encoding in the firmware. Which values the heat pump accepts is not known.

Each curve point is sent on its own. The small HeishaMon board (ESP8266) handles only 128 bytes per request, the whole curve at once does not fit.

### Zones

According to the HeishaMon documentation, the valid range depends on whether the zone runs on the heating curve or with a direct temperature. The heat pump reports this in TOP76 (heating) and TOP81 (cooling). The control adjusts its range accordingly.

| | Heating curve (shift) | Direct temperature |
|---|---|---|
| Heating | -5 to 5 | 20 to 75 °C |
| Cooling | -5 to 5 | 5 to 20 °C |

For direct heating the documentation says "20 to max". 75 °C is the highest water setpoint HeishaMon documents. The real maximum depends on the model.

According to the HeishaMon documentation, in thermostat or thermistor mode the direct temperature cannot be set with these values, but with the high point of the heating curve.

### Select lists

| Command | Options |
|---|---|
| SetOperationMode | Heat, Cool, Auto, Hot water, Heat + hot water, Cool + hot water, Auto + hot water |
| SetQuietMode | Off, level 1 to 3 |
| SetPowerfulMode | Off, 30, 60, 90 minutes |
| SetZones | Zone 1, zone 2, both |
| SetExternalPadHeater | Off, type A, type B |
| SetBivalentMode | Alternative, parallel, advanced parallel |
| SetHeatingControl | Comfort, efficiency |
| SetSmartDHW | Variable, standard |
| SetQuietModePriority | Sound, capacity |
| SetPumpFlowrateMode | Delta T, maximum flow |
| SetDHWSensorSelection | Top, center (K/L series All-in-One only) |

The heat pump also reports the operating modes "Auto (cool)" and "Auto (cool) + hot water". They are shown as Auto and Auto + hot water.

### Switches and button

17 switches, among them heat pump on/off, force hot water, force defrost, start sterilisation, emergency heater, holiday mode, schedule, buffer tank, external controls, bivalent control and the backup heaters for room and hot water.

The button "Reset error" acknowledges a pending heat pump error (for example H72), like the reset button on the remote control.

### Optional PCB

Only if optional PCB emulation is enabled in HeishaMon. According to the HeishaMon documentation it is experimental, and the heat pump goes to standby with error H74 if the board stops sending for about 40 seconds. Read [OptionalPCB.md](https://github.com/heishamon/HeishaMon/blob/master/OptionalPCB.md) first.

| Command | Kind |
|---|---|
| SetSmartGridMode | Select: normal, capacity 1, heat pump and hot water off, capacity 2 |
| SetExternalThermostat1State, SetExternalThermostat2State | Select: no demand, cooling, heating, both |
| SetHeatCoolMode, SetCompressorState | Switch |
| SetDemandControl | Value 43 to 234 (according to the documentation 5 % to 100 %) |
| SetPoolTemp, SetBufferTemp, SetZ1RoomTemp, SetZ1WaterTemp, SetZ2RoomTemp, SetZ2WaterTemp, SetSolarTemp | Temperature -78 to 120 °C |

The board does not report these values back. The last value set is shown and kept after a restart. `SetOptPCBByte9` is not included, the documentation does not describe its meaning.

## Values of firmware 4.3.0 and newer

HeishaMon 4.3.0 added 55 values from the installer menu and the actual states (TOP144 to TOP198) and five commands. The integration creates the new sensors only if the board delivers them. The new commands only appear if the board runs 4.3.0 or newer, because older firmware answers every command with HTTP 200 but ignores unknown ones.

| Command | Entity | Range (from HeishaMon commands.h) |
|---|---|---|
| SetRoomOperationMaxTime | TOP158 Room operation max time | 30 to 7620 minutes, steps of 30 |
| SetDHWHeatupMaxTime | TOP159 DHW heat-up max time | 1 to 254 minutes |
| SetHeatToCoolTemp | TOP79 | -127 to 127 °C |
| SetCoolToHeatTemp | TOP80 | -127 to 127 °C |
| SetQuietModeSchedule | switch "Quiet mode schedule", state TOP3 | on, off |

Important new values: TOP158 and TOP159 (switching between heating and hot water), SG Ready settings (TOP149, TOP154 to TOP157, TOP184 to TOP192), sensor offsets (TOP177, TOP178, TOP193, TOP195, TOP196), rated capacity and T-CAP (TOP197, TOP198). If topic groups are switched off in HeishaMon, the matching entities are missing.

## Operating analysis

Always active, also in read only mode. Electricity comes from the external power meter if set, otherwise from the heat pump values. Kept for 8 weeks. Each entry explains what the value means and what you can do with it.

| Entity | What it shows | What to do with it |
|---|---|---|
| Compressor starts 24 h | how often the compressor started in the last 24 hours. Attributes: starts per day over 7 days, longest run, starts for hot water, counter of the heat pump (TOP12) | Every start costs efficiency and wear. Many starts per day are a sign that the heat pump produces more heat than the house takes, for example because the heating curve is too high or the flow rate is too low. |
| Average run time per start | how long a compressor run lasts on average | Long runs are better than many short ones. |
| Short compressor runs 24 h | runs shorter than 10 minutes | If this number is high, check heating curve, hysteresis and buffer. |
| COP last hot water charge | heat divided by electricity of the last charge. Attributes: start, duration, outdoor temperature, kWh, PV share | The higher, the cheaper the hot water. |
| Most efficient hot water start hour | start hour with the best average COP (at least 2 charges). Attributes: COP per start hour and per outdoor temperature | Shows with your own data whether charging at the warmest hour pays off. |
| Cost last hot water charge, hot water cost per day | electricity times price (option "Electricity price"). With a grid import sensor only electricity from the grid counts | Basis for decisions like a lower tank temperature. |
| Defrosts 24 h | number, duration and electricity of defrosts. Attribute: number in the last 7 days per outdoor temperature | Defrosting is normal in damp cold weather. If defrosts pile up at a temperature where they did not occur before, check the outdoor unit (free air flow, ice). |
| Flow above target | how many degrees the flow temperature is above its target while heating (7 days). Attribute: actual and target flow per outdoor temperature | Shows how the heating curve behaves. Every degree less flow temperature improves the efficiency. If the rooms stay warm enough, the curve can be lowered step by step. |
| Temperature spread heating, temperature spread hot water | difference between flow and return while the compressor runs (7 days), with flow rate | A spread that is clearly too small or too large points to an unsuitable pump setting. Discuss changes with your installer. |
| Heat pump PV share today | share of the heat pump electricity that did not come from the grid (PV or battery). Needs the option "Grid import sensor". Attribute: 7 days | Basis for shifting charges to PV surplus. |
| Backup heater run time today | minutes with the backup heater active (TOP60 or TOP61). Attributes: last active, 7 days, operating hours of the DHW heater (TOP91) | Each time the backup heater switches on, Home Assistant shows a notification. |

New options under "Configure":

| Option | Meaning |
|---|---|
| Grid import sensor | power from the grid, positive = import, negative = export. Needed for the PV share |
| Electricity price | cent per kWh, 0 = no cost calculation |

## Hot water analysis

Always active, also in read only mode. Based on TOP10 (tank temperature), TOP20 (three way valve, 1 = hot water), TOP2 (forced charge) and TOP9 (setpoint). At start the integration takes over older data from the Home Assistant history (usually 10 days), then it collects itself. Kept for 8 weeks.

| Entity | Meaning |
|---|---|
| Hot water charges 24 h | number of charges in the last 24 hours. Attributes: of which forced, total, typical charge duration, data since |
| Hold time last full charge | hours from the end of the last full charge until the next regular charge started. Attributes: charge temperature, reheat temperature, times |
| Hold time average | average over all evaluated periods. Attributes: median, number, average hold time per charge temperature, average reheat temperature |
| Hot water reheat temperature | tank temperature at the start of the last regular charge |
| Optimal charge time Monday to Sunday | 7 entities, recommended charge start per weekday |

Terms:
- Charge: the three way valve is on hot water. Interruptions shorter than 10 minutes (for example defrosting) count as one charge.
- Full charge: the tank temperature reaches the setpoint.
- Hold time: from the end of a full charge until the next regular charge (not a forced charge). If the next charge is a forced one, the period is not counted, because the heat pump would not have recharged yet by itself.
- Consumption: drop of the tank temperature outside of charges. The first hour after a charge does not count, the tank is still mixing then. Only a drop below the lowest value since the last charge counts. If the sensor just jumps back and forth between two values (for example 55 and 56 °C), this does not count as consumption.

Optimal charge time: the charge should be finished shortly before the main consumption of that weekday, independent of the outdoor temperature. Main consumption are the two consecutive hours with the highest average consumption on that weekday. Charge start = start of the main consumption minus the typical charge duration (median of the full charges), rounded down to 15 minutes. At least 3 evaluated days of that weekday and 1 K of consumption are needed, otherwise the value is unknown. The attribute `verbrauch_k_je_stunde` shows the average consumption per hour in Kelvin. The daily charge is not changed by this, the value is for display only.

## Firmware update check

The entity "Firmware" (`update.heishamon_<IP>_firmware`) shows the installed HeishaMon firmware and the latest production release. Checked every 6 hours.

- Installed: read from the HeishaMon start page.
- Latest: the HeishaMon developers mark all GitHub releases as pre release. The valid production release is therefore taken from the sentence "The latest production release is ..." in [binaries/README.md](https://github.com/heishamon/HeishaMon/tree/main/binaries), which the project updates with every release.
- Nightly, alpha or self built firmware has no comparable version number and does not trigger an update message.
- The integration does not install anything. The firmware differs for the small board (ESP8266) and the large board (ESP32-S3), a wrong file makes the board unusable. Update through the HeishaMon web interface (menu Firmware) with the file for your board.

## Hot water at the warmest time of day

Optional. Often the hot water lasts 24 hours or longer, and the heat pump recharges it at a cold time, for example at night. This function forces the charge once a day at the hour with the highest outdoor temperature. The heat pump then works with a better efficiency.

Setup: on the device set the select "Weather source" and the times "Hot water needed from" and "Hot water needed until", then turn on the switch "Hot water at the warmest time of day". The select shows all weather entities with an hourly forecast, for example the Met.no entity Home Assistant creates during onboarding or an external one such as Open-Meteo. "Automatic" uses the first one found, Met.no preferred, and falls back to the next one if a source delivers no forecast. If none is found, first add a weather integration, for example "Meteorologisk institutt (Met.no)", which uses the location of Home Assistant. A weather entity chosen under "Configure" up to version 1.7 is taken over. Only works with control (read only off).

Time of need: hot water is needed from "needed from" until "needed until", default 18:00 to 22:00. The charge is finished by "needed from" and never runs during the time of need. The search therefore only covers the time between "needed until" (end of the previous time of need) and "needed from" minus the expected charge time. The expected charge time is the maximum hot water heat up time of the heat pump (TOP159, from HeishaMon 4.3.0), at most the configured maximum duration. Without TOP159 the maximum duration is used. Example: needed from 18:00, TOP159 60 minutes, latest start 17:00. If "needed from" is in the morning, for example 6:00 to 22:00, the charge runs overnight, at the warmest hour between 22:00 and 5:00.

How it works:

1. Every 30 minutes the hourly forecast is read. Planned is the hour with the highest temperature, from now on, that lies within the start time window (default 11 to 17) and finishes in time before "needed from". If no hour of the time window lies in that period, the time of need takes priority and the time window is ignored. If two hours have the same temperature, the earlier one counts. Once the next time of need is already covered, or there is not enough time left, the one after it is planned, if the forecast reaches that far. The plan only moves to another hour if that hour is forecast at least 0.5 °C warmer. From 60 minutes before the planned start the plan is fixed.
2. At the planned hour "Force hot water" (`SetForceDHW`) is switched on, once per time of need. Before that it is checked:
   - Does the operating mode include hot water? According to the HeishaMon documentation forcing only works then. If not, the day is skipped.
   - Is the tank below its setpoint? If not, the day is skipped.
3. The heat pump ends the forcing by itself once the tank reaches its switch off temperature. According to the Panasonic service manual this is, without backup heater, setpoint + 1 °C for 20 seconds. The integration does not interrupt the charge. It only switches forcing off when the maximum charge duration has passed or the switch is turned off. The charge only counts as ended once the heat pump reports forcing as off. Until then the off command is repeated every 3 minutes.
4. If the heat pump does not report the forcing within 3 minutes, the attempt counts as not accepted.

Entities:

| Entity | Meaning |
|---|---|
| Switch "Hot water at the warmest time of day" | switches the function on or off. Off ends a running charge. Kept after a restart |
| Sensor "Planned hot water charge" | planned date and time, after the charge already the one for the next time of need. Attributes: status, highest temperature, day done, start, maximum duration, weather entity used, needed from (date and time), expected charge time |
| Time "Hot water needed from" | from then on the tank must be charged. Default 18:00. Kept after a restart |
| Time "Hot water needed until" | until then hot water is needed, no charge in between. Default 22:00. Kept after a restart |
| Select "Weather source" | "Automatic" or a weather entity with an hourly forecast. Attribute: genutzt (used). Kept after a restart |
| Sensor "Last hot water charge" | date and time of the start of the last forced charge. Kept after a restart |

Switch, times and weather source are shown on the device page in the "Configuration" section, as is the select "COP source". The name of this section is set by Home Assistant, the integration cannot change it.

Values of the attribute `status`: `geplant` (planned), `laeuft` (running), `erledigt` (done), `uebersprungen_speicher_voll` (tank full), `uebersprungen_modus_ohne_warmwasser` (mode without hot water), `nicht_angenommen` (not accepted), `beendet_hoechstdauer` (maximum duration reached), `keine_vorhersage` (no forecast), `aus` (off), `fehler_befehl` (command failed, retried every minute), `beenden_nicht_bestaetigt` (heat pump still reports forcing after the off command, repeated every 3 minutes). Since 1.9.0 also: `uebersprungen_sg_ready_geladen` (tank was already full during SG Ready surplus), `wartet_sg_ready_sperre` (SG Ready reports blocked, starts as soon as it ends), `wartet_sterilisation` (legionella protection is running).

Note: the HeishaMon documentation does not say whether the heat pump uses the backup heater while forcing hot water. Check this on your system. Because of that the end of the charge is monitored and limited by the maximum duration.

## SG Ready

Optional. Many inverters and energy managers control the heat pump through the two SG Ready contacts. With a real optional PCB, HeishaMon does not report this state. The integration therefore reads it from two entities chosen under "Configure" ("SG Ready contact 1" and "SG Ready contact 2"). Switches, binary sensors and helpers are suitable, on = contact closed. If both fields are empty, the function is off.

| Contact 1 | Contact 2 | State |
|---|---|---|
| on | off | 1 Blocked |
| off | off | 2 Normal operation |
| off | on | 3 Switch-on recommendation (PV surplus) |
| on | on | 4 Start command |

Mapping according to SMA (configuration of the SG Ready interface) and E3/DC (SG Ready documentation). If a device names the contacts the other way round, swap the two fields.

Effect on "Hot water at the warmest time of day":

- If SG Ready reports state 1 (blocked) at the planned time, the charge waits and starts as soon as the block ends. If the demand time has already begun by then, it is dropped.
- If the tank reached the setpoint during state 3 or 4 since the end of the previous demand time, the planned charge is dropped (status `uebersprungen_sg_ready_geladen`).

The integration does not switch the SG Ready contacts, it only reads them.

| Entity | Meaning |
|---|---|
| Sensor "SG Ready state" | blocked, normal operation, switch-on recommendation (surplus) or start command. Only present if both contacts are selected. Attributes: state as number 1 to 4, both contact entities |

## Automatic legionella protection

Optional and off by default. Most heat pumps have their own legionella program with a weekly schedule. This function starts the heat pump's program at the warmest time instead. In Germany there are no fixed rules for single and two-family houses; the Federal Environment Agency (UBA) recommends keeping the tank at 55 to 60 °C or more at all times. Works only with control (read only off) and uses the weather source of "Hot water at the warmest time of day".

Process:

1. Sterilization is due "Legionella protection interval" days after the last one, the first time after switching on. Default 7 days, range 1 to 30.
2. Planning runs every 30 minutes: first the warmest day from today (at the earliest the day after the last sterilization) to the due day, then the warmest hour on that day. For days covered by the hourly forecast, the highest hourly temperature counts; for later days, the maximum temperature of the daily forecast. As long as the hours of the chosen day are not forecast yet, 2 pm applies provisionally. Rescheduling only happens from a 0.5 °C difference; from 60 minutes before the start the plan is fixed.
3. Without a weather forecast, sterilization runs on the due day at 2 pm.
4. At the planned hour, "Force sterilization" (`SetForceSterilization`) is switched on. Temperature and holding time come from the heat pump's settings (TOP70, TOP71); the integration does not set a temperature. Beforehand it checks whether the operating mode includes hot water. If not, the next attempt follows the next day at the earliest.
5. It waits while a forced hot water charge is running or SG Ready reports state 1 (blocked). Conversely, the hot water charge waits while sterilization is running.
6. Sterilization is done when the heat pump reports TOP69 as 0 again. If it runs longer than the maximum duration of the hot water charge plus holding time, it is stopped. If the heat pump does not confirm the start within 3 minutes, the next attempt follows the next day at the earliest.

According to a Panasonic installation manual (H and J series), sterilization uses the backup heater if needed. What happens with the heater switched off is not documented. The reached temperature is therefore shown in the sensor.

| Entity | Meaning |
|---|---|
| Switch "Automatic legionella protection" | turns the function on or off, off by default. Off stops a running sterilization |
| Number "Legionella protection interval" | days between two sterilizations, default 7 |
| Sensor "Planned legionella protection" | planned date and time. Attributes: status, provisional, forecast temperature, due date, interval, last sterilization, reached temperature, last result, start, sterilization temperature and holding time of the heat pump, weather entity used |

Values of the attribute `status`: `aus` (off), `geplant` (planned), `geplant_ohne_vorhersage` (planned without forecast), `laeuft` (running), `erledigt` (done), `beendet_hoechstdauer` (maximum duration reached), `nicht_angenommen` (not accepted), `uebersprungen_modus_ohne_warmwasser` (mode without hot water), `wartet_warmwasserladung` (waiting for hot water charge), `wartet_sg_ready_sperre` (waiting for SG Ready block), `fehler_befehl` (command failed), `beenden_nicht_bestaetigt` (stop not confirmed).

## Known limitations

- The zones are represented as Number and Select, there is no Climate entity.
- The OpenTherm section of the board is not used.
- The value ranges come from the HeishaMon documentation and may differ depending on the heat pump model.
- The optional PCB commands and the SmartGrid mapping follow the HeishaMon documentation but have not been tested on a heat pump.
- The French and Japanese translations have not been checked by native speakers.
- "Hot water at the warmest time of day" has been tested with simulated data, not yet on a heat pump.
- SG Ready and "Automatic legionella protection" have been tested with simulated data, not yet on a heat pump.

## License

GNU General Public License v3.0 (GPL-3.0), siehe LICENSE. Copyright 2026 Lutarym
