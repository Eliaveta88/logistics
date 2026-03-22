import unittest
from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

from src.routers.v1.logistics.actions import _assign_order, _plan_route
from src.routers.v1.logistics.schemas import AssignOrderRequest, PlanRouteRequest, RoutePointCreate
from src.config import redis_cfg
from src.services import redis as redis_service


class LogisticsRedisIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def test_redis_cfg_hardening_fields_present(self) -> None:
        self.assertGreater(redis_cfg.socket_timeout_seconds, 0)
        self.assertGreater(redis_cfg.socket_connect_timeout_seconds, 0)
        self.assertGreater(redis_cfg.health_check_interval_seconds, 0)
        self.assertGreater(redis_cfg.max_connections, 0)

    async def test_get_redis_uses_from_url_with_hardening_kwargs(self) -> None:
        redis_service._pool = None
        fake_client = AsyncMock()
        with patch(
            "src.services.redis.aioredis.from_url",
            return_value=fake_client,
        ) as from_url_mock:
            client = await redis_service.get_redis()
        self.assertIs(client, fake_client)
        from_url_mock.assert_called_once_with(
            redis_cfg.url,
            decode_responses=redis_cfg.decode_responses,
            socket_timeout=redis_cfg.socket_timeout_seconds,
            socket_connect_timeout=redis_cfg.socket_connect_timeout_seconds,
            health_check_interval=redis_cfg.health_check_interval_seconds,
            max_connections=redis_cfg.max_connections,
        )
        redis_service._pool = None

    async def test_plan_route_caches_route_status(self) -> None:
        dal = AsyncMock()
        created = datetime(2030, 1, 1, tzinfo=UTC)
        dal.create_route.return_value = {
            "id": 10,
            "vehicle_id": 1,
            "driver_name": "Driver",
            "status": "planning",
            "points_count": 1,
            "total_weight": 1.0,
            "total_volume": 1.0,
            "created_at": created,
        }
        req = PlanRouteRequest(
            vehicle_id=1,
            driver_id=2,
            driver_name="Driver",
            start_time=created,
            points=[RoutePointCreate(client_id=1, address="A")],
        )
        with (
            patch(
                "src.routers.v1.logistics.actions.cache_route_status",
                new=AsyncMock(),
            ) as cache_mock,
            patch(
                "src.routers.v1.logistics.actions.fetch_user_display_name",
                new=AsyncMock(return_value=None),
            ),
        ):
            result = await _plan_route(req, dal)
        self.assertEqual(result.id, 10)
        cache_mock.assert_awaited_once()

    async def test_plan_route_prefers_identity_username(self) -> None:
        """When identity returns a username, it overrides request driver_name."""
        dal = AsyncMock()
        created = datetime(2030, 1, 1, tzinfo=UTC)
        dal.create_route.return_value = {
            "id": 10,
            "vehicle_id": 1,
            "driver_name": "from_identity",
            "status": "planning",
            "points_count": 1,
            "total_weight": 1.0,
            "total_volume": 1.0,
            "created_at": created,
        }
        req = PlanRouteRequest(
            vehicle_id=1,
            driver_id=2,
            driver_name="Fallback Name",
            start_time=created,
            points=[RoutePointCreate(client_id=1, address="A")],
        )
        with (
            patch(
                "src.routers.v1.logistics.actions.cache_route_status",
                new=AsyncMock(),
            ),
            patch(
                "src.routers.v1.logistics.actions.fetch_user_display_name",
                new=AsyncMock(return_value="from_identity"),
            ),
        ):
            await _plan_route(req, dal)
        passed = dal.create_route.await_args.args[0]
        self.assertEqual(passed.driver_name, "from_identity")

    async def test_assign_order_publishes_event(self) -> None:
        dal = AsyncMock()
        dal.assign_order_to_point.return_value = {"status": "ok"}
        req = AssignOrderRequest(order_id=22, point_index=0)
        with patch(
            "src.routers.v1.logistics.actions.publish_delivery_event",
            new=AsyncMock(),
        ) as publish_mock:
            result = await _assign_order(7, req, dal)
        self.assertEqual(result["status"], "ok")
        publish_mock.assert_awaited_once()
