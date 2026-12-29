"""Diagnostics support for KEF."""

from __future__ import annotations

import platform
from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .coordinator import KefConfigEntry, KefCoordinator
from .diagnostic_events import describe_error, entry_history

TO_REDACT = {
    "album",
    "album_artist",
    "artist",
    "bssid",
    "device_id",
    "device_name",
    "discovery_id",
    "dns",
    "gateways",
    "host",
    "ip",
    "image_url",
    "mac_address",
    "password",
    "profile_id",
    "profile_name",
    "raw",
    "serial_number",
    "ssid",
    "speaker_location",
    "title",
    "unique_id",
    "kef_id",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: KefConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator: KefCoordinator | None = getattr(entry, "runtime_data", None)
    snapshot = coordinator.data if coordinator is not None else None
    last_error = coordinator.last_exception if coordinator else None
    last_update = coordinator.last_device_update_at if coordinator else None
    interval = coordinator.update_interval if coordinator else None
    history = entry_history(hass, entry.entry_id)
    integration = await async_get_integration(hass, DOMAIN)
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    data = {
        "diagnostic_schema_version": 1,
        "entities": {
            "total": len(entities),
            "disabled": sum(entity.disabled for entity in entities),
            "unavailable": sum(
                not entity.disabled
                and hass.states.is_state(entity.entity_id, "unavailable")
                for entity in entities
            ),
        },
        "home_assistant_version": HA_VERSION,
        "integration_version": integration.version,
        "python_version": platform.python_version(),
        "os": platform.system(),
        "architecture": platform.machine(),
        "entry": dict(entry.data),
        "options": dict(entry.options),
        "entry_state": entry.state.value,
        "health": {
            **history.summary(),
            "has_snapshot": snapshot is not None,
            "last_update_success": coordinator.last_update_success
            if coordinator else None,
            "last_error": describe_error(last_error) if last_error is not None else [],
            "offline": coordinator.is_offline if coordinator else None,
            "last_device_update": last_update.isoformat() if last_update else None,
            "poll_interval_seconds": interval.total_seconds() if interval else None,
        },
        "recent_events": history.as_list(),
    }
    if snapshot is None:
        return async_redact_data(data, TO_REDACT)
    data.update({
        "device": asdict(snapshot.device),
        "speaker_status": snapshot.speaker_status,
        "source": snapshot.source,
        "cable_mode": snapshot.cable_mode,
        "master_channel": snapshot.master_channel,
        "volume_raw": snapshot.volume_raw,
        "is_muted": snapshot.is_muted,
        "play_mode": snapshot.play_mode,
        "playback": asdict(snapshot.playback) if snapshot.playback else None,
        "eq_profile": asdict(snapshot.eq_profile) if snapshot.eq_profile else None,
        "wifi_info": asdict(snapshot.wifi_info) if snapshot.wifi_info else None,
        "standby_mode": snapshot.standby_mode,
        "startup_tone_enabled": snapshot.startup_tone_enabled,
        "auto_switch_hdmi": snapshot.auto_switch_hdmi,
        "front_led_enabled": snapshot.front_led_enabled,
        "standby_led_enabled": snapshot.standby_led_enabled,
        "top_panel_enabled": snapshot.top_panel_enabled,
        "top_panel_led_enabled": snapshot.top_panel_led_enabled,
        "top_panel_standby_led_enabled": snapshot.top_panel_standby_led_enabled,
        "wake_source": snapshot.wake_source,
        "subwoofer_wake_enabled": snapshot.subwoofer_wake_enabled,
        "kw1_wake_enabled": snapshot.kw1_wake_enabled,
        "usb_charging_enabled": snapshot.usb_charging_enabled,
        "startup_volume_enabled": snapshot.startup_volume_enabled,
        "per_input_startup_volume_enabled": (
            snapshot.per_input_startup_volume_enabled
        ),
        "default_volume_global": snapshot.default_volume_global,
        "default_volume_by_source": dict(snapshot.default_volume_by_source),
        "maximum_volume": snapshot.maximum_volume,
        "volume_step": snapshot.volume_step,
        "volume_limit_enabled": snapshot.volume_limit_enabled,
        "fixed_volume_level": snapshot.fixed_volume_level,
        "remote_ir_enabled": snapshot.remote_ir_enabled,
        "remote_ir_code": snapshot.remote_ir_code,
        "favourite_button": snapshot.favourite_button,
        "eq_button_1": snapshot.eq_button_1,
        "eq_button_2": snapshot.eq_button_2,
        "analytics_enabled": snapshot.analytics_enabled,
        "app_analytics_enabled": snapshot.app_analytics_enabled,
        "streaming_quality": snapshot.streaming_quality,
        "ui_language": snapshot.ui_language,
        "speaker_location": snapshot.speaker_location,
        "network_ping_ms": snapshot.network_ping_ms,
        "network_stability": snapshot.network_stability,
        "speed_test_status": snapshot.speed_test_status,
        "speed_test_average_download": snapshot.speed_test_average_download,
        "speed_test_current_download": snapshot.speed_test_current_download,
        "speed_test_packet_loss": snapshot.speed_test_packet_loss,
        "alert_alarm_count": snapshot.alert_alarm_count,
        "alert_timer_count": snapshot.alert_timer_count,
        "alert_snooze_minutes": snapshot.alert_snooze_minutes,
        "player_notification_active": snapshot.player_notification_active,
    })
    return async_redact_data(data, TO_REDACT)
