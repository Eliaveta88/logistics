"""Business logic actions for logistics endpoints."""

import logging

from fastapi import HTTPException, status

from src.routers.v1.logistics.dal import RouteDAL
from src.routers.v1.logistics.schemas import (
    RouteListResponse,
    RouteResponse,
    PlanRouteRequest,
    AssignOrderRequest,
    UpdatePointStatusRequest,
    UpdatePointStatusResponse,
)
from src.services.redis import cache_route_status, publish_delivery_event


logger = logging.getLogger(__name__)


async def _list_routes(
    dal: RouteDAL,
    skip: int = 0,
    limit: int = 50,
    status: str | None = None,
) -> RouteListResponse:
    """Get routes (optional filter by status)."""
    routes = await dal.list_routes(skip=skip, limit=limit, status=status)
    total = await dal.count_routes(status=status)
    return RouteListResponse(
        items=[RouteResponse(**r) for r in routes],
        total=total,
        skip=skip,
        limit=limit,
    )


async def _plan_route(
    plan_req: PlanRouteRequest,
    dal: RouteDAL,
) -> RouteResponse:
    """Create new route."""
    route = await dal.create_route(plan_req)
    route_id = route.get("id")
    if route_id is not None:
        try:
            await cache_route_status(route_id, route)
        except Exception:
            logger.exception("logistics.cache_route_failed", extra={"route_id": route_id})
    return RouteResponse(**route)


async def _assign_order(
    route_id: int,
    assign_req: AssignOrderRequest,
    dal: RouteDAL,
) -> dict:
    """Assign order to route point."""
    result = await dal.assign_order_to_point(route_id, assign_req)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign order to route point",
        )

    try:
        await publish_delivery_event(
            {
                "route_id": route_id,
                "order_id": assign_req.order_id,
                "point_index": assign_req.point_index,
                "source": "logistics",
                "event_type": "assign_order",
            }
        )
    except Exception:
        logger.exception(
            "logistics.publish_assign_order_failed",
            extra={"route_id": route_id, "point_index": assign_req.point_index},
        )

    return result


async def _update_point_status(
    point_id: int,
    status_req: UpdatePointStatusRequest,
    dal: RouteDAL,
) -> UpdatePointStatusResponse:
    """Update delivery point status."""
    result = await dal.update_point_status(point_id, status_req)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Route point not found",
        )

    try:
        await publish_delivery_event(
            {
                "point_id": point_id,
                "status": status_req.status,
                "source": "logistics",
                "event_type": "delivery_status_updated",
            }
        )
    except Exception:
        logger.exception("logistics.publish_status_failed", extra={"point_id": point_id})

    route_id = result.get("route_id")
    if route_id is not None:
        try:
            await cache_route_status(route_id, result)
        except Exception:
            logger.exception("logistics.cache_updated_route_failed", extra={"route_id": route_id})

    return UpdatePointStatusResponse(**result)
