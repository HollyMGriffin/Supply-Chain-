from functools import wraps
from flask import jsonify, redirect, request, session

ADMIN = "Admin"
SUPPLY_CHAIN_MANAGER = "Supply Chain Manager"
WAREHOUSE_MANAGER = "Warehouse Manager"
EMPLOYEE = "Employee"

# Order statuses each role is allowed to see. None means every status.
VISIBLE_STATUSES = {
    ADMIN: None,
    SUPPLY_CHAIN_MANAGER: None,
    WAREHOUSE_MANAGER: ("Requested", "In Transit", "Delivered"),
    EMPLOYEE: ("Delivered",)
}


def current_user():
    if "user_id" not in session:
        return None

    return {
        "id": session["user_id"],
        "username": session["username"],
        "display_name": session["display_name"],
        "role": session["role"]
    }


def visible_statuses():
    return VISIBLE_STATUSES.get(session.get("role"), ())


def can_view_order(order):
    statuses = visible_statuses()
    return statuses is None or order["status"] in statuses


def can_edit_orders():
    return session.get("role") == SUPPLY_CHAIN_MANAGER

def can_ship_orders():
    # The warehouse manager moves requested orders to In Transit,
    # and in transit orders to Delivered.
    return session.get("role") == WAREHOUSE_MANAGER


def can_manage_inventory():
    return session.get("role") == WAREHOUSE_MANAGER

# Sprint 4: Allow both managers to edit existing inventory
def can_edit_inventory():
    return session.get("role") in (
        WAREHOUSE_MANAGER,
        SUPPLY_CHAIN_MANAGER
    )


def can_view_inventory():
    return session.get("role") in (
        ADMIN, WAREHOUSE_MANAGER, SUPPLY_CHAIN_MANAGER
    )


def is_admin():
    return session.get("role") == ADMIN



def _is_api_request():
    return request.path.startswith("/api/")


def login_required(view):
    """
    Sends users who aren't logged in back to the login page,
    or returns 401 for API calls.
    """
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            if _is_api_request():
                return jsonify(error="Please log in."), 401
            return redirect("/")
        return view(*args, **kwargs)

    return wrapped


def edit_permission_required(view):
    """
    Only the supply chain manager can add, edit, or cancel orders.
    """
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not can_edit_orders():
            if _is_api_request():
                return jsonify(
                    error="You do not have permission to change orders."
                ), 403
            return redirect("/orders")
        return view(*args, **kwargs)

    return wrapped



def ship_permission_required(view):
    """
    Only the Warehouse Manager can mark requested orders as in transit
    and in transit orders as delivered.
    """
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not can_ship_orders():
            if _is_api_request():
                return jsonify(
                    error="You do not have permission to ship orders."
                ), 403
            return redirect("/orders")
        return view(*args, **kwargs)

    return wrapped


def inventory_view_required(view):
    """
    The Admin, Warehouse Manager and Supply Chain Manager can view inventory.
    """
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not can_view_inventory():
            if _is_api_request():
                return jsonify(
                    error="You do not have permission to view inventory."
                ), 403
            return redirect("/orders")

        return view(*args, **kwargs)

    return wrapped


def inventory_permission_required(view):
    """
    Only the Warehouse Manager can manage inventory.
    """
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not can_manage_inventory():
            if _is_api_request():
                return jsonify(
                    error="You do not have permission to manage inventory."
                ), 403
            return redirect("/orders")

        return view(*args, **kwargs)

    return wrapped

# Sprint 4: Inventory editing permission
def inventory_edit_required(view):
    """
    The Warehouse Manager and Supply Chain Manager
    can edit existing inventory.
    """
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not can_edit_inventory():
            if _is_api_request():
                return jsonify(
                    error="You do not have permission to edit inventory."
                ), 403
            return redirect("/orders")

        return view(*args, **kwargs)

    return wrapped

def admin_required(view):
    """
    Only the Admin can create accounts.
    """
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not is_admin():
            if _is_api_request():
                return jsonify(
                    error="You do not have permission to manage accounts."
                ), 403
            return redirect("/orders")

        return view(*args, **kwargs)

    return wrapped
