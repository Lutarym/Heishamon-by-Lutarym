"""Legionellenschutz automatisch zur waermsten Zeit.

Ab Werk aus. Die meisten Waermepumpen haben ein eigenes Programm mit
Wochenplan. Diese Funktion ist fuer alle gedacht, die es lieber zur
waermsten Zeit laufen lassen wollen.

Ablauf:
1. Faellig ist die Sterilisation "Abstand in Tagen" nach der letzten (beim
   ersten Mal nach dem Einschalten).
2. Gesucht wird zuerst der waermste Tag von heute bis zum Faelligkeitstag,
   dann an diesem Tag die waermste Stunde. Fuer Tage, die die stuendliche
   Vorhersage abdeckt, zaehlt die hoechste Stundentemperatur, fuer spaetere
   Tage die Hoechsttemperatur der Tagesvorhersage. Solange die Stunden des
   gewaehlten Tages noch nicht vorhergesagt sind, gilt vorlaeufig 14 Uhr.
   Wetterquelle ist dieselbe wie beim Warmwasser.
3. Umgeplant wird erst, wenn ein anderer Tag oder eine andere Stunde um
   mindestens 0,5 K waermer vorhergesagt wird. 60 Minuten vor dem Start
   steht der Plan fest.
4. Ohne Wettervorhersage laeuft die Sterilisation am Faelligkeitstag um
   14 Uhr (ist der Tag schon vorbei, sofort).
5. Gestartet wird das Programm der Waermepumpe (SetForceSterilization=1).
   Temperatur (TOP70) und Haltezeit (TOP71) kommen aus ihren Einstellungen.
   Die Integration setzt keine Temperatur.
6. Die Integration wartet, solange eine erzwungene Warmwasserladung laeuft
   oder SG-Ready Zustand 1 (Sperre) meldet.
7. Ende: wenn TOP69 wieder 0 meldet. Laeuft das Programm laenger als die
   Hoechstdauer der Warmwasserladung plus TOP71, wird es mit
   SetForceSterilization=0 beendet, wiederholt bis TOP69 0 meldet.
   Waehrend des Laufs wird die hoechste Speichertemperatur (TOP10) gemerkt.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .api import HeishamonBefehlFehler
from .const import DEFAULT_LEGIONELLA_DAYS
from .sgready import SPERRE
from .warmwasser import (
    ANNAHME_FRIST,
    FESTGELEGT_VOR,
    MODI_MIT_WARMWASSER,
    PRUEF_TAKT,
    UMPLANEN_AB_KELVIN,
    VORHERSAGE_TAKT,
    _eintraege,
    _zahl,
)

_LOGGER = logging.getLogger(__name__)

BEFEHL = "SetForceSterilization"
ZUSTAND_TOPIC = "TOP69"
# Uhrzeit, solange die Stunden des Tages nicht vorhergesagt sind, und ohne
# Vorhersage
ERSATZ_UHRZEIT = time(14, 0)

# Statuswerte (Attribut "status" am Sensor)
AUS = "aus"
GEPLANT = "geplant"
LAEUFT = "laeuft"
ERLEDIGT = "erledigt"
ABGEBROCHEN_DAUER = "beendet_hoechstdauer"
NICHT_ANGENOMMEN = "nicht_angenommen"
UEBERSPRUNGEN_MODUS = "uebersprungen_modus_ohne_warmwasser"
WARTET_SPERRE = "wartet_sg_ready_sperre"
WARTET_WARMWASSER = "wartet_warmwasserladung"
FEHLER = "fehler_befehl"
BEENDEN_FEHLT = "beenden_nicht_bestaetigt"
OHNE_VORHERSAGE = "geplant_ohne_vorhersage"


def _ortszeit(tag: date, uhrzeit: time) -> datetime:
    return datetime.combine(tag, uhrzeit, tzinfo=dt_util.get_default_time_zone())


def tageswerte(
    stuendlich: list[dict[str, Any]] | None,
    taeglich: list[dict[str, Any]] | None,
    jetzt: datetime,
    erster_tag: date,
    letzter_tag: date,
) -> dict[date, tuple[float, datetime | None]]:
    """Je Tag die hoechste Temperatur und, falls bekannt, deren Stunde.

    Stunde None heisst: nur aus der Tagesvorhersage bekannt.
    """
    stundenbeginn = dt_util.as_local(jetzt).replace(minute=0, second=0, microsecond=0)
    werte: dict[date, tuple[float, datetime | None]] = {}
    ende_stuendlich: datetime | None = None
    for zeit, temperatur in sorted(_eintraege(stuendlich or []), key=lambda e: e[0]):
        ende_stuendlich = zeit if ende_stuendlich is None else max(ende_stuendlich, zeit)
        if zeit < stundenbeginn or not erster_tag <= zeit.date() <= letzter_tag:
            continue
        alt = werte.get(zeit.date())
        if alt is None or temperatur > alt[0]:
            werte[zeit.date()] = (temperatur, zeit)
    for zeit, temperatur in _eintraege(taeglich or []):
        tag = zeit.date()
        if not erster_tag <= tag <= letzter_tag:
            continue
        # Tage, deren Stunden voll vorhergesagt sind, nicht ueberschreiben
        if (
            tag in werte
            and ende_stuendlich is not None
            and ende_stuendlich >= _ortszeit(tag, time(23, 0))
        ):
            continue
        # Heute nur aus den Stunden: die Tageshoechsttemperatur kann schon
        # vorbei sein
        if tag == dt_util.as_local(jetzt).date():
            continue
        werte[tag] = (temperatur, None)
    return werte


def bester_tag(
    werte: dict[date, tuple[float, datetime | None]],
) -> tuple[date, float, datetime | None] | None:
    """Waermster Tag, bei Gleichstand der fruehere."""
    beste = None
    for tag in sorted(werte):
        temperatur, stunde = werte[tag]
        if beste is None or temperatur > beste[1]:
            beste = (tag, temperatur, stunde)
    return beste


class LegionellenPlaner:
    """Plant und startet die Sterilisation der Waermepumpe."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        api,
        coordinator,
        warmwasser,
        hoechstdauer_minuten: int,
        sg=None,
    ) -> None:
        self.hass = hass
        self._api = api
        self._coordinator = coordinator
        # Warmwasser-Planer: Wetterquelle und laufende Ladung
        self._warmwasser = warmwasser
        self.sg = sg
        self.hoechstdauer = timedelta(minutes=hoechstdauer_minuten)
        self._store: Store = Store(hass, 1, f"heishamon_lutarym.legionellen.{entry_id}")
        self._hoerer: list = []
        self._abmelden: list = []
        self._letzte_vorhersage: datetime | None = None
        self._beschaeftigt = False
        self._nochmal = False

        # Zustand
        self.aktiv = False
        self.tage = DEFAULT_LEGIONELLA_DAYS
        self.status = AUS
        # Ergebnis des letzten Laufs oder Versuchs (bleibt sichtbar)
        self.ergebnis: str | None = None
        self.geplant: datetime | None = None
        self.vorlaeufig = False
        self.temperatur: float | None = None
        # Tag, ab dem beim ersten Mal gezaehlt wird (Einschalten)
        self.eingeschaltet: date | None = None
        # Start der letzten Sterilisation und die dabei erreichte Temperatur
        self.letzte: datetime | None = None
        self.erreicht: float | None = None
        # Tag eines erfolglosen Versuchs: der naechste folgt fruehestens morgen
        self.versucht_am: date | None = None
        # Laufende Sterilisation
        self.gestartet: datetime | None = None
        self.bestaetigt = False
        self.hoechste: float | None = None
        self.ende_status: str | None = None
        self.ende_gesendet: datetime | None = None

    @property
    def laeuft(self) -> bool:
        return self.gestartet is not None

    # ------------------------------------------------------------ Ablauf

    async def async_start(self) -> None:
        gespeichert = await self._store.async_load() or {}
        self.aktiv = gespeichert.get("aktiv", False)
        self.tage = int(gespeichert.get("tage") or DEFAULT_LEGIONELLA_DAYS)
        for schluessel in ("eingeschaltet", "versucht_am"):
            if gespeichert.get(schluessel):
                setattr(self, schluessel, date.fromisoformat(gespeichert[schluessel]))
        for schluessel in ("letzte", "geplant", "gestartet"):
            if gespeichert.get(schluessel):
                wert = dt_util.parse_datetime(gespeichert[schluessel])
                setattr(self, schluessel, dt_util.as_local(wert) if wert else None)
        self.erreicht = gespeichert.get("erreicht")
        self.ergebnis = gespeichert.get("ergebnis")
        self.temperatur = gespeichert.get("temperatur")
        self.vorlaeufig = gespeichert.get("vorlaeufig", False)
        self.hoechste = gespeichert.get("hoechste")
        self.bestaetigt = gespeichert.get("bestaetigt", False)
        self.ende_status = gespeichert.get("ende_status")
        if self.gestartet is not None:
            self.status = LAEUFT
        elif self.geplant is not None and self.aktiv:
            self.status = OHNE_VORHERSAGE if self.temperatur is None else GEPLANT
        self._abmelden.append(
            async_track_time_interval(self.hass, self._takt, PRUEF_TAKT)
        )
        self._abmelden.append(self._coordinator.async_add_listener(self._neue_daten))
        await self.async_pruefen()

    async def async_stop(self) -> None:
        for abmelden in self._abmelden:
            abmelden()
        self._abmelden.clear()

    def abonnieren(self, hoerer):
        self._hoerer.append(hoerer)

        def abmelden() -> None:
            if hoerer in self._hoerer:
                self._hoerer.remove(hoerer)

        return abmelden

    def _melden(self) -> None:
        for hoerer in list(self._hoerer):
            hoerer()

    async def _speichern(self) -> None:
        def iso(wert):
            return wert.isoformat() if wert is not None else None

        await self._store.async_save(
            {
                "aktiv": self.aktiv,
                "tage": self.tage,
                "eingeschaltet": iso(self.eingeschaltet),
                "versucht_am": iso(self.versucht_am),
                "letzte": iso(self.letzte),
                "erreicht": self.erreicht,
                "ergebnis": self.ergebnis,
                "geplant": iso(self.geplant),
                "vorlaeufig": self.vorlaeufig,
                "temperatur": self.temperatur,
                "gestartet": iso(self.gestartet),
                "bestaetigt": self.bestaetigt,
                "hoechste": self.hoechste,
                "ende_status": self.ende_status,
            }
        )

    def faellig_am(self) -> date:
        """Spaetester Tag der naechsten Sterilisation."""
        if self.letzte is not None:
            basis = dt_util.as_local(self.letzte).date()
        else:
            basis = self.eingeschaltet or dt_util.now().date()
        return basis + timedelta(days=self.tage)

    async def async_setze_aktiv(self, aktiv: bool) -> None:
        self.aktiv = aktiv
        if aktiv and self.eingeschaltet is None:
            self.eingeschaltet = dt_util.now().date()
        if not aktiv:
            self.geplant = None
            self.temperatur = None
            if self.gestartet is not None:
                await self._beenden(AUS)
        self._letzte_vorhersage = None
        await self._speichern()
        await self.async_pruefen()

    async def async_setze_tage(self, tage: int) -> None:
        self.tage = int(tage)
        if self.gestartet is None:
            self.geplant = None
            self.temperatur = None
        self._letzte_vorhersage = None
        await self._speichern()
        await self.async_pruefen()

    async def _takt(self, _jetzt) -> None:
        await self.async_pruefen()

    @callback
    def _neue_daten(self) -> None:
        if self.gestartet is not None:
            self.hass.async_create_task(self.async_pruefen())

    async def async_pruefen(self) -> None:
        if self._beschaeftigt:
            self._nochmal = True
            return
        self._beschaeftigt = True
        try:
            while True:
                self._nochmal = False
                await self._schritt()
                if not self._nochmal:
                    break
        finally:
            self._beschaeftigt = False
        self._melden()

    async def _schritt(self) -> None:
        jetzt = dt_util.now()
        if self.gestartet is not None:
            await self._ueberwachen(jetzt)
            return
        if not self.aktiv:
            self.status = AUS
            return
        # Wie beim Warmwasser zuerst den Start pruefen, dann die Vorhersage
        # neu lesen (Open-Meteo laesst die laufende Stunde weg).
        if await self._faellig_starten(jetzt):
            return
        if (
            self._letzte_vorhersage is None
            or jetzt - self._letzte_vorhersage >= VORHERSAGE_TAKT
        ):
            await self._planen(jetzt)
        await self._faellig_starten(jetzt)

    async def _faellig_starten(self, jetzt: datetime) -> bool:
        if self.geplant is None or jetzt < self.geplant:
            return False
        await self._starten(jetzt)
        return True

    # ------------------------------------------------------------ Planung

    async def _planen(self, jetzt: datetime) -> None:
        self._letzte_vorhersage = jetzt
        if (
            self.geplant is not None
            and not self.vorlaeufig
            and self.temperatur is not None
            and timedelta(0) <= self.geplant - jetzt <= FESTGELEGT_VOR
        ):
            return  # kurz vor dem Start: Plan bleibt fest
        heute = dt_util.as_local(jetzt).date()
        erster_tag = heute + timedelta(days=1) if self.versucht_am == heute else heute
        if self.letzte is not None:
            # Nie zweimal am selben Tag
            erster_tag = max(erster_tag, dt_util.as_local(self.letzte).date() + timedelta(days=1))
        letzter_tag = max(self.faellig_am(), erster_tag)

        stuendlich = await self._warmwasser.vorhersage("hourly")
        taeglich = None
        abgedeckt = max(
            (zeit for zeit, _ in _eintraege(stuendlich or [])), default=None
        )
        if abgedeckt is None or abgedeckt < _ortszeit(letzter_tag, time(23, 0)):
            taeglich = await self._warmwasser.vorhersage("daily")
        werte = tageswerte(stuendlich, taeglich, jetzt, erster_tag, letzter_tag)
        beste = bester_tag(werte)

        if beste is None:
            # Keine Vorhersage: am Faelligkeitstag um 14 Uhr
            plan = _ortszeit(letzter_tag, ERSATZ_UHRZEIT)
            # Ist 14 Uhr am Faelligkeitstag schon vorbei, sofort
            self.geplant = max(plan, jetzt.replace(second=0, microsecond=0))
            self.temperatur = None
            self.vorlaeufig = False
            self.status = OHNE_VORHERSAGE
            await self._speichern()
            return

        tag, temperatur, stunde = beste
        alt = self.geplant
        if alt is not None and self.temperatur is not None and alt.date() in werte:
            alt_temperatur, alt_stunde = werte[alt.date()]
            if alt.date() != tag and temperatur < alt_temperatur + UMPLANEN_AB_KELVIN:
                # Anderer Tag nicht deutlich waermer: Tag behalten
                tag, temperatur, stunde = alt.date(), alt_temperatur, alt_stunde
            if tag == alt.date() and stunde is not None and not self.vorlaeufig:
                # Gleicher Tag: Stunde nur bei deutlich hoeherer Temperatur wechseln
                alt_wert = next(
                    (t for z, t in _eintraege(stuendlich or []) if z == alt), None
                )
                stundenbeginn = jetzt.replace(minute=0, second=0, microsecond=0)
                if (
                    alt_wert is not None
                    and alt >= stundenbeginn
                    and temperatur < alt_wert + UMPLANEN_AB_KELVIN
                ):
                    stunde, temperatur = alt, alt_wert
        if stunde is None:
            self.geplant = _ortszeit(tag, ERSATZ_UHRZEIT)
            self.vorlaeufig = True
        else:
            self.geplant = stunde
            self.vorlaeufig = False
        self.temperatur = temperatur
        self.status = GEPLANT
        await self._speichern()

    # ------------------------------------------------------------ Start, Ende

    async def _starten(self, jetzt: datetime) -> None:
        if self._warmwasser is not None and self._warmwasser.gestartet is not None:
            self.status = WARTET_WARMWASSER
            return
        if self.sg is not None and self.sg.zustand() == SPERRE:
            self.status = WARTET_SPERRE
            return
        data = self._coordinator.data or {}
        modus = _zahl(data.get("TOP4"))
        if modus is None or int(modus) not in MODI_MIT_WARMWASSER:
            # Ohne Warmwasser im Betriebsmodus wird der Speicher nicht
            # geheizt. Neuer Versuch fruehestens morgen.
            self.status = UEBERSPRUNGEN_MODUS
            self.ergebnis = UEBERSPRUNGEN_MODUS
            self._nach_versuch(jetzt)
            await self._speichern()
            return
        try:
            await self._api.async_set_value(BEFEHL, 1)
        except HeishamonBefehlFehler as err:
            _LOGGER.warning("Sterilisation nicht startbar: %s", err)
            self.status = FEHLER
            return  # naechster Versuch im naechsten Takt
        self.gestartet = jetzt
        self.bestaetigt = False
        self.hoechste = _zahl(data.get("TOP10"))
        self.geplant = None
        self.status = LAEUFT
        await self._speichern()
        await self._coordinator.async_request_refresh()

    def _nach_versuch(self, jetzt: datetime) -> None:
        self.versucht_am = dt_util.as_local(jetzt).date()
        self.geplant = None
        self.temperatur = None
        self._letzte_vorhersage = None

    def grenze(self) -> timedelta:
        """Laengste erlaubte Laufzeit: Hoechstdauer plus Haltezeit TOP71."""
        haltezeit = _zahl((self._coordinator.data or {}).get("TOP71")) or 0
        return self.hoechstdauer + timedelta(minutes=max(haltezeit, 0))

    async def _ueberwachen(self, jetzt: datetime) -> None:
        data = self._coordinator.data or {}
        ist = _zahl(data.get("TOP10"))
        if ist is not None and (self.hoechste is None or ist > self.hoechste):
            self.hoechste = ist
        if self.ende_status is not None:
            await self._beenden_pruefen(jetzt)
            return
        zustand = _zahl(data.get(ZUSTAND_TOPIC))
        if zustand is not None and zustand > 0:
            self.bestaetigt = True
        if not self.bestaetigt:
            if jetzt - self.gestartet >= ANNAHME_FRIST:
                await self._beenden(NICHT_ANGENOMMEN)
            return
        if zustand is not None and zustand == 0:
            await self._abschliessen(ERLEDIGT)
            return
        if jetzt - self.gestartet >= self.grenze():
            await self._beenden(ABGEBROCHEN_DAUER)

    async def _abschliessen(self, status: str) -> None:
        jetzt = dt_util.now()
        if status in (ERLEDIGT, ABGEBROCHEN_DAUER):
            self.letzte = self.gestartet
            self.erreicht = self.hoechste
            self.versucht_am = None
            self.geplant = None
            self.temperatur = None
            self._letzte_vorhersage = None
        elif status == NICHT_ANGENOMMEN:
            self._nach_versuch(jetzt)
        self.gestartet = None
        self.bestaetigt = False
        self.ende_status = None
        self.ende_gesendet = None
        self.status = status
        if status != AUS:
            self.ergebnis = status
        await self._speichern()

    async def _beenden(self, status: str) -> None:
        """Beendet das Programm, wiederholt bis TOP69 wieder 0 meldet."""
        self.ende_status = status
        self.ende_gesendet = None
        await self._beenden_pruefen(dt_util.now())

    async def _beenden_pruefen(self, jetzt: datetime) -> None:
        zustand = _zahl((self._coordinator.data or {}).get(ZUSTAND_TOPIC))
        if zustand is not None and zustand == 0:
            await self._abschliessen(self.ende_status or ERLEDIGT)
            return
        if self.ende_gesendet is not None and jetzt - self.ende_gesendet < ANNAHME_FRIST:
            return
        if self.ende_gesendet is not None:
            _LOGGER.warning(
                "Waermepumpe meldet nach %s=0 weiter Sterilisation, sende erneut", BEFEHL
            )
            self.status = BEENDEN_FEHLT
        try:
            await self._api.async_set_value(BEFEHL, 0)
        except HeishamonBefehlFehler as err:
            _LOGGER.warning("Sterilisation nicht beendbar: %s", err)
            self.status = BEENDEN_FEHLT
            return
        self.ende_gesendet = jetzt
        await self._speichern()
        await self._coordinator.async_request_refresh()
