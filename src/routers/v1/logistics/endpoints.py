"""HTTP endpoints for logistics v1."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.core import get_async_session
from src.routers.v1.logistics.actions import _list_routes, _plan_route
from src.routers.v1.logistics.dal import RouteDAL
from src.routers.v1.logistics.schemas import PlanRouteRequest, RouteListResponse, RouteResponse

logistics_router = APIRouter(prefix="/logistics", tags=["logistics"])


async def get_dal(
    session: AsyncSession = Depends(get_async_session),
) -> RouteDAL:
    return RouteDAL(session=session)


@logistics_router.get("/ping", summary="Logistics router ping")
async def logistics_ping() -> dict[str, str]:
    return {"status": "ok", "module": "logistics"}


@logistics_router.get(
    "",
    response_model=RouteListResponse,
    status_code=status.HTTP_200_OK,
    summary="Список маршрутов",
)
async def list_routes(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    status: Annotated[
        str | None,
        Query(description="Фильтр по статусу: planning, in_progress, completed, cancelled"),
    ] = None,
    dal: RouteDAL = Depends(get_dal),
) -> RouteListResponse:
    return await _list_routes(dal, skip=skip, limit=limit, status=status)


@logistics_router.post(
    "",
    response_model=RouteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать маршрут",
)
async def create_route(
    body: PlanRouteRequest,
    dal: RouteDAL = Depends(get_dal),
) -> RouteResponse:
    """Создать новый маршрут с точками доставки."""
    return await _plan_route(body, dal)
