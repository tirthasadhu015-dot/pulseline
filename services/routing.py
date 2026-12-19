"""Distance calculations, resilient geocoding, and hospital ranking."""

from __future__ import annotations

import json
import math
from typing import Any, Mapping, Sequence
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

EARTH_RADIUS_KM = 6371.0088
DEFAULT_TIER_ORDER = ("affordable", "government", "private")
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance between two latitude/longitude points."""
    values = (lat1, lon1, lat2, lon2)
    if not all(math.isfinite(float(value)) for value in values):
        raise ValueError("Coordinates must be finite numbers")
    if not (-90 <= lat1 <= 90 and -90 <= lat2 <= 90):
        raise ValueError("Latitude must be between -90 and 90")
    if not (-180 <= lon1 <= 180 and -180 <= lon2 <= 180):
        raise ValueError("Longitude must be between -180 and 180")

    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    hav = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, hav)))


def geocode_address(
    address: str,
    fallback: tuple[float, float],
    *,
    timeout: float = 2.0,
) -> tuple[float, float]:
    """Look up an address via Nominatim, returning the supplied local fallback on failure."""
    try:
        query = urlencode({"q": address, "format": "jsonv2", "limit": 1})
        request = Request(
            f"{NOMINATIM_URL}?{query}",
            headers={"User-Agent": "PulseLine/1.0 (local routing lookup)"},
        )
        with urlopen(request, timeout=timeout) as response:
            results = json.loads(response.read().decode("utf-8"))
        if results:
            return float(results[0]["lat"]), float(results[0]["lon"])
    except (URLError, TimeoutError, OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        pass
    return fallback


def rank_facilities(
    facilities: Sequence[Mapping[str, Any]],
    origin: tuple[float, float],
    preferred_tier: str | None = None,
) -> list[dict[str, Any]]:
    """Rank active facilities by requested tier and distance.

    A supplied preference puts that tier first and sorts its facilities by distance;
    other tiers then follow the configured default tier order. Without a preference,
    the default tier order takes precedence, with distance as the within-tier order.
    """
    preference = (preferred_tier or "").strip().lower() or None
    if preference is not None and preference not in DEFAULT_TIER_ORDER:
        raise ValueError(f"Unknown preferred tier: {preferred_tier}")

    origin_lat, origin_lon = origin
    active = [facility for facility in facilities if facility.get("is_active", 1)]
    tier_order = (
        (preference,) + tuple(tier for tier in DEFAULT_TIER_ORDER if tier != preference)
        if preference
        else DEFAULT_TIER_ORDER
    )
    tier_positions = {tier: index for index, tier in enumerate(tier_order)}

    ranked = []
    for facility in active:
        item = dict(facility)
        if item.get("latitude") is None or item.get("longitude") is None:
            fallback = item.get("fallback_coordinates", origin)
            address = item.get("address")
            coordinates = geocode_address(address, fallback) if address else fallback
            item["latitude"], item["longitude"] = coordinates
        item["distance_km"] = haversine_km(
            origin_lat, origin_lon, float(item["latitude"]), float(item["longitude"])
        )
        item["priority"] = tier_positions.get(item.get("tier"), len(tier_positions))
        ranked.append(item)

    return sorted(ranked, key=lambda item: (item["priority"], item["distance_km"], item.get("name", "")))
