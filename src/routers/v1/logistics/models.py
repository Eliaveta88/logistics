"""SQLAlchemy ORM models for logistics service."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import mapped_column

from src.database.core import Base


class Route(Base):
    """Delivery route database model."""

    __tablename__ = "routes"

    id: int = mapped_column(Integer, primary_key=True)
    vehicle_id: int = mapped_column(Integer, nullable=False, index=True)
    driver_id: int = mapped_column(Integer, nullable=False, index=True)
    driver_name: str = mapped_column(String(255), nullable=False)
    status: str = mapped_column(
        String(50), default="planning", nullable=False, index=True
    )  # planning, in_progress, completed, cancelled
    total_weight: float = mapped_column(Float, default=0, nullable=False)
    total_volume: float = mapped_column(Float, default=0, nullable=False)
    total_distance: float = mapped_column(Float, default=0, nullable=False)
    start_time: datetime = mapped_column(DateTime(timezone=True), nullable=False)
    estimated_end_time: datetime = mapped_column(DateTime(timezone=True), nullable=True)
    actual_end_time: datetime = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: datetime = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: datetime = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def to_dict(self) -> dict:
        """Convert model to dictionary."""
        return {
            "id": self.id,
            "vehicle_id": self.vehicle_id,
            "driver_name": self.driver_name,
            "status": self.status,
            "total_weight": self.total_weight,
            "total_volume": self.total_volume,
            "created_at": self.created_at,
        }


class RoutePoint(Base):
    """Single delivery point on a route."""

    __tablename__ = "route_points"

    id: int = mapped_column(Integer, primary_key=True)
    route_id: int = mapped_column(
        Integer,
        ForeignKey("routes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    client_id: int = mapped_column(Integer, nullable=False, index=True)
    address: str = mapped_column(String(500), nullable=False)
    sequence: int = mapped_column(Integer, nullable=False)
    status: str = mapped_column(
        String(50), default="pending", nullable=False, index=True
    )  # pending, in_transit, delivered, failed
    notes: str = mapped_column(String(500), nullable=True)
    arrived_at: datetime = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: datetime = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: datetime = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: datetime = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def to_dict(self) -> dict:
        """Convert model to dictionary."""
        return {
            "id": self.id,
            "route_id": self.route_id,
            "client_id": self.client_id,
            "address": self.address,
            "sequence": self.sequence,
            "status": self.status,
            "completed_at": self.completed_at,
        }


class RouteAssignment(Base):
    """Assignment of order to route point."""

    __tablename__ = "route_assignments"

    id: int = mapped_column(Integer, primary_key=True)
    route_id: int = mapped_column(
        Integer,
        ForeignKey("routes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    route_point_id: int = mapped_column(
        Integer,
        ForeignKey("route_points.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_id: int = mapped_column(Integer, nullable=False, index=True, unique=True)
    status: str = mapped_column(
        String(50), default="assigned", nullable=False, index=True
    )  # assigned, picked_up, delivered, failed
    created_at: datetime = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: datetime = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def to_dict(self) -> dict:
        """Convert model to dictionary."""
        return {
            "route_id": self.route_id,
            "route_point_id": self.route_point_id,
            "order_id": self.order_id,
            "status": self.status,
        }
