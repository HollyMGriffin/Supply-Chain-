
import os
from flask import Flask, redirect, render_template
from waitress import serve
from auth import (
    current_user, login_required, edit_permission_required,
    inventory_permission_required, inventory_view_required,
    admin_required, is_admin,
    can_edit_orders, can_manage_inventory, can_view_inventory,
    can_ship_orders, visible_statuses,
    can_edit_inventory, inventory_edit_required
)
from database import initialize_database
from db.order_repository import (
    count_orders_with_status, get_arrival_warnings, ARRIVAL_WARNING_DAYS
)
from routes.auth import auth_bp
from routes.orders import orders_bp
from routes.inventory import inventory_bp
from routes.users import users_bp




app = Flask(__name__)

# Set SECRET_KEY in the environment for anything beyond local testing.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

app.register_blueprint(auth_bp)
app.register_blueprint(orders_bp)
app.register_blueprint(inventory_bp)
app.register_blueprint(users_bp)

initialize_database()


@app.context_processor
def inject_user():
    statuses = visible_statuses()
    can_ship = can_ship_orders()
    can_edit = can_edit_orders()
    return {
        "user": current_user(),
        "can_edit": can_edit,
        # Supply Chain Manager's notification: orders arriving close to,
        # or after, their required-by (project start) date.
        "arrival_warnings": get_arrival_warnings() if can_edit else [],
        "arrival_warning_days": ARRIVAL_WARNING_DAYS,
        "can_ship": can_ship,
        # Warehouse manager's notification: orders waiting to be shipped.
        "requested_count": (
            count_orders_with_status("Requested") if can_ship else 0
        ),
        "can_view_inventory": can_view_inventory(),
        "can_manage_inventory": can_manage_inventory(),
        "can_edit_inventory": can_edit_inventory(),
        "is_admin": is_admin(),
        "visible_statuses": list(statuses) if statuses is not None else None
    }

# Sprint 4: Updated security headers based on OWASP ZAP findings
@app.after_request
def set_security_headers(resp):
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "frame-ancestors 'none'; "
        "form-action 'self'; "
        "base-uri 'self'"
    )
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@app.route("/")
def login_page():
    if current_user() is not None:
        return redirect("/orders")
    return render_template("login.html")


@app.route("/orders")
@login_required
def orders_page():
    return render_template("orders.html")


# Sprint 3: Warehouse Inventory page
@app.route("/inventory")
@inventory_view_required
def inventory_page():
    return render_template("inventory.html")


# Sprint 3: Add Inventory page
@app.route("/inventory/new")
@inventory_permission_required
def add_inventory_page():
    return render_template("add_inventory.html")

# Sprint 4: Both managers can edit existing inventory
@app.route("/inventory/<int:item_id>/edit")
@inventory_edit_required
def edit_inventory_page(item_id):
    return render_template("edit_inventory.html")



# Admin: create accounts
@app.route("/users")
@admin_required
def users_page():
    return render_template("users.html")


# Any logged-in user can change their own password
@app.route("/account/password")
@login_required
def change_password_page():
    return render_template("change_password.html")


@app.route("/orders/new")
@edit_permission_required
def add_order_page():
    return render_template("add_order.html")


@app.route("/orders/<int:order_id>/edit")
@edit_permission_required
def edit_order_page(order_id):
    return render_template(
        "edit_order.html",
        order_id=order_id
    )


# Sprint 4: Use Waitress to prevent server version disclosure
if __name__ == "__main__":
    print("Starting Supply Chain Inventory Tracker...")
    print("Server URL: http://127.0.0.1:5000")

    serve(
        app,
        host="127.0.0.1",
        port=5000,
        ident="webserver"
    )