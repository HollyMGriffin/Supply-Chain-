
from datetime import date, datetime, timezone
from flask import Blueprint, jsonify, request
from db.order_repository import (
    get_all_orders, get_order, add_order,
    update_order, cancel_order, request_order, ship_order,
    deliver_order
)
from auth import (
    login_required, edit_permission_required, ship_permission_required,
    visible_statuses, can_view_order
)

orders_bp = Blueprint(
    "orders_api",
    __name__,
    url_prefix="/api/orders"
)
def is_order_expired(order):
    created = datetime.fromisoformat(
        order["created_at"]
    ).replace(tzinfo=timezone.utc)

    return (
        datetime.now(timezone.utc) - created
    ).total_seconds() >= 24 * 60 * 60

def validate_order(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid order information.")

        # Reject HTML tags in user input
        if "<" in material or ">" in material:
            return None, "Material cannot contain HTML tags."

        if "<" in supplier or ">" in supplier:
            return None, "Supplier cannot contain HTML tags."

    inventory_id = data.get("inventory_id")
    if (
        isinstance(inventory_id, bool)
        or not str(inventory_id).isdigit()
        or int(inventory_id) <= 0
    ):
        raise ValueError("Please select an available inventory item.")
    inventory_id = int(inventory_id)

    try:
        quantity = int(data.get("quantity"))
        if str(data.get("quantity")) != str(quantity) or quantity <= 0:
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError("Quantity must be a positive whole number.")

    arrival = str(data.get("expected_arrival") or "")
    required = str(data.get("required_by_date") or "")

    try:
        arrival_date = date.fromisoformat(arrival)
        date.fromisoformat(required)

        if arrival_date < date.today():
            raise ValueError("Arrival date cannot be in the past.")

    except ValueError as error:
        if str(error) == "Arrival date cannot be in the past.":
            raise
        raise ValueError("Please enter valid dates.")

    destination = str(data.get("destination") or "").strip()
    if not destination:
        raise ValueError("Please enter a destination for the order.")
    if len(destination) > 200:
        raise ValueError("Destination must be 200 characters or fewer.")
    if "<" in destination or ">" in destination:
        raise ValueError("Destination cannot contain HTML tags.")

    result = {
        "inventory_id": inventory_id,
        "destination": destination,
        "quantity": quantity,
        "expected_arrival": arrival,
        "required_by_date": required
    }

    return result


@orders_bp.route("", methods=["GET"])
@login_required
def list_orders():
    return jsonify(get_all_orders(visible_statuses()))


@orders_bp.route("/<int:order_id>", methods=["GET"])
@login_required
def read_order(order_id):
    order = get_order(order_id)
    if order is None or not can_view_order(order):
        return jsonify(error="Order not found."), 404
    return jsonify(order)


@orders_bp.route("", methods=["POST"])
@edit_permission_required
def create_order():
    try:
        data = validate_order(request.get_json(silent=True))
        order_id = add_order(data)
        return jsonify(
            message="Order successfully added!",
            id=order_id
        ), 201
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except Exception:
        return jsonify(error="Unable to save order."), 500



@orders_bp.route("/<int:order_id>", methods=["PUT"])
@edit_permission_required
def edit_order(order_id):
    order = get_order(order_id)

    if order is None:
        return jsonify(error="Order not found."), 404

    if is_order_expired(order):
        return jsonify(
            error="This order can no longer be edited after 24 hours."
        ), 409

    if order["status"] != "Pending":
        return jsonify(error="This order cannot be updated."), 409

    try:
        data = validate_order(request.get_json(silent=True))

        if not update_order(order_id, data):
            return jsonify(error="Order can no longer be updated."), 409

        return jsonify(message="Order successfully updated!")

    except ValueError as error:
        return jsonify(error=str(error)), 400

    except Exception:
        return jsonify(error="Unable to update order."), 500


@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
@edit_permission_required
def cancel_existing_order(order_id):
    order = get_order(order_id)

    if order is None:
        return jsonify(error="Order not found."), 404

    if is_order_expired(order):
        return jsonify(
            error="This order can no longer be canceled after 24 hours."
        ), 409

    if order["status"] != "Pending":
        return jsonify(
            error="This order cannot be canceled because it is already in transit, delivered or canceled."
        ), 409

    try:
        if not cancel_order(order_id):
            return jsonify(error="Order can no longer be canceled."), 409

        return jsonify(message="Order successfully canceled!")

    except Exception:
        return jsonify(error="Unable to cancel order."), 500


@orders_bp.route("/<int:order_id>/request", methods=["POST"])
@edit_permission_required
def request_existing_order(order_id):
    order = get_order(order_id)

    if order is None:
        return jsonify(error="Order not found."), 404

    if order["status"] != "Pending":
        return jsonify(error="Only pending orders can be requested."), 409

    if not request_order(order_id):
        return jsonify(error="Order can no longer be requested."), 409

    return jsonify(
        message="Order requested! The warehouse manager has been notified."
    )


@orders_bp.route("/<int:order_id>/ship", methods=["POST"])
@ship_permission_required
def ship_existing_order(order_id):
    order = get_order(order_id)

    if order is None:
        return jsonify(error="Order not found."), 404

    if order["status"] != "Requested":
        return jsonify(
            error="Only requested orders can be marked in transit."
        ), 409

    if not ship_order(order_id):
        return jsonify(error="Order can no longer be marked in transit."), 409

    return jsonify(message="Order marked as in transit!")


@orders_bp.route("/<int:order_id>/deliver", methods=["POST"])
@ship_permission_required
def deliver_existing_order(order_id):
    order = get_order(order_id)

    if order is None:
        return jsonify(error="Order not found."), 404

    if order["status"] != "In Transit":
        return jsonify(
            error="Only in transit orders can be marked delivered."
        ), 409

    if not deliver_order(order_id):
        return jsonify(error="Order can no longer be marked delivered."), 409

    return jsonify(message="Order marked as delivered!")
