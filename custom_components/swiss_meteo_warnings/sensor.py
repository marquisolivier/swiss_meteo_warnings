"""Definition of Swiss Meteo Warning sensor platform."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, LOGGER
from .swissmeteowarningsclient import SwissMeteoWarning, WarningType, WarningLevel

from .coordinator import SwissMeteoWarningsCoordinator

@dataclass
class SwissMeteoWarningsEntityDescription(SensorEntityDescription):
    """Describes Swiss Meteo Warning sensor entity."""

# Keys must match those in the data dictionary
SENSOR_TYPES: list[SwissMeteoWarningsEntityDescription] = [
    SwissMeteoWarningsEntityDescription(
        key=WarningType.WIND,
        translation_key="wind",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-windy",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.THUNDERSTORM,
        translation_key="thunderstorm",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-lightning",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.RAIN,
        translation_key="rain",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-pouring",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.SNOW,
        translation_key="snow",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:snowflake",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.SLIPPERY_ROADS,
        translation_key="slippery_roads",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:road-variant",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.HEAT_WAVE,
        translation_key="heat_wave",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:heat-wave",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.FOREST_FIRE,
        translation_key="forest_fire",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fire",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.FLOOD,
        translation_key="flood",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:home-flood",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.AVALANCHES,
        translation_key="avalanches",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:landslide",
    ),
    SwissMeteoWarningsEntityDescription(
        key=WarningType.EARTHQUAKE,
        translation_key="earthquake",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:earth",
    ),
]


def _as_isoformat(value: datetime) -> str | None:
    """Format a validity timestamp (naive UTC), None if the API sent none."""
    if value in (datetime.min, datetime.max):
        return None
    return value.replace(tzinfo=timezone.utc).isoformat()


def _warning_attributes(warning: SwissMeteoWarning) -> dict[str, Any]:
    """Return the state attributes describing a single warning."""
    return {
        "level": int(warning.level),
        "valid_from": _as_isoformat(warning.valid_from),
        "valid_to": _as_isoformat(warning.valid_to),
        "outlook": warning.outlook,
    }


async def async_setup_entry(
    hass: HomeAssistant,
    config: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensor entities based on a config entry."""
    LOGGER.debug("Swiss Meteo Warnings - sensor - async_setup_entry")

    coordinator = hass.data[DOMAIN][config.entry_id]

    entities: list[SwissMeteoWarningSensor] = []

    for description in SENSOR_TYPES:
        entities.append(SwissMeteoWarningSensor(coordinator, description))

    async_add_entities(entities)


class SwissMeteoWarningSensor(CoordinatorEntity, SensorEntity):
    """Representation of a Sensor."""

    LOGGER.debug("Swiss Meteo Warnings - sensor")
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SwissMeteoWarningsCoordinator,
        description: SwissMeteoWarningsEntityDescription,
    ) -> None:
        """Initialize a single sensor."""
        LOGGER.debug("Swiss Meteo Warnings - sensor - __init__")
        super().__init__(coordinator)
        self.entity_description: SwissMeteoWarningsEntityDescription = description

        #self._attr_device_info = coordinator.client.post_code
        self._attr_unique_id = f"{coordinator.client.post_code}_{description.key.name}"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return validity of the warnings of this type.

        valid_from, valid_to and outlook belong to the warning the state is
        taken from, "warnings" lists all warnings of this type.
        """
        warnings = [
            _warning_attributes(warning)
            for warning in self.coordinator.data or []
            if warning.type is self.entity_description.key
        ]
        current = warnings[0] if warnings else {}
        return {
            "valid_from": current.get("valid_from"),
            "valid_to": current.get("valid_to"),
            "outlook": current.get("outlook"),
            "warnings": warnings,
        }

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        LOGGER.debug("Swiss Meteo Warnings - sensor - _handle_coordinator_update")
        warnings = list[SwissMeteoWarning](self.coordinator.data)

        warning_level = WarningLevel.NONE
        if len(warnings) > 0:
            warning = next((w for w in warnings if w.type is self.entity_description.key), None)
            if warning is not None:
                warning_level = warning.level

        LOGGER.debug("Swiss Meteo Warnings - sensor - level")
        self._attr_native_value = int(warning_level)
        LOGGER.debug("%s is %s (%s)", self.entity_description.key.name,
            warning_level.name,
            self._attr_native_value
        )

        self.async_write_ha_state()

