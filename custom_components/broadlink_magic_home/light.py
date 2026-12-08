"""Light platform for Broadlink Magic Home."""

from typing import Any, override

from broadlink_magic import (
    ImportedDevice,
    encode_light_brightness,
    encode_light_power,
    encode_rgbcw_light,
)
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, device_identifier, rm_device_identifier
from .coordinator import BroadLinkMagicConfigEntry, FamilyCoordinator
from .entity import BroadLinkMagicEntity
from .helpers import rm_drying_rack_has_light


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BroadLinkMagicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up imported lights and light groups."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(
                BroadLinkMagicLight(coordinator, device)
                for device in coordinator.family.light_devices
            ),
            *(
                BroadLinkMagicRMLight(
                    coordinator,
                    device,
                    drying_rack=False,
                )
                for device in coordinator.family.rm_light_devices
            ),
            *(
                BroadLinkMagicRMLight(
                    coordinator,
                    device,
                    drying_rack=True,
                )
                for device in coordinator.family.rm_drying_rack_devices
                if rm_drying_rack_has_light(device)
            ),
        ]
    )


class _BroadLinkMagicLightBase(BroadLinkMagicEntity, LightEntity):
    """Shared optimistic light behavior."""

    _attr_is_on = False
    _attr_max_color_temp_kelvin = 6500
    _attr_min_color_temp_kelvin = 2700
    _attr_name = None
    _attr_brightness = 255
    _area_name: str | None = None
    _state_id: str | None = None

    def __init__(
        self,
        coordinator: FamilyCoordinator,
        *,
        rgbcw: bool,
    ) -> None:
        """Initialize shared light capabilities."""
        super().__init__(coordinator)
        self._rgbcw = rgbcw
        self._seen_report_serial = 0
        self._last_brightness = 255
        if rgbcw:
            self._attr_supported_color_modes = {
                ColorMode.COLOR_TEMP,
                ColorMode.RGB,
            }
            self._attr_color_mode = ColorMode.COLOR_TEMP
            self._attr_rgb_color = (255, 255, 255)
            self._attr_color_temp_kelvin = 4600
        else:
            self._attr_supported_color_modes = {ColorMode.BRIGHTNESS}
            self._attr_color_mode = ColorMode.BRIGHTNESS

    async def _async_send(self, payload: bytes) -> None:
        raise NotImplementedError

    @override
    @callback
    def _handle_coordinator_update(self) -> None:
        """Apply a real FastCon status report."""
        serial = (
            self.coordinator.report_serials.get(self._state_id, 0)
            if self._state_id is not None
            else 0
        )
        if self._state_id is not None and serial != self._seen_report_serial:
            self._seen_report_serial = serial
            state = self.coordinator.device_states.get(self._state_id, {})
            if "is_on" in state:
                self._attr_is_on = bool(state["is_on"])
            if "brightness" in state:
                self._attr_brightness = int(state["brightness"])
                if self._attr_brightness:
                    self._last_brightness = self._attr_brightness
            if rgb := state.get("rgb_color"):
                self._attr_rgb_color = tuple(rgb)
                if any(self._attr_rgb_color):
                    self._attr_color_mode = ColorMode.RGB
            if "color_temp_kelvin" in state and not any(state.get("rgb_color", ())):
                self._attr_color_temp_kelvin = int(state["color_temp_kelvin"])
                self._attr_color_mode = ColorMode.COLOR_TEMP
        super()._handle_coordinator_update()

    @override
    async def async_added_to_hass(self) -> None:
        """Assign the imported room without overriding user changes."""
        await super().async_added_to_hass()
        if self._area_name and self.registry_entry is not None:
            device_id = self.registry_entry.device_id
            registry = dr.async_get(self.hass)
            device = registry.async_get(device_id) if device_id else None
            if device is not None and device.area_id is None:
                area = ar.async_get(self.hass).async_get_or_create(self._area_name)
                if isinstance(device, dr.ChildDeviceEntry):
                    registry.async_update_child_device(device.id, area_id=area.id)
                else:
                    registry.async_update_device(device.id, area_id=area.id)

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on and update brightness, RGB, or color temperature."""
        has_level_or_color = any(
            key in kwargs
            for key in (
                ATTR_BRIGHTNESS,
                ATTR_RGB_COLOR,
                ATTR_COLOR_TEMP_KELVIN,
            )
        )
        brightness = (
            int(kwargs[ATTR_BRIGHTNESS])
            if ATTR_BRIGHTNESS in kwargs
            else self._attr_brightness or self._last_brightness
        )
        rgb_color = self._attr_rgb_color
        color_temp_kelvin = self._attr_color_temp_kelvin
        color_mode = self._attr_color_mode
        if ATTR_RGB_COLOR in kwargs:
            rgb_color = tuple(kwargs[ATTR_RGB_COLOR])
            color_mode = ColorMode.RGB
        if ATTR_COLOR_TEMP_KELVIN in kwargs:
            color_temp_kelvin = int(kwargs[ATTR_COLOR_TEMP_KELVIN])
            color_mode = ColorMode.COLOR_TEMP

        if self._rgbcw and has_level_or_color:
            cold_percent = None
            rgb = None
            if color_mode is ColorMode.RGB:
                rgb = rgb_color
            elif color_mode is ColorMode.COLOR_TEMP and color_temp_kelvin is not None:
                cold_percent = round((color_temp_kelvin - 2700) * 100 / (6500 - 2700))
            payload = encode_rgbcw_light(
                on=True,
                brightness=brightness,
                rgb=rgb,
                cold_percent=cold_percent,
            )
            is_on = brightness > 0
        elif ATTR_BRIGHTNESS in kwargs:
            payload = encode_light_brightness(brightness)
            is_on = brightness > 0
        else:
            payload = encode_light_power(True)
            is_on = True
        await self._async_send(payload)

        if has_level_or_color:
            self._attr_brightness = brightness
            if brightness:
                self._last_brightness = brightness
        self._attr_rgb_color = rgb_color
        self._attr_color_temp_kelvin = color_temp_kelvin
        self._attr_color_mode = color_mode
        self._attr_is_on = is_on
        self.async_write_ha_state()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off."""
        await self._async_send(encode_light_power(False))
        self._attr_is_on = False
        self.async_write_ha_state()


