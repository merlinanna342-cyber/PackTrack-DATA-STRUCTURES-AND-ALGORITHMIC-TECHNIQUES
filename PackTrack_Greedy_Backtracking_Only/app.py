import os
import sqlite3
import random
import string
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash

import ds

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "packtrack.db")

app = Flask(__name__)
app.secret_key = "packtrack-dsa-project-secret-key"

STATUS_FLOW = ["Booked", "Picked Up", "In Transit", "At Hub", "Out for Delivery", "Delivered"]
CATEGORIES = ["Mobile & Accessories", "Computer Parts", "Documents", "Clothing & Misc"]
PRIORITIES = ["Low", "Medium", "High"]

# In-memory stack shared across the app for quick status reversals in the operations dashboard
ACTION_STACK = ds.Stack()


# ---------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    first_time = not os.path.exists(DB_PATH)
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        );

        CREATE TABLE IF NOT EXISTS warehouses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            location TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS warehouse_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_warehouse INTEGER NOT NULL,
            to_warehouse INTEGER NOT NULL,
            distance INTEGER NOT NULL,
            FOREIGN KEY (from_warehouse) REFERENCES warehouses(id),
            FOREIGN KEY (to_warehouse) REFERENCES warehouses(id)
        );

        CREATE TABLE IF NOT EXISTS packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tracking_no TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            receiver_name TEXT NOT NULL,
            receiver_address TEXT NOT NULL,
            category TEXT NOT NULL,
            weight REAL NOT NULL,
            value REAL NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Booked',
            source_warehouse INTEGER,
            dest_warehouse INTEGER,
            cost REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS package_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (package_id) REFERENCES packages(id)
        );
        """
    )
    db.commit()

    if first_time:
        # seed admin account
        db.execute(
            "INSERT INTO users (username, password, full_name, role) VALUES (?, ?, ?, ?)",
            ("admin", generate_password_hash("admin123"), "System Admin", "admin"),
        )
        # seed warehouses (graph nodes)
        warehouses = [
            ("Bengaluru Hub", "Bengaluru"),
            ("Kolar Hub", "Kolar"),
            ("Chennai Hub", "Chennai"),
            ("Hyderabad Hub", "Hyderabad"),
            ("Mysuru Hub", "Mysuru"),
        ]
        db.executemany("INSERT INTO warehouses (name, location) VALUES (?, ?)", warehouses)

        # seed graph edges (warehouse_links) with distances in km
        links = [
            (1, 2, 65),   # Bengaluru - Kolar
            (1, 5, 145),  # Bengaluru - Mysuru
            (1, 3, 350),  # Bengaluru - Chennai
            (1, 4, 570),  # Bengaluru - Hyderabad
            (2, 3, 300),  # Kolar - Chennai
            (4, 3, 620),  # Hyderabad - Chennai
        ]
        db.executemany(
            "INSERT INTO warehouse_links (from_warehouse, to_warehouse, distance) VALUES (?, ?, ?)",
            links,
        )
        db.commit()
    db.close()


# ---------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def generate_tracking_no():
    return "PKT" + "".join(random.choices(string.digits, k=6))


# ---------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        full_name = request.form["full_name"].strip()
        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        if existing:
            flash("Username already taken.", "danger")
            return redirect(url_for("register"))
        db.execute(
            "INSERT INTO users (username, password, full_name, role) VALUES (?, ?, ?, 'user')",
            (username, generate_password_hash(password), full_name),
        )
        db.commit()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("admin_dashboard") if user["role"] == "admin" else url_for("user_dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------
# USER routes
# ---------------------------------------------------------------
@app.route("/user/dashboard")
@login_required
def user_dashboard():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM packages WHERE user_id=? ORDER BY created_at DESC", (session["user_id"],)
    ).fetchall()

    # Rebuild the shipment list in the same order as the service records for display
    ll = ds.LinkedList()
    for r in rows:
        ll.insert_end(dict(r))
    packages = ll.traverse()

    return render_template("user_dashboard.html", packages=packages)


@app.route("/user/book", methods=["GET", "POST"])
@login_required
def book_package():
    db = get_db()
    warehouses = db.execute("SELECT * FROM warehouses").fetchall()

    if request.method == "POST":
        receiver_name = request.form["receiver_name"].strip()
        receiver_address = request.form["receiver_address"].strip()
        category = request.form["category"]
        weight = float(request.form["weight"])
        value = float(request.form["value"])
        priority = request.form["priority"]
        source_id = int(request.form["source_warehouse"])
        dest_id = int(request.form["dest_warehouse"])

        # find distance via graph edge (or BFS path length as fallback)
        link = db.execute(
            "SELECT distance FROM warehouse_links WHERE (from_warehouse=? AND to_warehouse=?) "
            "OR (from_warehouse=? AND to_warehouse=?)",
            (source_id, dest_id, dest_id, source_id),
        ).fetchone()
        distance = link["distance"] if link else 100  # default distance if not directly linked

        # Use the delivery cost engine to calculate shipping based on weight and route distance
        cost, postfix_steps = ds.calculate_shipping_cost(weight, distance)

        tracking_no = generate_tracking_no()
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cur = db.execute(
            """INSERT INTO packages (tracking_no, user_id, receiver_name, receiver_address, category,
               weight, value, priority, status, source_warehouse, dest_warehouse, cost, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Booked', ?, ?, ?, ?)""",
            (tracking_no, session["user_id"], receiver_name, receiver_address, category,
             weight, value, priority, source_id, dest_id, cost, created_at),
        )
        package_id = cur.lastrowid
        db.execute(
            "INSERT INTO package_history (package_id, status, timestamp) VALUES (?, 'Booked', ?)",
            (package_id, created_at),
        )
        db.commit()

        flash(f"Package booked! Tracking No: {tracking_no} | Cost: Rs.{cost:.2f} "
              f"(postfix: {' '.join(postfix_steps)})", "success")
        return redirect(url_for("user_dashboard"))

    return render_template("book_package.html", warehouses=warehouses, categories=CATEGORIES, priorities=PRIORITIES)


