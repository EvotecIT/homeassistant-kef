"""Privacy and useful-state contracts for downloadable KEF diagnostics."""

from dataclasses import replace

import pytest
from homeassistant.components.diagnostics import REDACTED
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.kef.const import DOMAIN
from custom_components.kef.coordinator import KefCoordinator
from custom_components.kef.diagnostics import async_get_config_entry_diagnostics
from tests.conftest import TEST_SNAPSHOT


@pytest.mark.parametrize("with_optional_state", [True, False])
async def test_diagnostics_hide_identity_and_preserve_operating_state(
    hass, with_optional_state
) -> None:
    """Sharing diagnostics must not expose device identity or private media URLs."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "host": "192.0.2.42",
            "password": "private-password",
            "device_id": "kef-private-id",
            "discovery_id": "private-discovery-id",
        },
        options={"password": "private-option-password", "scan_interval": 30},
    )
    snapshot = replace(
        TEST_SNAPSHOT,
        device=replace(
            TEST_SNAPSHOT.device,
            unique_id="kef-private-id",
            device_name="Private bedroom",
        ),
        playback=(
            replace(TEST_SNAPSHOT.playback, image_url="http://private/art?token=secret")
            if with_optional_state
            else None
        ),
        eq_profile=TEST_SNAPSHOT.eq_profile if with_optional_state else None,
        wifi_info=TEST_SNAPSHOT.wifi_info if with_optional_state else None,
        speaker_location="Private address",
    )
    entry.runtime_data = KefCoordinator(hass, entry)
    entry.runtime_data.data = snapshot

    from homeassistant.helpers import entity_registry as er

    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    entity = registry.async_get_or_create(
        "sensor", DOMAIN, "private-sensor", config_entry=entry
    )
    hass.states.async_set(entity.entity_id, "unavailable")
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["entities"] == {"total": 1, "disabled": 0, "unavailable": 1}
    assert entity.entity_id not in str(result)
    assert result["health"]["has_snapshot"]

    assert all(value == REDACTED for value in result["entry"].values())
    assert result["options"] == {"password": REDACTED, "scan_interval": 30}
    assert result["device"]["unique_id"] == REDACTED
    assert result["device"]["device_name"] == REDACTED
    assert result["device"]["model"] == snapshot.device.model
    assert result["speaker_location"] == REDACTED
    assert result["speaker_status"] == snapshot.speaker_status
    assert result["volume_raw"] == snapshot.volume_raw
    if with_optional_state:
        assert result["playback"]["image_url"] == REDACTED
        assert result["playback"]["title"] == REDACTED
        assert result["playback"]["codec"] == snapshot.playback.codec
        assert result["wifi_info"]["ssid"] == REDACTED
        assert result["wifi_info"]["raw"] == REDACTED
        assert result["eq_profile"]["raw"] == REDACTED
    else:
        assert result["playback"] is None
        assert result["wifi_info"] is None
        assert result["eq_profile"] is None
    assert entry.data["password"] == "private-password"
    assert snapshot.device.unique_id == "kef-private-id"


async def test_diagnostics_for_unloaded_entry(hass):
    """An unloaded entry still provides a useful report without a snapshot."""
    entry = MockConfigEntry(domain=DOMAIN, data={"host": "192.0.2.42"})
    entry.add_to_hass(hass)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["entry"]["host"] == REDACTED
    assert result["entry_state"] == entry.state.value
    assert result["diagnostic_schema_version"] == 1
    assert not result["health"]["has_snapshot"]
    assert "device" not in result
    assert result["health"]["last_update_success"] is None
    assert result["recent_events"] == []
