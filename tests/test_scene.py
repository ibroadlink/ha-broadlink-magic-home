"""Tests for Broadlink Magic Home scenes."""

from unittest.mock import AsyncMock

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar, entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry

from . import setup_integration

pytestmark = pytest.mark.usefixtures("socket_enabled")


async def test_scene(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    area_registry: ar.AreaRegistry,
    mock_scene_send: AsyncMock,
) -> None:
    """Test an imported scene is placed in its room and can be activated."""
    await setup_integration(hass, config_entry)

    entity = entity_registry.async_get("scene.movie")
    assert entity is not None
    assert entity.device_id is None
    living_room_area = area_registry.async_get_area_by_name("Living room")
    assert living_room_area is not None
    assert entity.area_id == living_room_area.id
    state = hass.states.get("scene.movie")
    assert state is not None
    assert (
        not {"brightness", "color_temp_kelvin", "rgb_color", "is_on"}
        & state.attributes.keys()
    )

    await hass.services.async_call(
        "scene", "turn_on", {ATTR_ENTITY_ID: "scene.movie"}, blocking=True
    )
    mock_scene_send.assert_awaited_once_with(193)
