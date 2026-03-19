"""Business logic actions for logistics endpoints."""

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


async def _list_routes(
    dal: RouteDAL,
    skip: int = 0,
    limit: int = 50,
) -> RouteListResponse:
    """Get active routes."""
    routes = await dal.list_routes(skip=skip, limit=limit)
    total = await dal.count_routes()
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
    return UpdatePointStatusResponse(**result)
