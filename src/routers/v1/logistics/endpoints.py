"""Logistics v1 endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.core import get_async_session
from src.routers.v1.logistics.actions import (
    _assign_order,
    _list_routes,
    _plan_route,
    _update_point_status,
)
from src.routers.v1.logistics.dal import RouteDAL
from src.routers.v1.logistics.description import (
    ASSIGN_ORDER_DESC,
    LIST_ROUTES_DESC,
    PLAN_ROUTE_DESC,
    UPDATE_POINT_STATUS_DESC,
)
from src.routers.v1.logistics.schemas import (
    AssignOrderRequest,
    PlanRouteRequest,
    RouteListResponse,
    RouteResponse,
    UpdatePointStatusRequest,
    UpdatePointStatusResponse,
)
from src.routers.v1.logistics.summary import (
    ASSIGN_ORDER_SUMMARY,
    LIST_ROUTES_SUMMARY,
    PLAN_ROUTE_SUMMARY,
    UPDATE_POINT_STATUS_SUMMARY,
)

logistics_router = APIRouter(prefix="/logistics", tags=["logistics"])


async def get_dal(
    session: AsyncSession = Depends(get_async_session),
) -> RouteDAL:
    """Dependency: get RouteDAL instance."""
    return RouteDAL(session=session)


@logistics_router.get(
    "/routes",
    response_model=RouteListResponse,
    status_code=status.HTTP_200_OK,
    summary=LIST_ROUTES_SUMMARY,
    description=LIST_ROUTES_DESC,
)
async def list_routes(
    skip: int = 0,
    limit: int = 50,
    dal: RouteDAL = Depends(get_dal),
) -> RouteListResponse:
    """Get routes."""
    return await _list_routes(dal, skip=skip, limit=limit)


@logistics_router.post(
    "/routes/plan",
    response_model=RouteResponse,
    status_code=status.HTTP_201_CREATED,
    summary=PLAN_ROUTE_SUMMARY,
    description=PLAN_ROUTE_DESC,
)
async def plan_route(
    plan_req: PlanRouteRequest,
    dal: RouteDAL = Depends(get_dal),
) -> RouteResponse:
    """Plan route."""
    return await _plan_route(plan_req, dal)


@logistics_router.put(
    "/routes/{route_id}/assign",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary=ASSIGN_ORDER_SUMMARY,
    description=ASSIGN_ORDER_DESC,
)
async def assign_order(
    route_id: int,
    assign_req: AssignOrderRequest,
    dal: RouteDAL = Depends(get_dal),
) -> dict:
    """Assign order to route."""
    return await _assign_order(route_id, assign_req, dal)


@logistics_router.patch(
    "/routes/points/{point_id}/status",
    response_model=UpdatePointStatusResponse,
    status_code=status.HTTP_200_OK,
    summary=UPDATE_POINT_STATUS_SUMMARY,
    description=UPDATE_POINT_STATUS_DESC,
)
async def update_point_status(
    point_id: int,
    status_req: UpdatePointStatusRequest,
    dal: RouteDAL = Depends(get_dal),
) -> UpdatePointStatusResponse:
    """Update delivery status."""
    return await _update_point_status(point_id, status_req, dal)
