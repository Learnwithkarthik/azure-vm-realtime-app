import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "student_portal.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-in-production")
app.config["DATABASE"] = DATABASE


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );
        """
    )
    db.commit()
    db.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(**kwargs)
    return wrapped_view


@app.context_processor
def inject_current_year():
    return {"current_year": datetime.utcnow().year}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return {"status": "healthy", "service": "azure-vm-student-portal"}, 200


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        error = None
        if not full_name:
            error = "Full name is required."
        elif not email or "@" not in email:
            error = "Enter a valid email address."
        elif len(password) < 6:
            error = "Password must contain at least 6 characters."

        if error is None:
            db = get_db()
            try:
                cursor = db.execute(
                    """
                    INSERT INTO users (full_name, email, password_hash, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        full_name,
                        email,
                        generate_password_hash(password),
                        datetime.utcnow().isoformat(timespec="seconds"),
                    ),
                )
                user_id = cursor.lastrowid
                db.execute(
                    "INSERT INTO activities (user_id, action, created_at) VALUES (?, ?, ?)",
                    (user_id, "Account created", datetime.utcnow().isoformat(timespec="seconds")),
                )
                db.commit()
                flash("Registration completed. You can now log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                error = "An account already exists with this email."

        flash(error, "danger")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = get_db().execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "danger")
        else:
            session.clear()
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            db = get_db()
            db.execute(
                "INSERT INTO activities (user_id, action, created_at) VALUES (?, ?, ?)",
                (user["id"], "Logged in", datetime.utcnow().isoformat(timespec="seconds")),
            )
            db.commit()
            return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    user = db.execute(
        "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
        (session["user_id"],),
    ).fetchone()
    activities = db.execute(
        """
        SELECT action, created_at
        FROM activities
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 8
        """,
        (session["user_id"],),
    ).fetchall()
    total_users = db.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
    return render_template(
        "dashboard.html",
        user=user,
        activities=activities,
        total_users=total_users,
    )


@app.route("/activity", methods=["POST"])
@login_required
def add_activity():
    action = request.form.get("action", "").strip()
    if action:
        db = get_db()
        db.execute(
            "INSERT INTO activities (user_id, action, created_at) VALUES (?, ?, ?)",
            (session["user_id"], action[:120], datetime.utcnow().isoformat(timespec="seconds")),
        )
        db.commit()
        flash("Activity added successfully.", "success")
    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
