"""Logistics schemas and models."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class RoutePoint(BaseModel):
    """Single point on a route."""

    point_id: int = Field(..., description="Point ID")
    client_id: int = Field(..., description="Client ID")
    address: str = Field(..., min_length=1, description="Delivery address")
    sequence: int = Field(..., ge=1, description="Sequence number")
    status: str = Field(
        default="pending", description="Status: pending, in_transit, delivered, failed"
    )


class RouteResponse(BaseModel):
    """Route response."""

    id: int = Field(..., description="Route ID")
    vehicle_id: int = Field(..., description="Vehicle ID")
    driver_name: str = Field(..., description="Driver name")
    status: str = Field(..., description="Route status: planning, in_progress, completed")
    points_count: int = Field(..., ge=0, description="Number of delivery points")
    total_weight: float = Field(default=0.0, description="Total weight (kg)")
    total_volume: float = Field(default=0.0, description="Total volume (m³)")
    created_at: datetime = Field(..., description="Creation timestamp")


class RouteListResponse(BaseModel):
    """Paginated list of routes."""

    items: List[RouteResponse]
    total: int = Field(..., ge=0, description="Total routes count")
    skip: int = Field(..., ge=0, description="Pagination offset")
    limit: int = Field(..., ge=1, le=100, description="Pagination limit")


class RoutePointCreate(BaseModel):
    """Single delivery point when creating a route."""

    client_id: int = Field(..., gt=0, description="Client ID")
    address: str = Field(..., min_length=1, max_length=500, description="Delivery address")


class PlanRouteRequest(BaseModel):
    """Request to plan new route."""

    vehicle_id: int = Field(..., gt=0, description="Vehicle ID")
    driver_id: int = Field(..., gt=0, description="Driver ID")
    driver_name: str = Field(
        ..., min_length=1, max_length=255, description="Driver display name"
    )
    start_time: datetime = Field(..., description="Route start time")
    points: List[RoutePointCreate] = Field(
        ..., min_length=1, description="Delivery points"
    )


class AssignOrderRequest(BaseModel):
    """Request to assign order to route."""

    order_id: int = Field(..., gt=0, description="Order ID")
    point_index: int = Field(..., ge=0, description="Point index in route")


class UpdatePointStatusRequest(BaseModel):
    """Request to update point status."""

    status: Literal["pending", "in_transit", "delivered", "failed"] = Field(
        ..., description="New delivery point status"
    )
    notes: Optional[str] = Field(None, max_length=500, description="Optional notes")


class UpdatePointStatusResponse(BaseModel):
    """Point status update response."""

    point_id: int = Field(..., description="Point ID")
    status: str = Field(..., description="Updated status")
    updated_at: datetime = Field(..., description="Update timestamp")
