"""Logistics v1 HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from src.routers.v1.logistics.actions import RouteActions
from src.routers.v1.logistics.dal import RouteDAL

logistics_router = APIRouter(prefix="/logistics", tags=["logistics"])


async def get_actions() -> RouteActions:
    dal = RouteDAL(session=None)  # type: ignore
    return RouteActions(dal)


@logistics_router.post("/routes", summary="Create route")
async def create_route(
    data: dict,
    actions: Annotated[RouteActions, Depends(get_actions)],
) -> dict:
    return await actions.create_route(data)


@logistics_router.get("/routes", summary="List routes")
async def list_routes(
    skip: int = 0,
    limit: int = 50,
    actions: Annotated[RouteActions, Depends(get_actions)] = Depends(
        get_actions
    ),
) -> list[dict]:
    return await actions.list_routes(skip, limit)
