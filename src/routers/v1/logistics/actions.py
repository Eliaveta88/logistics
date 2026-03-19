"""Logistics business logic."""

from src.routers.v1.logistics.dal import RouteDAL


class RouteActions:
    def __init__(self, dal: RouteDAL):
        self.dal = dal

    async def create_route(self, data: dict) -> dict:
        return await self.dal.create(data)

    async def list_routes(self, skip: int = 0, limit: int = 100) -> list[dict]:
        return await self.dal.get_all(skip, limit)
