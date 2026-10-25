"""Sleep schedule (time entities) for Pawsync Feeder."""

from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity, TimeEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import PawsyncDevice
from .coordinator import PawsyncConfigEntry, PawsyncCoordinator
from .entity import PawsyncEntity, setup_device_entities
from .switch import require_sleep_schedule, sleep_schedule

PARALLEL_UPDATES = 1

START = "startClkSec"
END = "endClkSec"

DESCRIPTIONS = (
    TimeEntityDescription(
        key="sleep_start", translation_key="sleep_start", entity_category=EntityCategory.CONFIG
    ),
    TimeEntityDescription(
        key="sleep_end", translation_key="sleep_end", entity_category=EntityCategory.CONFIG
    ),
)


def secs_to_time(secs: int) -> time:
    secs = int(secs) % 86400
    return time(secs // 3600, (secs % 3600) // 60)


def time_to_secs(value: time) -> int:
    return value.hour * 3600 + value.minute * 60


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PawsyncConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    setup_device_entities(
        entry.runtime_data,
        entry,
        async_add_entities,
        lambda c, d: [PawsyncSleepTime(c, d, desc) for desc in DESCRIPTIONS],
    )


class PawsyncSleepTime(PawsyncEntity, TimeEntity):
    def __init__(
        self,
        coordinator: PawsyncCoordinator,
        device: PawsyncDevice,
        description: TimeEntityDescription,
    ) -> None:
        super().__init__(coordinator, device, description.key)
        self.entity_description = description
        self._field = START if description.key == "sleep_start" else END

    @property
    def available(self) -> bool:
        return super().available and sleep_schedule(self.device) is not None

    @property
    def native_value(self) -> time | None:
        schedule = sleep_schedule(self.device)
        if schedule is None:
            return None
        return secs_to_time(schedule[1] if self._field == START else schedule[2])

    async def async_set_value(self, value: time) -> None:
        enabled, start, end = require_sleep_schedule(self.device)
        if self._field == START:
            start = time_to_secs(value)
        else:
            end = time_to_secs(value)
        await self._command(
            self.coordinator.client.set_sleep_mode(self.device, enabled, start, end),
            {"sleepMode": {START: start, END: end}},
        )