@app.route("/user/track", methods=["GET", "POST"])
@login_required
def track_package():
    db = get_db()
    result, history, comparisons, method = None, [], None, None

    if request.method == "POST":
        tracking_no = request.form["tracking_no"].strip().upper()
        method = request.form.get("method", "bst")
        rows = db.execute("SELECT * FROM packages").fetchall()

        if method == "bst":
            # Shipment index lookup based on tracking number
            bst = ds.BST()
            for r in rows:
                bst.insert(r["tracking_no"], dict(r))
            result, comparisons = bst.search(tracking_no)
        elif method == "linear":
            # Full scan fallback for tracking lookups
            data = [dict(r) for r in rows]
            idx, comparisons = ds.linear_search(data, tracking_no, key=lambda x: x["tracking_no"])
            result = data[idx] if idx != -1 else None
        else:
            # Fast lookup using a sorted package index
            data = ds.merge_sort([dict(r) for r in rows], key=lambda x: x["tracking_no"])
            idx, comparisons = ds.binary_search(data, tracking_no, key=lambda x: x["tracking_no"])
            result = data[idx] if idx != -1 else None

        if result:
            history = db.execute(
                "SELECT * FROM package_history WHERE package_id=? ORDER BY id", (result["id"],)
            ).fetchall()
        else:
            flash("No package found with that tracking number.", "warning")

    return render_template("track_package.html", result=result, history=history,
                            comparisons=comparisons, method=method)


# ---------------------------------------------------------------
# ADMIN routes
# ---------------------------------------------------------------
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    db = get_db()
    total_packages = db.execute("SELECT COUNT(*) c FROM packages").fetchone()["c"]
    total_users = db.execute("SELECT COUNT(*) c FROM users WHERE role='user'").fetchone()["c"]
    total_warehouses = db.execute("SELECT COUNT(*) c FROM warehouses").fetchone()["c"]
    pending = db.execute("SELECT COUNT(*) c FROM packages WHERE status != 'Delivered'").fetchone()["c"]
    return render_template("admin_dashboard.html", total_packages=total_packages, total_users=total_users,
                            total_warehouses=total_warehouses, pending=pending)


