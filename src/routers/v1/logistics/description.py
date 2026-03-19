"""Description strings for logistics endpoints."""

LIST_ROUTES_DESC = (
    "Retrieve list of active delivery routes with status and metrics. "
    "Shows vehicle, driver, capacity, and delivery points. "
    "Action: LIST_ROUTES"
)

PLAN_ROUTE_DESC = (
    "Create new delivery route with specified stops and sequence. "
    "Validates capacity constraints and time windows. "
    "Action: PLAN_ROUTE"
)

ASSIGN_ORDER_DESC = (
    "Assign order to specific point on existing route. "
    "Validates capacity and updates route metrics. "
    "Action: ASSIGN_ORDER"
)

UPDATE_POINT_STATUS_DESC = (
    "Update delivery status at route point (pending, in_transit, delivered, failed). "
    "Records completion time and notes. "
    "Action: UPDATE_POINT_STATUS"
)
