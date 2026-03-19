"""Logistics enums."""

from enum import Enum


class RouteStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
