"""Redis service for logistics: geospatial tracking and pub/sub delivery events."""

from __future__ import annotations

import json

import redis.asyncio as aioredis

from src.config import redis_cfg

_KEY_PREFIX = "logistics"
_GEO_DRIVERS = f"{_KEY_PREFIX}:geo:drivers"
_ROUTE_STATUS = f"{_KEY_PREFIX}:route:"
_CHANNEL_DELIVERY = f"{_KEY_PREFIX}:events:delivery"

_ROUTE_CACHE_TTL = 300  # 5 min

_pool: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Return the shared async Redis connection (lazy-init)."""
    global _pool
    if _pool is None:
        _pool = aioredis.from_url(
            redis_cfg.url,
            decode_responses=redis_cfg.decode_responses,
            socket_timeout=redis_cfg.socket_timeout_seconds,
            socket_connect_timeout=redis_cfg.socket_connect_timeout_seconds,
            health_check_interval=redis_cfg.health_check_interval_seconds,
            max_connections=redis_cfg.max_connections,
        )
    return _pool


async def close_redis() -> None:
    """Gracefully close the Redis connection pool."""
    global _pool
    if _pool is not None:
        await _pool.aclose()
        _pool = None


# ---------------------------------------------------------------------------
# Geospatial  (GEOADD / GEOSEARCH for driver tracking)
# ---------------------------------------------------------------------------


async def update_driver_location(
    driver_id: int,
    longitude: float,
    latitude: float,
) -> None:
    """Store or update the current GPS position of a driver."""
    r = await get_redis()
    await r.geoadd(_GEO_DRIVERS, (longitude, latitude, str(driver_id)))


async def get_driver_location(driver_id: int) -> tuple[float, float] | None:
    """Return ``(longitude, latitude)`` of a driver, or None."""
    r = await get_redis()
    pos = await r.geopos(_GEO_DRIVERS, str(driver_id))
    if pos and pos[0] is not None:
        return pos[0]
    return None


async def find_drivers_near(
    longitude: float,
    latitude: float,
    radius_km: float = 10.0,
    limit: int = 20,
) -> list[dict]:
    """Return drivers within *radius_km* of (lon, lat)."""
    r = await get_redis()
    results = await r.geosearch(
        _GEO_DRIVERS,
        longitude=longitude,
        latitude=latitude,
        radius=radius_km,
        unit="km",
        count=limit,
        sort="ASC",
        withcoord=True,
        withdist=True,
    )
    drivers = []
    for item in results:
        name = item[0] if isinstance(item, (list, tuple)) else item
        dist = item[1] if isinstance(item, (list, tuple)) and len(item) > 1 else None
        coord = item[2] if isinstance(item, (list, tuple)) and len(item) > 2 else None
        drivers.append(
            {
                "driver_id": int(name),
                "distance_km": float(dist) if dist else None,
                "longitude": float(coord[0]) if coord else None,
                "latitude": float(coord[1]) if coord else None,
            }
        )
    return drivers


async def remove_driver_location(driver_id: int) -> None:
    """Remove a driver from the geospatial index (e.g. end of shift)."""
    r = await get_redis()
    await r.zrem(_GEO_DRIVERS, str(driver_id))


# ---------------------------------------------------------------------------
# Pub/Sub  (delivery status events for real-time dispatcher notifications)
# ---------------------------------------------------------------------------


async def publish_delivery_event(event: dict) -> int:
    """Publish a delivery-status event to the logistics channel.

    Returns the number of subscribers that received the message.
    """
    r = await get_redis()
    return await r.publish(_CHANNEL_DELIVERY, json.dumps(event, default=str))


async def subscribe_delivery_events():
    """Return an async pubsub subscription for delivery events.

    Usage::

        sub = await subscribe_delivery_events()
        async for message in sub.listen():
            if message["type"] == "message":
                event = json.loads(message["data"])
                ...
    """
    r = await get_redis()
    pubsub = r.pubsub()
    await pubsub.subscribe(_CHANNEL_DELIVERY)
    return pubsub


# ---------------------------------------------------------------------------
# Route status cache
# ---------------------------------------------------------------------------


async def cache_route_status(route_id: int, data: dict) -> None:
    """Cache latest route status."""
    r = await get_redis()
    await r.set(
        f"{_ROUTE_STATUS}{route_id}",
        json.dumps(data, default=str),
        ex=_ROUTE_CACHE_TTL,
    )


async def get_cached_route_status(route_id: int) -> dict | None:
    """Return cached route status or None."""
    r = await get_redis()
    raw = await r.get(f"{_ROUTE_STATUS}{route_id}")
    return json.loads(raw) if raw else None
