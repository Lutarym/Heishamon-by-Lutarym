"""SG-Ready-Zustand aus zwei Entities in Home Assistant lesen.

Viele Wechselrichter und Energiemanager steuern die Waermepumpe ueber
die zwei SG-Ready-Kontakte. Bei einer echten Optional-Platine meldet
HeishaMon diesen Zustand nicht. Die Integration liest ihn deshalb aus zwei
frei waehlbaren Entities (Schalter, Binaersensor oder Helfer), an =
Kontakt geschlossen.

Zuordnung der Kontakte zu den Betriebszustaenden (SMA, Konfiguration der
SG-Ready-Schnittstelle, und E3/DC, SG-Ready-Dokumentation V1.3):

    Kontakt 1  Kontakt 2  Zustand
    an         aus        1 Sperre
    aus        aus        2 Normalbetrieb
    aus        an         3 Einschaltempfehlung (PV-Ueberschuss)
    an         an         4 Anlaufbefehl

Benennt ein Geraet die Kontakte andersherum, werden die zwei Felder in den
Optionen getauscht.
"""
from __future__ import annotations

from homeassistant.core import HomeAssistant

SPERRE = 1
NORMAL = 2
EMPFEHLUNG = 3
ANLAUF = 4

# Zustaende, in denen der Wechselrichter mehr Betrieb wuenscht
UEBERSCHUSS = (EMPFEHLUNG, ANLAUF)

# Schluessel fuer den Enum-Sensor und die Uebersetzungen
NAMEN = {SPERRE: "blocked", NORMAL: "normal", EMPFEHLUNG: "recommended", ANLAUF: "ordered"}

_AN = {"on", "true", "1", "closed", "geschlossen"}
_AUS = {"off", "false", "0", "open", "offen"}


def kontakt(hass: HomeAssistant, entity_id: str) -> bool | None:
    """True = geschlossen, False = offen, None = unbekannt."""
    zustand = hass.states.get(entity_id)
    if zustand is None:
        return None
    wert = str(zustand.state).strip().lower()
    if wert in _AN:
        return True
    if wert in _AUS:
        return False
    return None


def zustand_aus(k1: bool | None, k2: bool | None) -> int | None:
    """Betriebszustand 1 bis 4 aus beiden Kontakten, None wenn unbekannt."""
    if k1 is None or k2 is None:
        return None
    if k1 and not k2:
        return SPERRE
    if not k1 and not k2:
        return NORMAL
    if not k1 and k2:
        return EMPFEHLUNG
    return ANLAUF


class SgReady:
    """Liest die zwei gewaehlten Kontakt-Entities."""

    def __init__(self, hass: HomeAssistant, kontakt_1: str, kontakt_2: str) -> None:
        self.hass = hass
        self.kontakt_1 = kontakt_1
        self.kontakt_2 = kontakt_2

    @property
    def entities(self) -> list[str]:
        return [self.kontakt_1, self.kontakt_2]

    def zustand(self) -> int | None:
        return zustand_aus(
            kontakt(self.hass, self.kontakt_1), kontakt(self.hass, self.kontakt_2)
        )