class BroadLinkMagicLight(_BroadLinkMagicLightBase):
    """An imported Bluetooth light."""

    def __init__(
        self,
        coordinator: FamilyCoordinator,
        device: ImportedDevice,
    ) -> None:
        """Initialize an imported light."""
        super().__init__(
            coordinator,
            rgbcw=(
                "RGB" in device.ble_category.upper()
                or device.effective_pid.endswith("2aa80000")
            ),
        )
        self._device = device
        self._state_id = device.stable_id
        self._area_name = coordinator.room_name(device.room_id)
        self._attr_icon = "mdi:lightbulb"
        self._attr_unique_id = f"{coordinator.family.family_id}_{device.stable_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_identifier(device.stable_id))},
            manufacturer="BroadLink",
            model="Magic Home Light",
            name=device.name,
            suggested_area=coordinator.room_name(device.room_id),
            via_device_id=self._family_device_id(),
        )

    @override
    async def _async_send(self, payload: bytes) -> None:
        await self.coordinator.async_send_light(self._device, payload)


class BroadLinkMagicRMLight(BroadLinkMagicEntity, LightEntity):
    """An optimistic RM light or drying-rack light."""

    _attr_assumed_state = True
    _attr_color_mode = ColorMode.ONOFF
    _attr_is_on = False
    _attr_supported_color_modes = {ColorMode.ONOFF}

    def __init__(
        self,
        coordinator: FamilyCoordinator,
        device: ImportedDevice,
        *,
        drying_rack: bool,
    ) -> None:
        """Initialize an RM light."""
        super().__init__(coordinator)
        self._device = device
        self._on_command = "light_on" if drying_rack else "turn_on"
        self._off_command = "light_off" if drying_rack else "turn_off"
        if drying_rack:
            self._attr_translation_key = "drying_rack_light"
        else:
            self._attr_name = None
        self._attr_unique_id = f"{coordinator.family.family_id}_{device.stable_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, rm_device_identifier(device.stable_id))},
            manufacturer="BroadLink",
            model=(
                "Magic Home RM Drying Rack" if drying_rack else "Magic Home RM Light"
            ),
            name=device.name,
            suggested_area=coordinator.room_name(device.room_id),
            via_device_id=self._family_device_id(),
        )

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the RM light."""
        await self.coordinator.async_send_rm_commands(self._device, [self._on_command])
        self._attr_is_on = True
        self.async_write_ha_state()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the RM light."""
        await self.coordinator.async_send_rm_commands(self._device, [self._off_command])
        self._attr_is_on = False
        self.async_write_ha_state()
