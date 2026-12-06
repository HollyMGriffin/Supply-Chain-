let allOrders = [];
let selectedStatus = "All";
let searchTerm = "";

/**
 * Only the supply chain manager gets the Edit and Cancel buttons.
 * The server enforces this too; this just hides the controls.
 */
function canEditOrders() {
    return document.getElementById("ordersTable").dataset.canEdit === "true";
}

/**
 * Statuses whose orders are still on their way and can be acted on.
 */
const WARNING_STATUSES = ["Pending", "Requested", "In Transit"];

/**
 * Returns "late" if the order arrives after its required-by date,
 * "near" if it arrives within the warning window before it, or "".
 * Matches get_arrival_warnings on the server.
 * @param {*} order
 * @returns {string}
 */
function arrivalWarning(order) {
    if (!WARNING_STATUSES.includes(order.status)) {
        return "";
    }

    const days = Number(
        document.getElementById("ordersTable").dataset.warningDays
    );
    const arrival = new Date(order.expected_arrival + "T00:00:00Z");
    const required = new Date(order.required_by_date + "T00:00:00Z");
    const dayInMilliseconds = 24 * 60 * 60 * 1000;

    if (arrival > required) {
        return "late";
    }

    if (required - arrival <= days * dayInMilliseconds) {
        return "near";
    }

    return "";
}

/**
 * Only the warehouse manager gets the Mark In Transit and
 * Mark Delivered buttons.
 */
function canShipOrders() {
    return document.getElementById("ordersTable").dataset.canShip === "true";
}

/**
 * Sends a status change (request, ship or deliver) to the server.
 * @param {number} orderId
 * @param {string} action "request", "ship" or "deliver"
 * @param {string} question confirmation shown first
 */
async function changeOrderStatus(orderId, action, question) {
    if (!confirm(question)) {
        return;
    }

    try {
        const response = await fetch(`/api/orders/${orderId}/${action}`, {
            method: "POST"
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.error || "Unable to update order.");
            return;
        }

        alert(result.message);
        // Reload so the warehouse manager's notification updates too.
        window.location.reload();

    } catch (error) {
        alert("Connection error. Order was not updated.");
    }
}

/**
 * Retrieves orders from db and calls function to display them
 */
async function loadOrders() {
    try {
        const response = await fetch("/api/orders");

        if (response.status === 401) {
            window.location.href = "/";
            return;
        }

        if (!response.ok) {
            throw new Error("Failed to load orders");
        }

        allOrders = await response.json();

        updateTabCounts();
        showSelectedOrders();

    } catch (error) {
        console.error("Error:", error);
        alert("Connection error. Unable to load orders.");
        allOrders = [];
        updateTabCounts();
        showSelectedOrders();
    }
}

/**
 * Cancels an order by sending a POST request to the server.
 * @param {number} orderId 
 * @returns 
 */
async function cancelOrder(orderId) {
    if (!confirm("Are you sure you want to cancel this order?")) {
        return;
    }

    try {
        const response = await fetch(`/api/orders/${orderId}/cancel`, {
            method: "POST"
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.error || "Unable to cancel order.");
            return;
        }

        alert("Order successfully canceled!");
        loadOrders();

    } catch (error) {
        alert("Connection error. Order was not canceled.");
    }
}

/**
 * Checks if 24 hours have passed since order creation. Used
 * to decide if the edit and cancel buttons should be enabled.
 * @param {string} createdAt 
 * @returns {bool}
 */
function isOrderExpired(createdAt) {
    const createdDate = new Date(
        createdAt.replace(" ", "T") + "Z"
    );

    const now = new Date();

    const oneDayInMilliseconds = 24 * 60 * 60 * 1000;

    return now.getTime() - createdDate.getTime() >= oneDayInMilliseconds;
}

/**
 * Checks if an order's number, material, or supplier contains the
 * search text. An empty search matches every order.
 * @param {*} order
 * @returns {bool}
 */
function matchesSearch(order) {
    if (searchTerm === "") {
        return true;
    }

    return [order.id, order.material, order.supplier, order.destination].some(value =>
        String(value).toLowerCase().includes(searchTerm)
    );
}

/**
 * Returns the orders that match the current search text.
 */
function getSearchedOrders() {
    return allOrders.filter(matchesSearch);
}

/**
 * Saves the search box text and refreshes the tab counts and table.
 */
function searchOrders() {
    searchTerm = document.getElementById("searchInput").value
        .trim()
        .toLowerCase();

    updateTabCounts();
    showSelectedOrders();
}

/**
 * Updates the count badge on each status tab.
 */
function updateTabCounts() {
    const orders = getSearchedOrders();

    document.querySelectorAll(".status-tab").forEach(tab => {
        const status = tab.dataset.status;
        const count = status === "All"
            ? orders.length
            : orders.filter(order => order.status === status).length;

        tab.querySelector(".tab-count").textContent = count;
    });
}

