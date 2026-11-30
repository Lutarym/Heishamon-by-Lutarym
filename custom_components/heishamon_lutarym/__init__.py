"""Heishamon by Lutarym."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HeishamonAPI
from .cop import (
    QUELLE_GEMESSEN,
    QUELLE_WAERMEPUMPE,
    ROH_SCHLUESSEL,
    ROH_TOPICS,
    QuellenWahl,
)
from .config_flow import einstellung
from .const import (
    CONF_HOST,
    CONF_LISTENING_ONLY,
    CONF_PASSWORD,
    CONF_POWER_ENTITY,
    CONF_STABILIZE,
    CONF_STABILIZE_COUNT,
    CONF_UPDATE_INTERVAL,
    CONF_USERNAME,
    CONF_DHW_MAX_MINUTES,
    CONF_DHW_WINDOW_END,
    CONF_DHW_WINDOW_START,
    CONF_GRID_ENTITY,
    CONF_PRICE,
    CONF_SG_CONTACT_1,
    CONF_SG_CONTACT_2,
    DEFAULT_PRICE,
    DEFAULT_DHW_WINDOW_END,
    DEFAULT_DHW_WINDOW_START,
    CONF_WEATHER_ENTITY,
    DEFAULT_DHW_MAX_MINUTES,
    DEFAULT_LISTENING_ONLY,
    DEFAULT_STABILIZE,
    DEFAULT_STABILIZE_COUNT,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    HEISHAMON_TOPICS,
    OPT_TOPICS,
)
from .entity import Geraet
from .firmware import FirmwareCoordinator
from .statistik import Warmwasserstatistik
from .analyse import Betriebsanalyse
from .legionellen import LegionellenPlaner
from .sgready import SgReady
from .warmwasser import WarmwasserPlaner

_LOGGER = logging.getLogger(__name__)

# So viele Abfragen in Folge duerfen fehlschlagen, bevor die Entitaeten
# als nicht verfuegbar gelten. Bei fuenf Sekunden Takt sind das 15 Sekunden.
TOLERIERTE_FEHLER = 3

PLATFORMS = [
    Platform.SENSOR,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.BUTTON,
    Platform.UPDATE,
    Platform.TIME,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Richtet einen Heishamon-Eintrag ein."""
    hass.data.setdefault(DOMAIN, {})

    host = entry.data[CONF_HOST]
    api = HeishamonAPI(
        hass,
        host=host,
        username=entry.data.get(CONF_USERNAME),
        password=entry.data.get(CONF_PASSWORD),
    )

    # Nachtraeglich geaenderte Optionen haben Vorrang vor der Ersteinrichtung.
    update_interval = einstellung(entry, CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)
    listening_only = einstellung(entry, CONF_LISTENING_ONLY, DEFAULT_LISTENING_ONLY)

    stabilisieren = einstellung(entry, CONF_STABILIZE, DEFAULT_STABILIZE)
    noetige_wiederholungen = einstellung(
        entry, CONF_STABILIZE_COUNT, DEFAULT_STABILIZE_COUNT
    )
    # Merkt sich je Topic den zuletzt gemeldeten Wert und den Anwaerter.
    verlauf: dict[str, dict] = {}

    def _beruhige(data: dict) -> dict:
        """Uebernimmt einen geaenderten Temperaturwert erst nach Bestaetigung.

        Die Waermepumpe liefert Temperaturen nur in ganzen Grad. Liegt der
        echte Wert dazwischen, wechselt die Meldung staendig zwischen zwei
        Schritten. Ein neuer Wert gilt daher erst, wenn er mehrfach
        hintereinander gemeldet wurde. Gemittelt wird nichts.
        """
        if not stabilisieren:
            return data
        for topic, wert in list(data.items()):
            beschreibung = HEISHAMON_TOPICS.get(topic)
            if not beschreibung or beschreibung.get("device_class") != "temperature":
                continue
            eintrag = verlauf.get(topic)
            if eintrag is None:
                verlauf[topic] = {"gemeldet": wert, "anwaerter": wert, "zaehler": 0}
                continue
            # Ein Sprung ueber ein Grad ist eine echte Aenderung und gilt
            # sofort. Das Zappeln betraegt genau einen Schritt, alles
            # Groessere darf nicht verzoegert werden.
            try:
                gross = abs(float(wert) - float(eintrag["gemeldet"])) > 1
            except (TypeError, ValueError):
                gross = False

            if gross:
                eintrag["gemeldet"] = wert
                eintrag["anwaerter"] = wert
                eintrag["zaehler"] = 0
            elif wert == eintrag["gemeldet"]:
                eintrag["anwaerter"] = wert
                eintrag["zaehler"] = 0
            elif wert == eintrag["anwaerter"]:
                eintrag["zaehler"] += 1
                if eintrag["zaehler"] >= noetige_wiederholungen:
                    eintrag["gemeldet"] = wert
                    eintrag["zaehler"] = 0
            else:
                eintrag["anwaerter"] = wert
                eintrag["zaehler"] = 1
            data[topic] = eintrag["gemeldet"]
        return data

    # Zaehlt aufeinanderfolgende Fehlschlaege. Kurze Aussetzer werden
    # ueberbrueckt, damit der Verlauf keine Luecken bekommt. Erst wenn die
    # Platine laenger nicht antwortet, gelten die Werte als ungueltig.
    fehler = {"anzahl": 0}
    letzte_daten: dict = {}

    async def _async_update_data():
        try:
            data = await api.async_get_data()
        except Exception as err:  # noqa: BLE001
            fehler["anzahl"] += 1
            if fehler["anzahl"] <= TOLERIERTE_FEHLER and letzte_daten:
                _LOGGER.warning(
                    "Heishamon %s antwortete nicht (%d von %d toleriert): %s",
                    host,
                    fehler["anzahl"],
                    TOLERIERTE_FEHLER,
                    err,
                )
                return letzte_daten
            raise UpdateFailed(f"Heishamon {host}: {err}") from err

        if not data:
            fehler["anzahl"] += 1
            if fehler["anzahl"] <= TOLERIERTE_FEHLER and letzte_daten:
                _LOGGER.warning(
                    "Heishamon %s lieferte keine Topics (%d von %d toleriert)",
                    host,
                    fehler["anzahl"],
                    TOLERIERTE_FEHLER,
                )
                return letzte_daten
            raise UpdateFailed(f"Heishamon {host} lieferte keine Topics")

        fehler["anzahl"] = 0
        # Vor- und Ruecklauf ungeglaettet fuer die COP-Berechnung sichern,
        # bevor die Beruhigung die Werte verzoegert.
        roh = {topic: data.get(topic) for topic in ROH_TOPICS}
        beruhigt = _beruhige(data)
        beruhigt[ROH_SCHLUESSEL] = roh
        letzte_daten.clear()
        letzte_daten.update(beruhigt)
        return beruhigt

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        config_entry=entry,
        name=f"Heishamon {host}",
        update_method=_async_update_data,
        update_interval=timedelta(seconds=update_interval),
    )

    await coordinator.async_config_entry_first_refresh()

    _LOGGER.info(
        "Heishamon %s eingerichtet, %d Topics gelesen, Takt %d s, %s",
        host,
        len(coordinator.data),
        update_interval,
        "nur lesen" if listening_only else "mit Steuerung",
    )

    # Leer, wenn kein externer Strommesser gewaehlt ist
    power_entity = einstellung(entry, CONF_POWER_ENTITY, None) or None

    # Optional-Platine-Emulation: HeishaMon liefert OPT0 bis OPT6 nur, wenn
    # sie aktiv ist. Nur dann nimmt die Platine die zugehoerigen Befehle an.
    optional_pcb = any(topic in coordinator.data for topic in OPT_TOPICS)

    hass.data[DOMAIN][entry.entry_id] = {
        "api": api,
        "coordinator": coordinator,
        "listening_only": listening_only,
        "host": host,
        # Die Kennung bleibt die Adresse der Ersteinrichtung, auch wenn die
        # Adresse spaeter geaendert wird.
        "geraet": Geraet(host=host, kennung=entry.unique_id or host),
        "optional_pcb": optional_pcb,
        "power_entity": power_entity,
        # Quelle des angezeigten COP. Mit Strommesser standardmaessig
        # gemessen, die Auswahl am Geraet ueberschreibt das.
        "cop_quelle": QuellenWahl(
            QUELLE_GEMESSEN if power_entity else QUELLE_WAERMEPUMPE
        ),
    }

    # Warmwasser zur waermsten Tageszeit: nur mit Steuerung. Die Wetter-Entity
    # aus den Optionen (bis 1.7.x) ist nur noch der Startwert der Wetterquelle.
    wetter_entity = einstellung(entry, CONF_WEATHER_ENTITY, None) or None

    # SG-Ready: nur wenn beide Kontakte gewaehlt sind
    kontakt_1 = einstellung(entry, CONF_SG_CONTACT_1, None) or None
    kontakt_2 = einstellung(entry, CONF_SG_CONTACT_2, None) or None
    sg = SgReady(hass, kontakt_1, kontakt_2) if kontakt_1 and kontakt_2 else None
    hass.data[DOMAIN][entry.entry_id]["sg_ready"] = sg

    planer = None
    legionellen = None
    if not listening_only:
        planer = WarmwasserPlaner(
            hass,
            entry.entry_id,
            api,
            coordinator,
            wetter_entity,
            int(einstellung(entry, CONF_DHW_MAX_MINUTES, DEFAULT_DHW_MAX_MINUTES)),
            int(einstellung(entry, CONF_DHW_WINDOW_START, DEFAULT_DHW_WINDOW_START)),
            int(einstellung(entry, CONF_DHW_WINDOW_END, DEFAULT_DHW_WINDOW_END)),
            sg,
        )
        legionellen = LegionellenPlaner(
            hass,
            entry.entry_id,
            api,
            coordinator,
            planer,
            int(einstellung(entry, CONF_DHW_MAX_MINUTES, DEFAULT_DHW_MAX_MINUTES)),
            sg,
        )
        planer.legionellen = legionellen
    hass.data[DOMAIN][entry.entry_id]["warmwasser"] = planer
    hass.data[DOMAIN][entry.entry_id]["legionellen"] = legionellen
    register = er.async_get(hass)
    kennung = entry.unique_id or host
    if sg is None:
        entity_id = register.async_get_entity_id(
            "sensor", DOMAIN, f"heishamon_{kennung}_sg_ready_state"
        )
        if entity_id:
            register.async_remove(entity_id)
    if planer is None:
        # Funktion abgeschaltet: verwaiste Entities nicht stehen lassen
        for plattform, schluessel in (
            ("switch", "dhw_warmest_time"),
            ("sensor", "dhw_planned"),
            ("sensor", "dhw_last_charge"),
            ("time", "dhw_needed_from"),
            ("time", "dhw_needed_until"),
            ("select", "dhw_weather_source"),
            ("switch", "legionella_auto"),
            ("number", "legionella_interval"),
            ("sensor", "legionella_planned"),
        ):
            entity_id = register.async_get_entity_id(
                plattform, DOMAIN, f"heishamon_{kennung}_{schluessel}"
            )
            if entity_id:
                register.async_remove(entity_id)

    # Warmwasser-Auswertung: laeuft immer, auch im Nur-lesen-Modus
    statistik = Warmwasserstatistik(
        hass, entry.entry_id, coordinator, entry.unique_id or host
    )
    hass.data[DOMAIN][entry.entry_id]["statistik"] = statistik

    # Betriebsanalyse: Takten, Effizienz, Kosten, Abtauen, Heizkreis, PV, Heizstab
    def _heizstab_melden(zeit: str) -> None:
        from homeassistant.components import persistent_notification

        texte = {
            "de": ("Heizstab aktiv", "Der Heizstab der Wärmepumpe {host} ist seit {zeit} aktiv."),
            "fr": ("Résistance d'appoint active", "La résistance d'appoint de la pompe à chaleur {host} est active depuis {zeit}."),
            "ja": ("ヒーター作動中", "ヒートポンプ {host} のヒーターが {zeit} から作動しています。"),
        }
        titel, text = texte.get(
            (hass.config.language or "en")[:2],
            ("Backup heater active", "The backup heater of heat pump {host} has been active since {zeit}."),
        )
        persistent_notification.async_create(
            hass,
            text.format(host=host, zeit=zeit),
            title=titel,
            notification_id=f"heishamon_heizstab_{entry.entry_id}",
        )

    analyse = Betriebsanalyse(
        hass,
        entry.entry_id,
        coordinator,
        hass.data[DOMAIN][entry.entry_id]["cop_quelle"],
        power_entity,
        einstellung(entry, CONF_GRID_ENTITY, None) or None,
        float(einstellung(entry, CONF_PRICE, DEFAULT_PRICE) or 0),
        _heizstab_melden,
    )
    hass.data[DOMAIN][entry.entry_id]["analyse"] = analyse

    # Firmware-Pruefung: im Hintergrund, damit die Einrichtung nicht wartet
    firmware = FirmwareCoordinator(hass, api, entry)
    hass.data[DOMAIN][entry.entry_id]["firmware"] = firmware

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await statistik.async_start()
    entry.async_on_unload(statistik.async_stop)
    await analyse.async_start()
    entry.async_on_unload(analyse.async_stop)
    entry.async_create_background_task(
        hass, firmware.async_refresh(), f"heishamon_firmware_{entry.entry_id}"
    )
    if planer is not None:
        await planer.async_start()
        entry.async_on_unload(planer.async_stop)
    if legionellen is not None:
        await legionellen.async_start()
        entry.async_on_unload(legionellen.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Entlaedt einen Eintrag."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Laedt den Eintrag nach Optionsaenderung neu."""
    await hass.config_entries.async_reload(entry.entry_id)
