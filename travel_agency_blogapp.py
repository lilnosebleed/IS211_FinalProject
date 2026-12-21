import sqlite3
from flask import Flask, request, redirect, url_for, session, render_template_string, render_template

app = Flask(__name__)
app.secret_key = "dev-secret-key"
DB = "silkroad_blog.db"


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
"""creates tables if missing and seeds a default admin user on first run."""
    with get_db() as conn:
        with open("psuedodatabase_schema.sql", "r") as f:
            conn.executescript(f.read())
        # Add one default login if the table is empty
        user = conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
        if not user:
            conn.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                ("admin", "password123"),
            )

REGIONS = ["Samarkand", "Bukhara", "Khorezm", "Tashkent", "Ferghana"]

@app.route("/")
"""renders posts in reverse chronological order and optionally filtered by region."""
def home():
    selected_region = request.args.get("region", "")
    with get_db() as conn:
        if selected_region:
            posts = conn.execute(
                "SELECT * FROM posts WHERE region = ? ORDER BY created_at DESC",
                (selected_region,),
            ).fetchall()
        else:
            posts = conn.execute(
                "SELECT * FROM posts ORDER BY created_at DESC"
            ).fetchall()
    return render_template(
        "home.html",
        posts=posts,
        regions=REGIONS,
        selected_region=selected_region,
    )


@app.route("/login", methods=["GET", "POST"])
"""verifies credentials against users and redirects to /dashboard."""
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        with get_db() as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ? AND password = ?",
                (username, password),
            ).fetchone()
        if user:
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        error = "Invalid username or password."
    return render_template("login.html", error=error)


@app.route("/logout")
"""clears the active session and returns to /."""
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/dashboard")
"""lists only the signed in user's posts for editing or deletion."""
def dashboard():
    if "username" not in session:
        return redirect(url_for("login"))
    with get_db() as conn:
        posts = conn.execute(
            "SELECT * FROM posts WHERE author = ? ORDER BY created_at DESC",
            (session["username"],),
        ).fetchall()
    return render_template("dashboard.html", posts=posts)


@app.route("/post/new", methods=["GET", "POST"])
"""creates a new travel post owned by session[username]."""
def new_post():
    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        region = request.form["region"]
        content = request.form["content"]
        with get_db() as conn:
            conn.execute(
                "INSERT INTO posts (author, title, region, content) VALUES (?, ?, ?, ?)",
                (session["username"], title, region, content),
            )
            conn.commit()
        return redirect(url_for("dashboard"))

    return render_template("new_post.html", regions=REGIONS)


@app.route("/post/edit/<int:post_id>", methods=["GET", "POST"])
"""updates an existing post if it belongs to the logged in user."""
def edit_post(post_id):
    if "username" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        if request.method == "POST":
            title = request.form["title"]
            region = request.form["region"]
            content = request.form["content"]
            conn.execute(
                "UPDATE posts SET title = ?, region = ?, content = ? WHERE id = ? AND author = ?",
                (title, region, content, post_id, session["username"]),
            )
            conn.commit()
            return redirect(url_for("dashboard"))

        post = conn.execute(
            "SELECT * FROM posts WHERE id = ? AND author = ?",
            (post_id, session["username"]),
        ).fetchone()

    if not post:
        return "Post not found", 404

    return render_template("edit_post.html", post=post, regions=REGIONS)


@app.route("/post/delete/<int:post_id>")
"""deletes a post owned by a logged in user"""
def delete_post(post_id):
    if "username" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        conn.execute(
            "DELETE FROM posts WHERE id = ? AND author = ?",
            (post_id, session["username"]),
        )
        conn.commit()
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