@app.route("/admin/packages", methods=["GET", "POST"])
@admin_required
def admin_packages():
    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT * FROM packages").fetchall()]
    sort_by = request.args.get("sort_by", "created_at")
    algo = request.args.get("algo", "merge")

    key_fn = {
        "weight": lambda x: x["weight"],
        "value": lambda x: x["value"],
        "created_at": lambda x: x["created_at"],
    }.get(sort_by, lambda x: x["created_at"])

    perf = ds.compare_sorts(rows, key=key_fn) if rows else None
    sorted_rows = ds.merge_sort(rows, key=key_fn) if algo == "merge" else ds.quick_sort(rows, key=key_fn)

    return render_template("all_packages.html", packages=sorted_rows, sort_by=sort_by, algo=algo, perf=perf)


@app.route("/admin/packages/status/<int:package_id>", methods=["POST"])
@admin_required
def update_status(package_id):
    db = get_db()
    new_status = request.form["status"]
    pkg = db.execute("SELECT * FROM packages WHERE id=?", (package_id,)).fetchone()
    if pkg:
        # Save the previous package state for quick rollback from the operations panel
        ACTION_STACK.push({"package_id": package_id, "prev_status": pkg["status"]})
        db.execute("UPDATE packages SET status=? WHERE id=?", (new_status, package_id))
        db.execute(
            "INSERT INTO package_history (package_id, status, timestamp) VALUES (?, ?, ?)",
            (package_id, new_status, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        db.commit()
        flash(f"Package #{package_id} status updated to '{new_status}'.", "success")
    return redirect(url_for("admin_packages"))


@app.route("/admin/undo", methods=["GET", "POST"])
@admin_required
def undo_status():
    db = get_db()
    if request.method == "POST":
        action = ACTION_STACK.pop()
        if action:
            db.execute("UPDATE packages SET status=? WHERE id=?", (action["prev_status"], action["package_id"]))
            db.execute(
                "INSERT INTO package_history (package_id, status, timestamp) VALUES (?, ?, ?)",
                (action["package_id"], action["prev_status"] + " (undo)", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            db.commit()
            flash(f"Undo successful: package #{action['package_id']} reverted to '{action['prev_status']}'.", "success")
        else:
            flash("Nothing to undo.", "info")
        return redirect(url_for("undo_status"))
    return render_template("undo.html", stack_items=ACTION_STACK.to_list())


@app.route("/admin/queue", methods=["GET", "POST"])
@admin_required
def dispatch_queue():
    db = get_db()
    rows = db.execute("SELECT * FROM packages WHERE status='Booked' ORDER BY created_at").fetchall()

    # Dispatch queue for shipments waiting to leave the hub
    q = ds.Queue()
    for r in rows:
        q.enqueue(dict(r))

    if request.method == "POST":
        dispatched = q.dequeue()
        if dispatched:
            db.execute("UPDATE packages SET status='Picked Up' WHERE id=?", (dispatched["id"],))
            db.execute(
                "INSERT INTO package_history (package_id, status, timestamp) VALUES (?, 'Picked Up', ?)",
                (dispatched["id"], datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            db.commit()
            flash(f"Shipment {dispatched['tracking_no']} moved to pickup stage.", "success")
        else:
            flash("Queue is empty.", "info")
        return redirect(url_for("dispatch_queue"))

    return render_template("queue.html", queue_items=q.to_list())


@app.route("/admin/categories")
@admin_required
def categories():
    tree = ds.build_category_tree()
    return render_template(
        "categories.html",
        inorder=ds.inorder(tree),
        preorder=ds.preorder(tree),
        postorder=ds.postorder(tree),
    )

@app.route("/admin/warehouses", methods=["GET", "POST"])
@admin_required
def warehouses():
    db = get_db()
    if request.method == "POST":
        name = request.form["name"].strip()
        location = request.form["location"].strip()
        try:
            db.execute("INSERT INTO warehouses (name, location) VALUES (?, ?)", (name, location))
            db.commit()
            flash(f"Warehouse '{name}' added.", "success")
        except sqlite3.IntegrityError:
            flash("Warehouse name already exists.", "danger")
        return redirect(url_for("warehouses"))

    all_wh = db.execute("SELECT * FROM warehouses").fetchall()
    links = db.execute(
        """SELECT wl.*, w1.name as from_name, w2.name as to_name FROM warehouse_links wl
           JOIN warehouses w1 ON wl.from_warehouse = w1.id
           JOIN warehouses w2 ON wl.to_warehouse = w2.id"""
    ).fetchall()
    return render_template("warehouses.html", warehouses=all_wh, links=links)

@app.route("/admin/warehouses/link", methods=["POST"])
@admin_required
def add_link():
    db = get_db()
    from_id = int(request.form["from_warehouse"])
    to_id = int(request.form["to_warehouse"])
    distance = int(request.form["distance"])
    if from_id != to_id:
        db.execute(
            "INSERT INTO warehouse_links (from_warehouse, to_warehouse, distance) VALUES (?, ?, ?)",
            (from_id, to_id, distance),
        )
        db.commit()
        flash("Route link added.", "success")
    return redirect(url_for("warehouses"))

@app.route("/admin/route", methods=["GET", "POST"])
@admin_required
def route_finder():
    db = get_db()
    all_wh = db.execute("SELECT * FROM warehouses").fetchall()
    links = db.execute("SELECT * FROM warehouse_links").fetchall()

    # Build the warehouse route network from database records
    graph = ds.Graph()
    id_to_name = {w["id"]: w["name"] for w in all_wh}
    for link in links:
        graph.add_edge(link["from_warehouse"], link["to_warehouse"], link["distance"])

    path, algo = None, None
    if request.method == "POST":
        source = int(request.form["source"])
        dest = int(request.form["dest"])
        algo = request.form.get("algo", "bfs")
        raw_path = graph.bfs_path(source, dest) if algo == "bfs" else graph.dfs_path(source, dest)
        path = [id_to_name[n] for n in raw_path] if raw_path else None
        if not path:
            flash("No route found between selected warehouses.", "warning")

    return render_template("route_finder.html", warehouses=all_wh, path=path, algo=algo)

@app.route("/admin/truck-loading", methods=["GET", "POST"])
@admin_required
def truck_loading():
    db = get_db()
    result = None
    capacity = 50
    if request.method == "POST":
        capacity = int(request.form["capacity"])
        rows = db.execute("SELECT * FROM packages WHERE status != 'Delivered'").fetchall()
        items = [{"id": r["id"], "tracking_no": r["tracking_no"], "weight": r["weight"], "value": r["value"]}
                  for r in rows]
        # Optimize the truck load by selecting the highest-value shipments within capacity
        max_value, selected = ds.knapsack_01(items, capacity)
        total_weight = sum(i["weight"] for i in selected)
        result = {"max_value": max_value, "selected": selected, "total_weight": total_weight}

    return render_template("truck_loading.html", capacity=capacity, result=result)

@app.route("/admin/greedy-dispatch")
@admin_required
def greedy_dispatch_page():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM packages WHERE status != 'Delivered'"
    ).fetchall()
    packages = [dict(r) for r in rows]
    ordered_packages = ds.greedy_dispatch(packages)
    return render_template("greedy_dispatch.html", packages=ordered_packages)


@app.route("/admin/backtracking", methods=["GET", "POST"])
@admin_required
def backtracking_page():
    db = get_db()
    capacity = 50
    result = None

    rows = db.execute(
        "SELECT * FROM packages WHERE status != 'Delivered'"
    ).fetchall()

    packages = [
        {
            "id": r["id"],
            "tracking_no": r["tracking_no"],
            "weight": float(r["weight"]),
            "value": float(r["value"]),
            "priority": r["priority"]
        }
        for r in rows
    ]

    if request.method == "POST":
        try:
            capacity = float(request.form.get("capacity", 50))

            if capacity <= 0:
                flash("Capacity must be greater than zero.", "warning")

            elif not packages:
                flash(
                    "Register packages before running Backtracking.",
                    "warning"
                )

            else:
                total_weight, selected = ds.backtracking_packages(
                    packages, capacity
                )

                result = {
                    "selected": selected,
                    "total_weight": total_weight,
                    "capacity": capacity
                }

        except (ValueError, TypeError):
            flash("Enter a valid weight capacity.", "warning")

    return render_template(
        "backtracking.html",
        capacity=capacity,
        result=result
    )