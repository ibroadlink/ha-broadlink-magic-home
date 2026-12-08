"""Tests for Broadlink Magic Home curtains."""

from unittest.mock import AsyncMock

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.broadlink_magic_home.const import DOMAIN

from . import setup_integration

pytestmark = pytest.mark.usefixtures("socket_enabled")


async def test_curtain_commands_and_reports(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    mock_send: AsyncMock,
) -> None:
    """Test curtain commands, reported positions and motion."""
    coordinator = await setup_integration(hass, config_entry)
    curtain = entity_registry.async_get_entity_id(
        "cover", DOMAIN, "family-1_aabbccddeeff_5"
    )
    assert curtain is not None

    await hass.services.async_call(
        "cover", "open_cover", {ATTR_ENTITY_ID: curtain}, blocking=True
    )
    assert mock_send.await_args.args[0] == 259
    assert mock_send.await_args.args[1] == [b"\x01\xff\x00\xff\x00\x00"]

    mock_send.reset_mock()
    await hass.services.async_call(
        "cover",
        "set_cover_position",
        {ATTR_ENTITY_ID: curtain, "position": 60},
        blocking=True,
    )
    assert mock_send.await_args.args[1] == [b"\x00\x3c\x00\xff\x00\x00"]
    assert hass.states.get(curtain).attributes["current_position"] == 60
    coordinator._handle_fastcon_report(259, bytes.fromhex("03ff80545000"))
    await hass.async_block_till_done()
    assert hass.states.get(curtain).attributes["current_position"] == 60
    coordinator._handle_fastcon_report(259, bytes.fromhex("0028ff000000"))
    await hass.async_block_till_done()
    state = hass.states.get(curtain)
    assert state.attributes["current_position"] == 40
    assert state.state == "open"
    coordinator._handle_fastcon_report(259, bytes.fromhex("0128ff000000"))
    await hass.async_block_till_done()
    assert hass.states.get(curtain).state == "opening"
    coordinator._handle_fastcon_report(259, bytes.fromhex("0228ff000000"))
    await hass.async_block_till_done()
    assert hass.states.get(curtain).state == "closing"
    await hass.services.async_call(
        "cover",
        "set_cover_position",
        {ATTR_ENTITY_ID: curtain, "position": 75},
        blocking=True,
    )
    assert hass.states.get(curtain).state == "open"
    coordinator._handle_fastcon_report(259, bytes.fromhex("0128ff000000"))
    await hass.async_block_till_done()
    await hass.services.async_call(
        "cover", "stop_cover", {ATTR_ENTITY_ID: curtain}, blocking=True
    )
    assert hass.states.get(curtain).state == "open"
    coordinator._handle_fastcon_report(259, bytes.fromhex("0301ff000000"))
    await hass.async_block_till_done()
    state = hass.states.get(curtain)
    assert state.attributes["current_position"] == 1
    assert state.state == "closed"
    coordinator._handle_fastcon_report(259, bytes.fromhex("0000ff000000"))
    await hass.async_block_till_done()
    assert hass.states.get(curtain).state == "closed"
