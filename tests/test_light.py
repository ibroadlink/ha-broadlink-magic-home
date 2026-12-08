"""Tests for Broadlink Magic Home lights."""

from unittest.mock import AsyncMock

from broadlink_magic import ImportedDevice
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
import pytest
from pytest_homeassistant.common import MockConfigEntry

from . import setup_integration

pytestmark = pytest.mark.usefixtures("socket_enabled")

LAMP = "light.living_room_lamp"


async def test_light_entities(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    area_registry: ar.AreaRegistry,
) -> None:
    """Test imported lights are created and light groups are skipped."""
    await setup_integration(hass, config_entry)

    assert hass.states.get(LAMP) is not None
    assert hass.states.get("light.living_room_living_room_lights") is None
    assert hass.states.get("light.living_room_all_lights") is None
    lamp_entity = entity_registry.async_get(LAMP)
    assert lamp_entity is not None
    assert lamp_entity.device_id is not None
    lamp_device = device_registry.async_get(lamp_entity.device_id)
    assert lamp_device is not None
    living_room_area = area_registry.async_get_area_by_name("Living room")
    assert living_room_area is not None
    assert lamp_device.area_id == living_room_area.id


async def test_light_commands_and_reports(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    mock_send: AsyncMock,
) -> None:
    """Test light commands and gateway status reports."""
    coordinator = await setup_integration(hass, config_entry)

    coordinator._handle_fastcon_report(257, bytes((64, 10, 20, 30, 127, 128)))
    await hass.async_block_till_done()
    assert hass.states.get(LAMP).attributes["brightness"] == 128

    await hass.services.async_call(
        "light", "turn_off", {ATTR_ENTITY_ID: LAMP}, blocking=True
    )
    assert mock_send.await_args.args[1] == [b"\x00"]

    mock_send.reset_mock()
    await hass.services.async_call(
        "light", "turn_on", {ATTR_ENTITY_ID: LAMP}, blocking=True
    )
    assert mock_send.await_args.args[1] == [b"\x80"]

    mock_send.reset_mock()
    await hass.services.async_call(
        "light",
        "turn_on",
        {ATTR_ENTITY_ID: LAMP, "brightness": 255},
        blocking=True,
    )
    assert mock_send.await_args.args[0] == 257
    assert mock_send.await_args.args[1] == [b"\x7f\x0a\x14\x1e\x00\x00"]

    mock_send.reset_mock()
    await hass.services.async_call(
        "light",
        "turn_on",
        {ATTR_ENTITY_ID: LAMP, "brightness": 128, "rgb_color": [20, 30, 10]},
        blocking=True,
    )
    assert mock_send.await_args.args[1] == [b"\x40\x0a\x14\x1e\x00\x00"]

    mock_send.reset_mock()
    await hass.services.async_call(
        "light",
        "turn_on",
        {ATTR_ENTITY_ID: LAMP, "color_temp_kelvin": 6500},
        blocking=True,
    )
    assert mock_send.await_args.args[1] == [b"\x40\x00\x00\x00\x00\xff"]

    mock_send.return_value = 1
    coordinator._handle_fastcon_report(257, bytes(6))
    await hass.async_block_till_done()
    assert hass.states.get(LAMP).state == "off"
    mock_send.reset_mock()
    await hass.services.async_call(
        "light",
        "turn_on",
        {ATTR_ENTITY_ID: LAMP, "color_temp_kelvin": 6500},
        blocking=True,
    )
    assert mock_send.await_args.args[1] == [b"\x40\x00\x00\x00\x00\xff"]
    lamp_state = hass.states.get(LAMP)
    assert lamp_state.state == "on"
    assert lamp_state.attributes["brightness"] == 128


async def test_light_command_errors(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    mock_send: AsyncMock,
) -> None:
    """Test a failed light command keeps the previous state."""
    coordinator = await setup_integration(hass, config_entry)
    await hass.services.async_call(
        "light",
        "turn_on",
        {ATTR_ENTITY_ID: LAMP, "color_temp_kelvin": 6500},
        blocking=True,
    )

    with pytest.raises(HomeAssistantError) as err:
        await coordinator.async_send_light(
            ImportedDevice(did="missing", pid="", name="Missing"), b"\x00"
        )
    assert err.value.translation_key == "device_not_addressable"

    mock_send.return_value = 0
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "light", "turn_off", {ATTR_ENTITY_ID: LAMP}, blocking=True
        )
    assert err.value.translation_key == "gateway_offline"
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "light",
            "turn_on",
            {ATTR_ENTITY_ID: LAMP, "rgb_color": [1, 2, 3]},
            blocking=True,
        )
    coordinator.async_set_updated_data(coordinator.gateway_set)
    await hass.async_block_till_done()
    lamp_state = hass.states.get(LAMP)
    assert lamp_state.state == "on"
    assert lamp_state.attributes["color_mode"] == "color_temp"
