"""Bedarfszeit fuer Warmwasser: benoetigt ab und benoetigt bis."""
from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Geraet, HeishamonEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Legt die Bedarfszeit an, wenn der Warmwasser-Planer laeuft."""
    data = hass.data[DOMAIN][entry.entry_id]
    planer = data.get("warmwasser")
    if planer is None:
        return
    async_add_entities(
        [
            HeishamonBedarfszeit(data["coordinator"], data["geraet"], planer, "ab"),
            HeishamonBedarfszeit(data["coordinator"], data["geraet"], planer, "bis"),
        ]
    )


class HeishamonBedarfszeit(HeishamonEntity, TimeEntity):
    """Ab oder bis wann Warmwasser benoetigt wird.

    Die Ladung zur waermsten Tageszeit ist zu "benoetigt ab" fertig und
    laeuft nicht zwischen "benoetigt ab" und "benoetigt bis". Der Wert wird
    vom Planer gespeichert und bleibt nach einem Neustart erhalten.
    """

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, geraet: Geraet, planer, art: str) -> None:
        super().__init__(coordinator, geraet)
        self._planer = planer
        self._art = art
        schluessel = "dhw_needed_from" if art == "ab" else "dhw_needed_until"
        self._attr_translation_key = schluessel
        self._attr_icon = "mdi:clock-start" if art == "ab" else "mdi:clock-end"
        self._ids("time", schluessel)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._planer.abonnieren(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        """Die Einstellung ist unabhaengig von der Erreichbarkeit der Platine."""
        return True

    @property
    def native_value(self) -> time:
        return self._planer.bedarf_ab if self._art == "ab" else self._planer.bedarf_bis

    async def async_set_value(self, value: time) -> None:
        if self._art == "ab":
            await self._planer.async_setze_bedarf(ab=value)
        else:
            await self._planer.async_setze_bedarf(bis=value)
