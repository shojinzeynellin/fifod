"""
Fetches the device list from the external Device Farm API.
Results are cached in-memory with a configurable TTL to reduce load.
"""
import ssl
from typing import Any

import httpx

from app.config import settings
from app.schemas import DeviceOut
from app.services.cache_service import cache

_CACHE_KEY = "devices"


def _is_available(device: dict[str, Any]) -> bool:
    """A device is available when it is ready, not currently in use, and physically present."""
    if device.get("ready") is True and device.get("using") is False and device.get("present") is True:
        return True
    return False


def _to_device_out(device: dict[str, Any]) -> DeviceOut:
    return DeviceOut(
        serial=device.get("serial", ""),
        model=device.get("model", ""),
        version=device.get("version", ""),
        notes=device.get("notes"),
    )


async def fetch_available_devices() -> list[DeviceOut]:
    """
    Return free, ready devices from the external API.
    Results are cached for CACHE_DEVICES_TTL seconds.

    Raises:
        RuntimeError  — when the external API responds with success=false
        httpx.HTTPStatusError — on non-2xx HTTP responses
    """
    cached = await cache.get(_CACHE_KEY)
    if cached is not None:
        return cached

    headers = {"Authorization": f"Bearer {settings.DEVICE_API_TOKEN}"}

    async with httpx.AsyncClient(verify=False, timeout=15.0) as client:
        response = await client.get(settings.DEVICE_API_URL, headers=headers)
        response.raise_for_status()

    data: dict[str, Any] = response.json()

    if not data.get("success"):
        raise RuntimeError(
            "External device API returned success=false — service may be busy."
        )

    devices: list[dict] = data.get("devices", [])
    result = [_to_device_out(d) for d in devices if _is_available(d)]

    await cache.set(_CACHE_KEY, result, ttl=settings.CACHE_DEVICES_TTL)
    return result


async def device_exists(serial: str) -> bool:
    """Check whether a device with the given serial is currently available."""
    devices = await fetch_available_devices()
    return any(d.serial == serial for d in devices)
