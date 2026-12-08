"""Switch platform for Broadlink Magic Home."""

from typing import Any, override

from broadlink_magic import DeviceKind, ImportedDevice, RMProfile
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, device_identifier, rm_device_identifier
from .coordinator import BroadLinkMagicConfigEntry, FamilyCoordinator
from .entity import BroadLinkMagicEntity
from .helpers import rm_relay_channels


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BroadLinkMagicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up imported switch panels and plugs."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(
                BroadLinkMagicSwitch(
                    coordinator,
                    device,
                    channel,
                )
                for device in coordinator.family.switch_devices
                for channel in range(device.channel_count)
            ),
            *(
                BroadLinkMagicRMPowerSwitch(
                    coordinator,
                    device,
                )
                for device in coordinator.family.rm_power_devices
                if device.rm_profile in {RMProfile.WATER_HEATER, RMProfile.HUMIDIFIER}
            ),
            *(
                BroadLinkMagicRMRelaySwitch(
                    coordinator,
                    device,
                    channel,
                )
                for device in coordinator.family.rm_relay_devices
                for channel in rm_relay_channels(device)
            ),
        ]
    )


class BroadLinkMagicSwitch(BroadLinkMagicEntity, SwitchEntity):
    """One channel of an imported switch panel or plug."""

    _attr_is_on = False

    def __init__(
        self,
        coordinator: FamilyCoordinator,
        device: ImportedDevice,
        channel: int,
    ) -> None:
        """Initialize one switch channel."""
        super().__init__(coordinator)
        self._device = device
        self._channel = channel
        self._seen_report_serial = 0
        self._area_name = coordinator.room_name(device.room_id)
        if device.channel_count == 1:
            self._attr_name = None
        elif channel < len(device.channel_names) and device.channel_names[channel]:
            self._attr_name = device.channel_names[channel]
        else:
            self._attr_translation_key = "channel"
            self._attr_translation_placeholders = {"channel": str(channel + 1)}
        self._attr_unique_id = (
            f"{coordinator.family.family_id}_{device.stable_id}_{channel}"
        )
        model = (
            "Magic Home Plug" if device.kind is DeviceKind.PLUG else "Magic Home Switch"
        )
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_identifier(device.stable_id))},
            manufacturer="BroadLink",
            model=model,
            name=device.name,
            suggested_area=self._area_name,
            via_device_id=self._family_device_id(),
        )

    @override
    @callback
    def _handle_coordinator_update(self) -> None:
        """Apply a SwitchV1 channel report."""
        # Every gateway packet refreshes the coordinator; only a new report for
        # this device may override the optimistic state set by a command.
        serial = self.coordinator.report_serials.get(self._device.stable_id, 0)
        if serial != self._seen_report_serial:
            self._seen_report_serial = serial
            state = self.coordinator.device_states.get(self._device.stable_id, {})
            channels = state.get("channels")
            if isinstance(channels, dict) and self._channel in channels:
                self._attr_is_on = bool(channels[self._channel])
        super()._handle_coordinator_update()

    @override
    async def async_added_to_hass(self) -> None:
        """Assign the imported room without overriding user changes."""
        await super().async_added_to_hass()
        if self._area_name and self.registry_entry is not None:
            device_id = self.registry_entry.device_id
            registry = dr.async_get(self.hass)
            registry_device = registry.async_get(device_id) if device_id else None
            if registry_device is not None and registry_device.area_id is None:
                area = ar.async_get(self.hass).async_get_or_create(self._area_name)
                registry.async_update_device(registry_device.id, area_id=area.id)

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on this panel channel."""
        await self.coordinator.async_send_switch(
            self._device,
            self._channel,
            True,
        )
        self._attr_is_on = True
        self.async_write_ha_state()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off this panel channel."""
        await self.coordinator.async_send_switch(
            self._device,
            self._channel,
            False,
        )
        self._attr_is_on = False
        self.async_write_ha_state()


class BroadLinkMagicRMPowerSwitch(BroadLinkMagicEntity, SwitchEntity):
    """An optimistic power toggle for an RM appliance."""

    _attr_assumed_state = True
    _attr_is_on = False
    _attr_translation_key = "power"

    def __init__(
        self,
        coordinator: FamilyCoordinator,
        device: ImportedDevice,
    ) -> None:
        """Initialize an RM appliance power switch."""
        super().__init__(coordinator)
        self._device = device
        assert device.rm_profile is not None
        self._attr_unique_id = f"{coordinator.family.family_id}_{device.stable_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, rm_device_identifier(device.stable_id))},
            manufacturer="BroadLink",
            model=f"Magic Home RM {device.rm_profile.value.replace('_', ' ').title()}",
            name=device.name,
            suggested_area=coordinator.room_name(device.room_id),
            via_device_id=self._family_device_id(),
        )

    async def _async_toggle(self, on: bool) -> None:
        await self.coordinator.async_send_rm_commands(self._device, ["power"])
        self._attr_is_on = on
        self.async_write_ha_state()

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Toggle power on optimistically."""
        await self._async_toggle(True)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Toggle power off optimistically."""
        await self._async_toggle(False)


class BroadLinkMagicRMRelaySwitch(BroadLinkMagicEntity, SwitchEntity):
    """One optimistic channel of an RM relay panel."""

    _attr_assumed_state = True
    _attr_is_on = False

    def __init__(
        self,
        coordinator: FamilyCoordinator,
        device: ImportedDevice,
        channel: int,
    ) -> None:
        """Initialize one fixed relay channel."""
        super().__init__(coordinator)
        self._device = device
        self._channel = channel
        self._attr_translation_key = "channel"
        self._attr_translation_placeholders = {"channel": str(channel)}
        self._attr_unique_id = (
            f"{coordinator.family.family_id}_{device.stable_id}_{channel}"
        )
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, rm_device_identifier(device.stable_id))},
            manufacturer="BroadLink",
            model="Magic Home RM Relay Panel",
            name=device.name,
            suggested_area=coordinator.room_name(device.room_id),
            via_device_id=self._family_device_id(),
        )

    async def _async_set_state(self, on: bool) -> None:
        command = f"channel_{self._channel}_{'on' if on else 'off'}"
        await self.coordinator.async_send_rm_commands(self._device, [command])
        self._attr_is_on = on
        self.async_write_ha_state()

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on this relay channel."""
        await self._async_set_state(True)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off this relay channel."""
        await self._async_set_state(False)
