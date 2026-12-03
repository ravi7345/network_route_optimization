"""Export database models so metadata discovery loads every table."""

from app.models.edge import Edge
from app.models.node import Node
from app.models.route_history import RouteHistory

__all__ = ["Edge", "Node", "RouteHistory"]
