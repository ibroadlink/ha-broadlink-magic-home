"""Tests for Broadlink Magic Home RM media players."""

from unittest.mock import AsyncMock

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry

from . import setup_integration

pytestmark = pytest.mark.usefixtures("socket_enabled")


async def test_remote_media_players(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    mock_send: AsyncMock,
) -> None:
    """Test RM remotes become media players that send their keys."""
    await setup_integration(hass, config_entry)
    assert hass.states.get("media_player.television") is not None
    assert hass.states.get("media_player.set_top_box") is not None

    await hass.services.async_call(
        "media_player",
        "volume_up",
        {ATTR_ENTITY_ID: "media_player.television"},
        blocking=True,
    )
    mock_send.assert_awaited_once()
    assert mock_send.await_args.args[0] == 4660
    assert mock_send.await_args.args[1] == [b"\x11"]
