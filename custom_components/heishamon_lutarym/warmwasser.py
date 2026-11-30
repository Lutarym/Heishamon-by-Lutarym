"""Warmwasser zur waermsten Tageszeit laden.

Einmal je Bedarfszeit wird die Warmwasserladung zu der Stunde erzwungen,
fuer die die Wettervorhersage die hoechste Aussentemperatur erwartet. Die
Waermepumpe arbeitet dann mit dem besten Wirkungsgrad.

Bedarfszeit: Warmwasser wird von "benoetigt ab" bis "benoetigt bis"
gebraucht (Time-Entities am Geraet, Standard 18 bis 22 Uhr). Die Ladung
muss zu "benoetigt ab" fertig sein. Gesucht wird deshalb nur zwischen dem
Ende der vorigen Bedarfszeit ("benoetigt bis") und "benoetigt ab" minus
der erwarteten Ladedauer. Die erwartete Ladedauer ist die maximale
Warmwasser-Ladezeit der Waermepumpe (TOP159), hoechstens die eingestellte
Hoechstdauer. Ohne TOP159 gilt die Hoechstdauer.

Ablauf:
1. Die stuendliche Vorhersage der gewaehlten Wetterquelle wird alle
   30 Minuten neu gelesen. Geplant wird die Stunde mit der hoechsten
   Temperatur, die im Startfenster aus den Optionen (Standard 11 bis
   17 Uhr) liegt und rechtzeitig vor "benoetigt ab" fertig wird. Liegt
   keine Stunde des Startfensters in dieser Zeit, hat die Bedarfszeit
   Vorrang und das Startfenster wird nicht beachtet. Ist die naechste
   Bedarfszeit schon versorgt oder reicht die Zeit nicht mehr, wird die
   darauf folgende geplant, sofern die Vorhersage so weit reicht.
2. Ist diese Stunde erreicht und die Bedarfszeit noch nicht versorgt, wird
   SetForceDHW=1 gesendet. Vorher wird geprueft, ob der Betriebsmodus
   Warmwasser enthaelt (laut HeishaMon-Doku Voraussetzung) und ob der
   Speicher den Sollwert noch nicht erreicht hat.
3. Die Waermepumpe beendet das Erzwingen selbst, sobald der Speicher
   ihre Abschalttemperatur erreicht (Panasonic Service-Anleitung, Force
   DHW). Die Integration greift nur ein, wenn die eingestellte
   Hoechstdauer ablaeuft oder der Schalter ausgeschaltet wird. Dann wird
   SetForceDHW=0 gesendet und so lange wiederholt, bis TOP2 0 meldet.

SG-Ready (optional, ab 1.9.0, siehe sgready.py):
- Meldet der Wechselrichter zur geplanten Zeit Zustand 1 (Sperre), wartet
  die Ladung und startet, sobald die Sperre endet, solange die Bedarfszeit
  noch nicht begonnen hat.
- Hat der Speicher seit dem Ende der vorigen Bedarfszeit bei Zustand 3
  oder 4 (PV-Ueberschuss) den Sollwert erreicht, faellt die geplante
  Ladung aus.

Laeuft gerade eine Sterilisation des Legionellenschutzes, wartet die
Ladung, bis sie beendet ist.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .api import HeishamonBefehlFehler
from .sgready import SPERRE, UEBERSCHUSS

_LOGGER = logging.getLogger(__name__)

PRUEF_TAKT = timedelta(minutes=1)
VORHERSAGE_TAKT = timedelta(minutes=30)
# So lange darf die Waermepumpe brauchen, bis sie das Erzwingen in TOP2
# zurueckmeldet. Danach gilt der Befehl als nicht angenommen.
ANNAHME_FRIST = timedelta(minutes=3)
# Ab so viel vor dem geplanten Start wird der Plan nicht mehr verschoben
FESTGELEGT_VOR = timedelta(minutes=60)
# Erst wenn eine andere Stunde um so viel waermer vorhergesagt wird, wird
# umgeplant. Verhindert das Hin und Her bei Zehntelgrad-Aenderungen.
UMPLANEN_AB_KELVIN = 0.5

# Betriebsmodi mit Warmwasser laut TOP4 (MQTT-Topics.md):
# 3 Warmwasser, 4 Heizen + WW, 5 Kuehlen + WW, 6 Auto + WW, 8 Auto (Kuehlen) + WW
MODI_MIT_WARMWASSER = {3, 4, 5, 6, 8}

# Statuswerte (Attribut "status" am Sensor)
GEPLANT = "geplant"
LAEUFT = "laeuft"
ERLEDIGT = "erledigt"
UEBERSPRUNGEN_VOLL = "uebersprungen_speicher_voll"
UEBERSPRUNGEN_MODUS = "uebersprungen_modus_ohne_warmwasser"
UEBERSPRUNGEN_SG = "uebersprungen_sg_ready_geladen"
WARTET_SPERRE = "wartet_sg_ready_sperre"
WARTET_STERILISATION = "wartet_sterilisation"
NICHT_ANGENOMMEN = "nicht_angenommen"
ABGEBROCHEN_DAUER = "beendet_hoechstdauer"
KEINE_VORHERSAGE = "keine_vorhersage"
AUS = "aus"
FEHLER = "fehler_befehl"
BEENDEN_FEHLT = "beenden_nicht_bestaetigt"

ENDSTATUS = {
    ERLEDIGT,
    UEBERSPRUNGEN_VOLL,
    UEBERSPRUNGEN_MODUS,
    UEBERSPRUNGEN_SG,
    NICHT_ANGENOMMEN,
    ABGEBROCHEN_DAUER,
}

# Standard der Bedarfszeit. Mit TOP159 = 60 min ist der spaeteste Start
# 17 Uhr, das entspricht dem bisherigen Startfenster 11 bis 17 Uhr.
STANDARD_BEDARF_AB = time(18, 0)
STANDARD_BEDARF_BIS = time(22, 0)

# Wetterquelle "automatisch": die erste gefundene Wetter-Entity, die eine
# stuendliche Vorhersage liefert. Faellt sie aus, wird die naechste genutzt.
QUELLE_AUTOMATISCH = "auto"
# Bit fuer stuendliche Vorhersage (WeatherEntityFeature.FORECAST_HOURLY)
STUENDLICH = 2


def wetter_quellen(hass: HomeAssistant) -> list[str]:
    """Wetter-Entities mit stuendlicher Vorhersage, Met.no zuerst.

    Gelesen wird aus dem Entity-Register und aus den Zustaenden. So werden
    auch Wetter-Integrationen gefunden, die nach dieser Integration starten.
    """
    register = er.async_get(hass)
    merkmale: dict[str, tuple[int, str | None]] = {}
    for eintrag in list(register.entities.values()):
        if eintrag.domain != "weather" or eintrag.disabled_by is not None:
            continue
        merkmale[eintrag.entity_id] = (
            int(eintrag.supported_features or 0),
            eintrag.platform,
        )
    for zustand in hass.states.async_all("weather"):
        try:
            wert = int(zustand.attributes.get("supported_features") or 0)
        except (TypeError, ValueError):
            wert = 0
        alt = merkmale.get(zustand.entity_id)
        merkmale[zustand.entity_id] = (
            wert or (alt[0] if alt else 0),
            alt[1] if alt else None,
        )
    gefunden = [
        (plattform != "met", entity_id)
        for entity_id, (wert, plattform) in merkmale.items()
        if wert & STUENDLICH
    ]
    return [entity_id for _, entity_id in sorted(gefunden)]


def naechster_bedarf(jetzt: datetime, ab: time) -> datetime:
    """Naechster Beginn der Bedarfszeit nach jetzt (Ortszeit)."""
    lokal = dt_util.as_local(jetzt)
    beginn = lokal.replace(
        hour=ab.hour, minute=ab.minute, second=0, microsecond=0
    )
    if beginn <= lokal:
        beginn = _tag_spaeter(beginn, 1)
    return beginn


def _tag_spaeter(zeit: datetime, tage: int) -> datetime:
    """Gleiche Uhrzeit an einem anderen Tag, auch ueber eine Zeitumstellung."""
    tag = zeit.date() + timedelta(days=tage)
    return datetime.combine(tag, zeit.time(), tzinfo=dt_util.get_default_time_zone())


def ladefenster(
    bedarf: datetime, ab: time, bis: time, ladedauer: timedelta
) -> tuple[datetime, datetime]:
    """Fruehester und spaetester Start fuer die Bedarfszeit ab bedarf.

    Fruehester Start ist das Ende der vorigen Bedarfszeit (benoetigt bis).
    Spaetester Start ist benoetigt ab minus erwartete Ladedauer.
    """
    vorher_bis = datetime.combine(
        bedarf.date(), bis, tzinfo=dt_util.get_default_time_zone()
    )
    if vorher_bis >= bedarf:
        vorher_bis = _tag_spaeter(vorher_bis, -1)
    return vorher_bis, bedarf - ladedauer


def beste_stunde(
    vorhersage: list[dict[str, Any]],
    jetzt: datetime,
    fruehestens: datetime,
    spaetestens: datetime,
    beginn: int = 0,
    ende: int = 23,
) -> tuple[datetime, float] | None:
    """Waermste volle Stunde zwischen fruehestens und spaetestens.

    Bevorzugt werden Stunden im Startfenster beginn bis ende. Liegt keine
    davon in der Zeit, zaehlen alle Stunden der Zeit. Stunden vor der
    aktuellen Stunde zaehlen nicht. Bei gleicher Temperatur gilt die
    fruehere Stunde. Liefert Ortszeit.
    """
    stundenbeginn = dt_util.as_local(jetzt).replace(minute=0, second=0, microsecond=0)
    im_fenster: tuple[datetime, float] | None = None
    alle: tuple[datetime, float] | None = None
    for zeit, temperatur in sorted(_eintraege(vorhersage), key=lambda e: e[0]):
        if zeit < stundenbeginn or zeit < fruehestens or zeit > spaetestens:
            continue
        if alle is None or temperatur > alle[1]:
            alle = (zeit, temperatur)
        if beginn <= zeit.hour <= ende and (
            im_fenster is None or temperatur > im_fenster[1]
        ):
            im_fenster = (zeit, temperatur)
    return im_fenster or alle


def _zahl(wert) -> float | None:
    if wert is None or isinstance(wert, bool):
        return None
    try:
        return float(wert)
    except (TypeError, ValueError):
        return None


def _eintraege(vorhersage: list[dict[str, Any]]):
    """Liefert (Ortszeit, Temperatur) fuer alle lesbaren Eintraege."""
    for eintrag in vorhersage:
        zeit = eintrag.get("datetime")
        if isinstance(zeit, str):
            zeit = dt_util.parse_datetime(zeit)
        temperatur = _zahl(eintrag.get("temperature"))
        if zeit is None or temperatur is None:
            continue
        yield dt_util.as_local(zeit), temperatur


def temperatur_um(vorhersage: list[dict[str, Any]], zeit: datetime) -> float | None:
    """Vorhergesagte Temperatur fuer genau diese Stunde, sonst None."""
    for eintrag_zeit, temperatur in _eintraege(vorhersage):
        if eintrag_zeit == zeit:
            return temperatur
    return None


class WarmwasserPlaner:
    """Plant und steuert die taegliche Warmwasserladung."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        api,
        coordinator,
        wetter_entity: str | None,
        hoechstdauer_minuten: int,
        fenster_beginn: int = 0,
        fenster_ende: int = 23,
        sg=None,
    ) -> None:
        self.hass = hass
        # SG-Ready-Kontakte (sgready.SgReady) oder None
        self.sg = sg
        # Legionellenschutz (legionellen.LegionellenPlaner), wird danach gesetzt
        self.legionellen = None
        # Zuletzt gesehen: Speicher am Sollwert bei SG-Ready 3 oder 4
        self.sg_voll: datetime | None = None
        self._api = api
        self._coordinator = coordinator
        # Wetter-Entity aus den Optionen (bis 1.7.x). Sie ist nur noch der
        # Startwert der Auswahl "Wetterquelle".
        self._wetter_option = wetter_entity or None
        self.wetterquelle = wetter_entity or QUELLE_AUTOMATISCH
        # Zuletzt erfolgreich genutzte Wetter-Entity
        self.wetter_entity: str | None = wetter_entity or None
        self.bedarf_ab: time = STANDARD_BEDARF_AB
        self.bedarf_bis: time = STANDARD_BEDARF_BIS
        # Beginn der Bedarfszeit, fuer die der aktuelle Plan gilt
        self.ziel: datetime | None = None
        self.hoechstdauer = timedelta(minutes=hoechstdauer_minuten)
        # Zeitfenster fuer den Start, volle Stunden, ende einschliesslich
        self.fenster_beginn = fenster_beginn
        self.fenster_ende = fenster_ende
        self._store: Store = Store(hass, 1, f"heishamon_lutarym.warmwasser.{entry_id}")
        self._hoerer: list = []
        self._abmelden: list = []
        self._letzte_vorhersage: datetime | None = None
        self._beschaeftigt = False
        self._nochmal = False

        # Zustand
        self.aktiv = True
        self.geplant: datetime | None = None
        self.hoechsttemperatur: float | None = None
        self.status = AUS
        # Tag der Bedarfszeit, die versorgt ist (auch uebersprungen)
        self.letzte_ladung: date | None = None
        # Start der letzten tatsaechlich erzwungenen Ladung
        self.letzter_start: datetime | None = None
        self.gestartet: datetime | None = None
        self.bestaetigt = False
        # Waehrend des Beendens: Zielstatus und Zeit des letzten Aus-Befehls
        self.ende_status: str | None = None
        self.ende_gesendet: datetime | None = None

    # ------------------------------------------------------------ Ablauf

    async def async_start(self) -> None:
        """Laedt den gespeicherten Zustand und startet die Zeitsteuerung."""
        gespeichert = await self._store.async_load() or {}
        self.aktiv = gespeichert.get("aktiv", True)
        if gespeichert.get("wetterquelle"):
            self.wetterquelle = gespeichert["wetterquelle"]
        elif self._wetter_option is None:
            # Erster Start ab 1.8.0 ohne Wetter-Entity in den Optionen: Die
            # Funktion war bisher abgeschaltet und bleibt aus, bis der
            # Schalter eingeschaltet wird.
            self.aktiv = False
        for schluessel, name in (("bedarf_ab", "bedarf_ab"), ("bedarf_bis", "bedarf_bis")):
            if gespeichert.get(schluessel):
                try:
                    setattr(self, name, time.fromisoformat(gespeichert[schluessel]))
                except ValueError:
                    pass
        if gespeichert.get("ziel"):
            self.ziel = dt_util.parse_datetime(gespeichert["ziel"])
            if self.ziel is not None:
                self.ziel = dt_util.as_local(self.ziel)
        if gespeichert.get("letzte_ladung"):
            self.letzte_ladung = date.fromisoformat(gespeichert["letzte_ladung"])
        if gespeichert.get("letzter_start"):
            self.letzter_start = dt_util.parse_datetime(gespeichert["letzter_start"])
        if gespeichert.get("sg_voll"):
            self.sg_voll = dt_util.parse_datetime(gespeichert["sg_voll"])
        if gespeichert.get("geplant"):
            # Plan ueber einen Neustart retten. Sonst fehlt nach einem
            # Neustart in der geplanten Stunde diese Stunde in der Vorhersage.
            self.geplant = dt_util.parse_datetime(gespeichert["geplant"])
            self.hoechsttemperatur = gespeichert.get("hoechsttemperatur")
            if self.geplant is not None:
                self.geplant = dt_util.as_local(self.geplant)
                if not self._plan_passt(self.geplant, self.ziel):
                    # Zeitfenster, Bedarfszeit oder Ladedauer geaendert: neu planen
                    self.geplant = None
                    self.hoechsttemperatur = None
                    self.ziel = None
                else:
                    self.status = GEPLANT
        if gespeichert.get("gestartet"):
            # Home Assistant wurde waehrend einer Ladung neu gestartet:
            # weiter ueberwachen, damit sie sauber beendet wird.
            self.gestartet = dt_util.parse_datetime(gespeichert["gestartet"])
            self.bestaetigt = gespeichert.get("bestaetigt", False)
            self.status = LAEUFT
            if gespeichert.get("ende_status"):
                # Neustart waehrend des Beendens: Aus-Befehl sofort erneut senden
                self.ende_status = gespeichert["ende_status"]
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
        await self._store.async_save(
            {
                "aktiv": self.aktiv,
                "letzte_ladung": self.letzte_ladung.isoformat() if self.letzte_ladung else None,
                "gestartet": self.gestartet.isoformat() if self.gestartet else None,
                "letzter_start": (
                    self.letzter_start.isoformat() if self.letzter_start else None
                ),
                "bestaetigt": self.bestaetigt,
                "ende_status": self.ende_status,
                "geplant": self.geplant.isoformat() if self.geplant else None,
                "hoechsttemperatur": self.hoechsttemperatur,
                "ziel": self.ziel.isoformat() if self.ziel else None,
                "wetterquelle": self.wetterquelle,
                "bedarf_ab": self.bedarf_ab.isoformat(),
                "bedarf_bis": self.bedarf_bis.isoformat(),
                "sg_voll": self.sg_voll.isoformat() if self.sg_voll else None,
            }
        )

    async def async_setze_aktiv(self, aktiv: bool) -> None:
        """Schaltet die Funktion ein oder aus. Eine laufende Ladung wird beendet."""
        self.aktiv = aktiv
        if aktiv:
            # Sofort planen, nicht erst beim naechsten Lesen der Vorhersage
            self._letzte_vorhersage = None
        if not aktiv and self.gestartet is not None:
            await self._beenden(AUS)
        await self._speichern()
        await self.async_pruefen()

    # ------------------------------------------------ Bedarfszeit, Quelle

    def ladedauer(self) -> timedelta:
        """Erwartete Dauer einer Ladung fuer den spaetesten Start.

        Die maximale Warmwasser-Ladezeit der Waermepumpe (TOP159) ist die
        laengste moegliche Ladung, danach bricht sie selbst ab. Die
        Hoechstdauer der Integration begrenzt zusaetzlich.
        """
        top159 = _zahl((self._coordinator.data or {}).get("TOP159"))
        if top159 is not None and top159 > 0:
            return min(timedelta(minutes=top159), self.hoechstdauer)
        return self.hoechstdauer

    def _ziel_fuer(self, jetzt: datetime) -> datetime:
        """Beginn der naechsten Bedarfszeit, die noch nicht versorgt ist."""
        ziel = naechster_bedarf(jetzt, self.bedarf_ab)
        if self.letzte_ladung == ziel.date():
            ziel = _tag_spaeter(ziel, 1)
        return ziel

    def _plan_passt(self, plan: datetime | None, ziel: datetime | None) -> bool:
        """Liegt der Plan im Ladefenster seiner Bedarfszeit und im Startfenster?"""
        if plan is None or ziel is None or ziel.time() != self.bedarf_ab:
            return False
        fruehestens, spaetestens = ladefenster(
            ziel, self.bedarf_ab, self.bedarf_bis, self.ladedauer()
        )
        if not fruehestens <= plan <= spaetestens:
            return False
        if self.fenster_beginn <= plan.hour <= self.fenster_ende:
            return True
        # Ausserhalb des Startfensters nur, wenn keine Stunde davon passt
        stunde = fruehestens.replace(minute=0, second=0, microsecond=0)
        while stunde <= spaetestens:
            if stunde >= fruehestens and self.fenster_beginn <= stunde.hour <= self.fenster_ende:
                return False
            stunde += timedelta(hours=1)
        return True

    def quellen(self) -> list[str]:
        """Waehlbare Wetterquellen: automatisch und alle gefundenen."""
        liste = [QUELLE_AUTOMATISCH, *wetter_quellen(self.hass)]
        if self.wetterquelle not in liste:
            liste.append(self.wetterquelle)
        return liste

    async def async_setze_bedarf(
        self, ab: time | None = None, bis: time | None = None
    ) -> None:
        """Aendert die Bedarfszeit und plant neu."""
        if ab is not None:
            self.bedarf_ab = ab.replace(second=0, microsecond=0, tzinfo=None)
        if bis is not None:
            self.bedarf_bis = bis.replace(second=0, microsecond=0, tzinfo=None)
        await self._neu_planen()

    async def async_setze_quelle(self, quelle: str) -> None:
        """Aendert die Wetterquelle und plant neu."""
        self.wetterquelle = quelle
        if quelle != QUELLE_AUTOMATISCH:
            self.wetter_entity = quelle
        await self._neu_planen()

    async def _neu_planen(self) -> None:
        if self.gestartet is None:
            self.geplant = None
            self.hoechsttemperatur = None
            self.ziel = None
        self._letzte_vorhersage = None
        await self._speichern()
        await self.async_pruefen()

    async def _takt(self, _jetzt) -> None:
        await self.async_pruefen()

    @callback
    def _neue_daten(self) -> None:
        self._sg_merken()
        # Das Ende einer Ladung schnell erkennen, nicht erst im Minutentakt
        if self.gestartet is not None:
            self.hass.async_create_task(self.async_pruefen())

    def sg_zustand(self) -> int | None:
        return self.sg.zustand() if self.sg is not None else None

    @callback
    def _sg_merken(self) -> None:
        """Merkt sich, wann der Speicher bei PV-Ueberschuss voll war."""
        if self.sg_zustand() not in UEBERSCHUSS:
            return
        data = self._coordinator.data or {}
        ist = _zahl(data.get("TOP10"))
        soll = _zahl(data.get("TOP9"))
        if ist is None or soll is None or ist < soll:
            return
        jetzt = dt_util.now()
        alt = self.sg_voll
        self.sg_voll = jetzt
        # Nicht bei jeder Abfrage speichern, nur beim ersten Mal je halbe Stunde
        if alt is None or jetzt - alt >= timedelta(minutes=30):
            self.hass.async_create_task(self._speichern())

    def _sg_geladen(self) -> bool:
        """War der Speicher seit Ende der vorigen Bedarfszeit per SG-Ready voll?"""
        if self.sg is None or self.sg_voll is None or self.ziel is None:
            return False
        fruehestens, _ = ladefenster(
            self.ziel, self.bedarf_ab, self.bedarf_bis, self.ladedauer()
        )
        return self.sg_voll >= fruehestens

    async def async_pruefen(self) -> None:
        """Ein Pruefschritt: Vorhersage, Start oder Ende einer Ladung."""
        if self._beschaeftigt:
            # Waehrend einer Pruefung eingetroffene Daten nicht verlieren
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

        # Zuerst pruefen, ob die geplante Stunde erreicht ist. Erst danach
        # die Vorhersage lesen: Manche Wetterdienste (etwa Open-Meteo in Home
        # Assistant) lassen die laufende Stunde aus der Vorhersage fallen,
        # sobald sie begonnen hat. Ein Neulesen genau dann wuerde die
        # Ladung auf die naechste Stunde verschieben.
        if await self._faellig_starten(jetzt):
            return

        if (
            self._letzte_vorhersage is None
            or jetzt - self._letzte_vorhersage >= VORHERSAGE_TAKT
            # Bedarfszeit begonnen oder schon versorgt: sofort weiter planen
            or (self.geplant is not None and self._ziel_veraltet(jetzt))
        ):
            await self._vorhersage_lesen(jetzt)

        await self._faellig_starten(jetzt)

    def _ziel_veraltet(self, jetzt: datetime) -> bool:
        """Gilt der Plan fuer eine begonnene oder schon versorgte Bedarfszeit?"""
        return (
            self.ziel is None
            or jetzt >= self.ziel
            or self.letzte_ladung == self.ziel.date()
        )

    async def _faellig_starten(self, jetzt: datetime) -> bool:
        """Startet die Ladung, wenn die geplante Zeit erreicht ist.

        Gestartet wird nur, solange die Bedarfszeit noch nicht begonnen hat.
        """
        if (
            self.geplant is None
            or self._ziel_veraltet(jetzt)
            or jetzt < self.geplant
        ):
            return False
        await self._starten(jetzt)
        return True

    async def _vorhersage_holen(self) -> list[dict[str, Any]] | None:
        """Stuendliche Vorhersage der gewaehlten Quelle, None bei Ausfall."""
        return await self.vorhersage("hourly")

    async def vorhersage(self, art: str) -> list[dict[str, Any]] | None:
        """Vorhersage (hourly oder daily) der gewaehlten Quelle, None bei Ausfall.

        Auch der Legionellenschutz liest hierueber, damit beide dieselbe
        Wetterquelle nutzen.
        """
        if self.wetterquelle == QUELLE_AUTOMATISCH:
            kandidaten = wetter_quellen(self.hass)
            if self.wetter_entity in kandidaten:
                # Die zuletzt funktionierende Quelle zuerst, damit die
                # Temperaturen beim Umplanen vergleichbar bleiben
                kandidaten.remove(self.wetter_entity)
                kandidaten.insert(0, self.wetter_entity)
        else:
            kandidaten = [self.wetterquelle]
        for entity_id in kandidaten:
            try:
                antwort = await self.hass.services.async_call(
                    "weather",
                    "get_forecasts",
                    {"entity_id": entity_id, "type": art},
                    blocking=True,
                    return_response=True,
                )
                vorhersage = antwort[entity_id]["forecast"]
            except (HomeAssistantError, KeyError, TypeError) as err:
                _LOGGER.warning(
                    "Vorhersage (%s) von %s nicht lesbar: %s", art, entity_id, err
                )
                continue
            if not vorhersage:
                _LOGGER.warning("Vorhersage (%s) von %s ist leer", art, entity_id)
                continue
            if art == "hourly":
                self.wetter_entity = entity_id
            return vorhersage
        if not kandidaten:
            _LOGGER.warning("Keine Wetter-Entity mit stuendlicher Vorhersage gefunden")
        return None

    async def _vorhersage_lesen(self, jetzt: datetime) -> None:
        self._letzte_vorhersage = jetzt
        vorhersage = await self._vorhersage_holen()
        if vorhersage is None:
            # Einen gueltigen Plan wegen eines Aussetzers nicht verwerfen
            if self.geplant is None or self._ziel_veraltet(jetzt):
                self.geplant = None
                self.hoechsttemperatur = None
                self.ziel = None
                self.status = KEINE_VORHERSAGE
            return
        ladedauer = self.ladedauer()
        beste = None
        ziel = self._ziel_fuer(jetzt)
        # Naechste Bedarfszeit, und wenn die Zeit dafuer nicht mehr reicht,
        # die darauf folgende
        for _ in range(2):
            fruehestens, spaetestens = ladefenster(
                ziel, self.bedarf_ab, self.bedarf_bis, ladedauer
            )
            beste = beste_stunde(
                vorhersage,
                jetzt,
                fruehestens,
                spaetestens,
                self.fenster_beginn,
                self.fenster_ende,
            )
            if beste is not None or spaetestens >= jetzt:
                break
            ziel = _tag_spaeter(ziel, 1)
        if beste is None:
            # Vorhersage reicht nicht weit genug oder keine Stunde passt
            self.geplant = None
            self.hoechsttemperatur = None
            self.ziel = None
            await self._speichern()
            return
        alt = self.geplant
        if alt is not None and self.ziel == ziel and alt >= jetzt:
            if alt - jetzt <= FESTGELEGT_VOR:
                # Kurz vor dem Start: Plan bleibt fest
                return
            alt_temperatur = temperatur_um(vorhersage, alt)
            if (
                alt_temperatur is not None
                and beste[1] < alt_temperatur + UMPLANEN_AB_KELVIN
            ):
                # Neue Stunde nicht deutlich waermer: Plan behalten
                self.hoechsttemperatur = alt_temperatur
                return
        self.geplant, self.hoechsttemperatur = beste
        self.ziel = ziel
        await self._speichern()
        # Das Ergebnis der letzten Ladung bleibt bis zum Ende ihres Tages sichtbar
        if not (
            self.status in ENDSTATUS
            and self.letzte_ladung is not None
            and self.letzte_ladung >= jetzt.date()
        ):
            self.status = GEPLANT

    async def _starten(self, jetzt: datetime) -> None:
        data = self._coordinator.data or {}
        heute = self.ziel.date()
        if self.legionellen is not None and self.legionellen.laeuft:
            # Die Sterilisation heizt den Speicher ohnehin. Danach wird
            # erneut geprueft, meist ist er dann voll.
            self.status = WARTET_STERILISATION
            return
        if self.sg_zustand() == SPERRE:
            # Der Wechselrichter sperrt die Waermepumpe: warten, bis die
            # Sperre endet. Geprueft wird jede Minute.
            self.status = WARTET_SPERRE
            return
        if self._sg_geladen():
            self.status = UEBERSPRUNGEN_SG
            self.letzte_ladung = heute
            await self._speichern()
            return
        modus = _zahl(data.get("TOP4"))
        if modus is None or int(modus) not in MODI_MIT_WARMWASSER:
            # Laut HeishaMon-Doku wirkt SetForceDHW nur mit Warmwasser im Modus
            self.status = UEBERSPRUNGEN_MODUS
            self.letzte_ladung = heute
            await self._speichern()
            return
        ist = _zahl(data.get("TOP10"))
        soll = _zahl(data.get("TOP9"))
        if ist is not None and soll is not None and ist >= soll:
            self.status = UEBERSPRUNGEN_VOLL
            self.letzte_ladung = heute
            await self._speichern()
            return
        try:
            await self._api.async_set_value("SetForceDHW", 1)
        except HeishamonBefehlFehler as err:
            _LOGGER.warning("Warmwasser erzwingen fehlgeschlagen: %s", err)
            self.status = FEHLER
            return  # naechster Versuch im naechsten Takt
        self.gestartet = jetzt
        self.letzter_start = jetzt
        self.bestaetigt = False
        self.letzte_ladung = heute
        self.status = LAEUFT
        await self._speichern()
        await self._coordinator.async_request_refresh()

    async def _ueberwachen(self, jetzt: datetime) -> None:
        if self.ende_status is not None:
            await self._beenden_pruefen(jetzt)
            return
        data = self._coordinator.data or {}
        erzwungen = _zahl(data.get("TOP2"))

        if erzwungen is not None and erzwungen > 0:
            self.bestaetigt = True

        if not self.bestaetigt:
            if jetzt - self.gestartet >= ANNAHME_FRIST:
                await self._beenden(NICHT_ANGENOMMEN)
            return
        if erzwungen is not None and erzwungen == 0:
            # Die Waermepumpe hat das Erzwingen selbst beendet
            await self._beenden(ERLEDIGT)
            return
        # Bewusst kein Abbruch bei Erreichen des Sollwerts: Laut Panasonic
        # beendet die Waermepumpe das Erzwingen selbst, sobald der Speicher
        # die Abschalttemperatur erreicht (ohne Heizstab Sollwert + 1 Grad
        # fuer 20 Sekunden). Ein Abbruch vorher unterbricht ihre Ladung.
        if jetzt - self.gestartet >= self.hoechstdauer:
            await self._beenden(ABGEBROCHEN_DAUER)

    async def _beenden(self, status: str) -> None:
        """Beendet das Erzwingen und prueft danach, ob es wirklich aus ist.

        HeishaMon bestaetigt jeden Befehl, auch wenn die Waermepumpe ihn
        nicht umsetzt. Deshalb gilt die Ladung erst als beendet, wenn TOP2
        wieder 0 meldet. Bis dahin wird der Aus-Befehl wiederholt.
        """
        self.ende_status = status
        self.ende_gesendet = None
        await self._beenden_pruefen(dt_util.now())

    async def _beenden_pruefen(self, jetzt: datetime) -> None:
        erzwungen = _zahl((self._coordinator.data or {}).get("TOP2"))
        if erzwungen is not None and erzwungen == 0:
            self.gestartet = None
            self.bestaetigt = False
            self.status = self.ende_status
            self.ende_status = None
            self.ende_gesendet = None
            await self._speichern()
            return
        if self.ende_gesendet is not None and jetzt - self.ende_gesendet < ANNAHME_FRIST:
            return  # Rueckmeldung abwarten
        if self.ende_gesendet is not None:
            # Aus-Befehl wurde nicht umgesetzt: sichtbar machen und wiederholen
            _LOGGER.warning(
                "Waermepumpe meldet nach SetForceDHW=0 weiter erzwungenes Warmwasser, "
                "sende erneut"
            )
            self.status = BEENDEN_FEHLT
        try:
            await self._api.async_set_value("SetForceDHW", 0)
        except HeishamonBefehlFehler as err:
            _LOGGER.warning("Erzwungenes Warmwasser nicht beendbar: %s", err)
            self.status = BEENDEN_FEHLT
            return  # naechster Versuch im naechsten Takt
        self.ende_gesendet = jetzt
        await self._speichern()
        await self._coordinator.async_request_refresh()
