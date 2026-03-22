"""Data Access Layer for logistics operations."""

from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.routers.v1.logistics.models import Route, RoutePoint, RouteAssignment
from src.routers.v1.logistics.schemas import (
    AssignOrderRequest,
    PlanRouteRequest,
    UpdatePointStatusRequest,
)


class RouteDAL:
    """Data Access Layer for route management."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_routes(
        self,
        skip: int = 0,
        limit: int = 100,
        status: str | None = None,
    ) -> list[dict]:
        """List routes with pagination (с подсчётом точек доставки)."""
        stmt = select(Route).order_by(Route.created_at.desc())
        if status is not None:
            stmt = stmt.where(Route.status == status)
        stmt = stmt.offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        routes = result.scalars().all()
        if not routes:
            return []
        route_ids = [r.id for r in routes]
        cnt_stmt = (
            select(RoutePoint.route_id, func.count(RoutePoint.id))
            .where(RoutePoint.route_id.in_(route_ids))
            .group_by(RoutePoint.route_id)
        )
        cnt_res = await self.session.execute(cnt_stmt)
        counts = {row[0]: int(row[1]) for row in cnt_res.all()}
        out: list[dict] = []
        for r in routes:
            d = r.to_dict()
            d["points_count"] = counts.get(r.id, 0)
            out.append(d)
        return out

    async def count_routes(self, status: str | None = None) -> int:
        """Get total route count, optionally filtered by status."""
        stmt = select(func.count(Route.id))
        if status is not None:
            stmt = stmt.where(Route.status == status)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def create_route(self, plan_req: PlanRouteRequest) -> dict:
        """Create new route."""
        route = Route(
            vehicle_id=plan_req.vehicle_id,
            driver_id=plan_req.driver_id,
            driver_name=plan_req.driver_name,
            status="planning",
            start_time=plan_req.start_time,
        )
        self.session.add(route)
        await self.session.flush()

        for idx, point in enumerate(plan_req.points):
            route_point = RoutePoint(
                route_id=route.id,
                client_id=point.client_id,
                address=point.address,
                sequence=idx + 1,
                status="pending",
            )
            self.session.add(route_point)

        await self.session.flush()

        return {
            "id": route.id,
            "vehicle_id": plan_req.vehicle_id,
            "driver_name": route.driver_name,
            "status": "planning",
            "points_count": len(plan_req.points),
            "total_weight": 0.0,
            "total_volume": 0.0,
            "created_at": route.created_at,
        }

    async def assign_order_to_point(
        self, route_id: int, assign_req: AssignOrderRequest
    ) -> dict | None:
        """Assign order to route point."""
        # 1. Validate route exists and get point
        stmt = (
            select(RoutePoint)
            .where(RoutePoint.route_id == route_id)
            .order_by(RoutePoint.sequence)
            .offset(assign_req.point_index)
            .limit(1)
        )
        result = await self.session.execute(stmt)
        route_point = result.scalar_one_or_none()

        if not route_point:
            return None

        # 2. Create assignment record
        assignment = RouteAssignment(
            route_id=route_id,
            route_point_id=route_point.id,
            order_id=assign_req.order_id,
            status="assigned",
        )
        self.session.add(assignment)
        await self.session.flush()

        # 3. Return assignment details
        return {
            "route_id": route_id,
            "point_id": route_point.id,
            "order_id": assign_req.order_id,
            "status": "assigned",
        }

    async def update_point_status(
        self, point_id: int, status_req: UpdatePointStatusRequest
    ) -> dict | None:
        """Update route point status."""
        # 1. Find route point by ID
        stmt = select(RoutePoint).where(RoutePoint.id == point_id)
        result = await self.session.execute(stmt)
        route_point = result.scalar_one_or_none()

        if not route_point:
            return None

        # 2. Update status and timestamp
        from datetime import datetime

        updates = {"status": status_req.status}
        if status_req.notes:
            updates["notes"] = status_req.notes
        if status_req.status == "delivered":
            updates["completed_at"] = datetime.utcnow()

        await self.session.execute(
            update(RoutePoint).where(RoutePoint.id == point_id).values(**updates)
        )
        await self.session.flush()

        # 3. Return updated point details
        return {
            "point_id": point_id,
            "status": status_req.status,
            "updated_at": datetime.utcnow(),
        }
