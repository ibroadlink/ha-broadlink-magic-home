"""Tests for Broadlink Magic Home switch panels."""

from unittest.mock import AsyncMock

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.broadlink_magic_home.const import DOMAIN

from . import setup_integration

pytestmark = pytest.mark.usefixtures("socket_enabled")


async def test_switch_panel_channels(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    mock_send: AsyncMock,
) -> None:
    """Test switch panel channel names, reports and commands."""
    coordinator = await setup_integration(hass, config_entry)
    channel_1 = entity_registry.async_get_entity_id(
        "switch", DOMAIN, "family-1_aabbccddeeff_4_0"
    )
    channel_2 = entity_registry.async_get_entity_id(
        "switch", DOMAIN, "family-1_aabbccddeeff_4_1"
    )
    assert channel_1 is not None
    assert channel_2 is not None
    assert (
        hass.states.get(channel_1).attributes["friendly_name"] == "Wall panel Left key"
    )
    assert (
        hass.states.get(channel_2).attributes["friendly_name"] == "Wall panel Channel 2"
    )

    coordinator._handle_fastcon_report(258, b"\x03\x02")
    await hass.async_block_till_done()
    assert hass.states.get(channel_1).state == "off"
    assert hass.states.get(channel_2).state == "on"

    await hass.services.async_call(
        "switch", "turn_on", {ATTR_ENTITY_ID: channel_1}, blocking=True
    )
    assert mock_send.await_args.args[0] == 258
    assert mock_send.await_args.args[1] == [b"\x01\x01"]
    coordinator.async_set_updated_data(coordinator.gateway_set)
    await hass.async_block_till_done()
    assert hass.states.get(channel_1).state == "on"