/**
 * Displays only the orders that match the selected status tab.
 */
function showSelectedOrders() {
    const searchedOrders = getSearchedOrders();
    const orders = selectedStatus === "All"
        ? searchedOrders
        : searchedOrders.filter(order => order.status === selectedStatus);

    displayOrders(orders);
}

/**
 * Marks the clicked tab as active and filters the table.
 * @param {HTMLElement} tab
 */
function selectTab(tab) {
    document.querySelectorAll(".status-tab").forEach(otherTab => {
        otherTab.classList.remove("active");
        otherTab.setAttribute("aria-selected", "false");
    });

    tab.classList.add("active");
    tab.setAttribute("aria-selected", "true");

    selectedStatus = tab.dataset.status;
    showSelectedOrders();
}

/**
 * Creates table rows for each order in the db.
 * @param {*} orders 
 * @returns 
 */
function displayOrders(orders) {
    const tableBody = document.getElementById("ordersTableBody");

    tableBody.replaceChildren();

    if (orders.length === 0) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = canEditOrders() || canShipOrders() ? 9 : 8;
        cell.textContent = searchTerm === ""
            ? "No orders found."
            : "No orders match your search.";

        row.appendChild(cell);
        tableBody.appendChild(row);
        return;
    }

    orders.forEach(order => {
        const row = document.createElement("tr");

        const warning = arrivalWarning(order);
        if (warning === "late") {
            row.classList.add("arrival-late");
            row.title = "Arrives after the project start date";
        } else if (warning === "near") {
            row.classList.add("arrival-near");
            row.title = "Arrives close to the project start date";
        }

        const values = [
            order.id,
            order.material,
            order.quantity,
            order.supplier,
            order.expected_arrival,
            order.required_by_date,
            order.destination || "—",
            order.status
        ];

        values.forEach(value => {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        });

        if (canShipOrders()) {
            const actionsCell = document.createElement("td");

            if (order.status === "Requested") {
                const shipButton = document.createElement("button");
                shipButton.textContent = "Mark In Transit";
                shipButton.addEventListener("click", () => changeOrderStatus(
                    order.id, "ship", "Mark this order as in transit?"
                ));
                actionsCell.appendChild(shipButton);
            }

            if (order.status === "In Transit") {
                const deliverButton = document.createElement("button");
                deliverButton.textContent = "Mark Delivered";
                deliverButton.addEventListener("click", () => changeOrderStatus(
                    order.id, "deliver", "Mark this order as delivered?"
                ));
                actionsCell.appendChild(deliverButton);
            }

            row.appendChild(actionsCell);
            tableBody.appendChild(row);
            return;
        }

        if (!canEditOrders()) {
            tableBody.appendChild(row);
            return;
        }

        const actionsCell = document.createElement("td");

        const expired = isOrderExpired(order.created_at);

        const editButton = document.createElement("button");
        editButton.textContent = "Edit";
        editButton.disabled = expired || order.status !== "Pending";

        editButton.addEventListener("click", () => {
            window.location.href = `/orders/${order.id}/edit`;
        });

        const cancelButton = document.createElement("button");
        cancelButton.textContent = "Cancel";

        cancelButton.disabled = expired || order.status !== "Pending";
        cancelButton.addEventListener("click", () => cancelOrder(order.id));
        // Requesting is allowed any time while the order is pending,
        // even after the 24 hour edit window.
        const requestButton = document.createElement("button");
        requestButton.textContent = "Request";
        requestButton.disabled = order.status !== "Pending";
        requestButton.addEventListener("click", () => changeOrderStatus(
            order.id, "request",
            "Request this order? The warehouse manager will be notified."
        ));

        actionsCell.appendChild(editButton);
        actionsCell.appendChild(cancelButton);
        actionsCell.appendChild(requestButton);

        row.appendChild(actionsCell);
        tableBody.appendChild(row);
    });
}


document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".status-tab").forEach(tab => {
        tab.addEventListener("click", () => selectTab(tab));
    });

    const searchInput = document.getElementById("searchInput");

    // Filter as the user types, and also on Enter or the Search button.
    searchInput.addEventListener("input", searchOrders);
    searchInput.addEventListener("keydown", event => {
        if (event.key === "Enter") {
            searchOrders();
        }
    });
    document.getElementById("searchButton")
        .addEventListener("click", searchOrders);

    // Only shown to the supply chain manager.
    const addOrderButton = document.getElementById("addOrderButton");
    if (addOrderButton) {
        addOrderButton.addEventListener("click", () => {
            window.location.href = "/orders/new";
        });
    }

    // The warehouse manager's notification links to /orders#Requested.
    const linkedStatus = decodeURIComponent(location.hash.slice(1));
    const linkedTab = [...document.querySelectorAll(".status-tab")]
        .find(tab => tab.dataset.status === linkedStatus);
    if (linkedTab) {
        selectTab(linkedTab);
    }

    loadOrders();
});