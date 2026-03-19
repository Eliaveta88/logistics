import unittest
from unittest.mock import AsyncMock, patch

from src.routers.v1.logistics.actions import _assign_order, _plan_route
from src.routers.v1.logistics.schemas import AssignOrderRequest, PlanRouteRequest


class LogisticsRedisIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_plan_route_caches_route_status(self) -> None:
        dal = AsyncMock()
        dal.create_route.return_value = {
            "id": 10,
            "vehicle_id": 1,
            "driver_name": "Driver",
            "status": "planning",
            "points_count": 1,
            "total_weight": 1.0,
            "total_volume": 1.0,
            "created_at": "2030-01-01T00:00:00",
        }
        req = PlanRouteRequest(
            vehicle_id=1,
            driver_id=2,
            start_time="2030-01-01T00:00:00",
            points=[{"address": "A"}],
        )
        with patch(
            "src.routers.v1.logistics.actions.cache_route_status",
            new=AsyncMock(),
        ) as cache_mock:
            result = await _plan_route(req, dal)
        self.assertEqual(result.id, 10)
        cache_mock.assert_awaited_once()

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
