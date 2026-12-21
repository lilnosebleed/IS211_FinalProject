import sqlite3
from flask import Flask, request, redirect, url_for, session, render_template_string

app = Flask(__name__)
app.secret_key = "dev-secret-key"
DB = "silkroad_blog.db"


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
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


HOME_HTML = """
<!doctype html>
<html>
<head><title>Silk Road Journeys Blog</title></head>
<body style="font-family: Arial, sans-serif; max-width: 750px; margin: 30px auto;">
  <h1>Silk Road Journeys - Travel Blog</h1>

  {% if session.get('username') %}
    <p>Logged in as <strong>{{ session['username'] }}</strong> |
       <a href="{{ url_for('new_post') }}">Write Post</a> |
       <a href="{{ url_for('logout') }}">Logout</a></p>
  {% else %}
    <p><a href="{{ url_for('login') }}">Contributor Login</a></p>
  {% endif %}

  <form method="get" action="{{ url_for('home') }}">
    <label>Filter by region:</label>
    <select name="region">
      <option value="">All</option>
      {% for r in regions %}
        <option value="{{ r }}" {% if r == selected_region %}selected{% endif %}>{{ r }}</option>
      {% endfor %}
    </select>
    <button type="submit">Filter</button>
  </form>
  <hr>

  {% for post in posts %}
    <div style="margin-bottom: 24px; padding: 12px; border: 1px solid #ccc;">
      <h2>{{ post['title'] }}</h2>
      <p><small>{{ post['region'] }} | By {{ post['author'] }} | {{ post['created_at'] }}</small></p>
      <p>{{ post['content'] }}</p>
      {% if session.get('username') == post['author'] %}
        <a href="{{ url_for('delete_post', post_id=post['id']) }}">Delete</a>
      {% endif %}
    </div>
  {% else %}
    <p>No blog posts yet.</p>
  {% endfor %}
</body>
</html>
"""

LOGIN_HTML = """
<!doctype html>
<html>
<head><title>Login</title></head>
<body style="font-family: Arial, sans-serif; max-width: 400px; margin: 40px auto;">
  <h2>Contributor Login</h2>
  {% if error %}<p style="color: red;">{{ error }}</p>{% endif %}
  <form method="post">
    <p>Username:<br><input type="text" name="username" required></p>
    <p>Password:<br><input type="password" name="password" required></p>
    <button type="submit">Login</button>
  </form>
  <p><a href="{{ url_for('home') }}">Back to Blog</a></p>
</body>
</html>
"""

NEW_POST_HTML = """
<!doctype html>
<html>
<head><title>New Post</title></head>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 40px auto;">
  <h2>Write a New Travel Post</h2>
  <form method="post">
    <p>Title:<br><input type="text" name="title" style="width: 100%;" required></p>
    <p>Region:<br>
      <select name="region">
        {% for r in regions %}
          <option value="{{ r }}">{{ r }}</option>
        {% endfor %}
      </select>
    </p>
    <p>Story:<br><textarea name="content" rows="6" style="width: 100%;" required></textarea></p>
    <button type="submit">Publish</button>
  </form>
  <p><a href="{{ url_for('home') }}">Back to Blog</a></p>
</body>
</html>
"""

REGIONS = ["Samarkand", "Bukhara", "Khorezm", "Tashkent", "Ferghana"]


@app.route("/")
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
    return render_template_string(
        HOME_HTML,
        posts=posts,
        regions=REGIONS,
        selected_region=selected_region,
    )


@app.route("/login", methods=["GET", "POST"])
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
            return redirect(url_for("home"))
        error = "Invalid username or password."
    return render_template_string(LOGIN_HTML, error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/post/new", methods=["GET", "POST"])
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
        return redirect(url_for("home"))

    return render_template_string(NEW_POST_HTML, regions=REGIONS)


@app.route("/post/delete/<int:post_id>")
def delete_post(post_id):
    if "username" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        conn.execute(
            "DELETE FROM posts WHERE id = ? AND author = ?",
            (post_id, session["username"]),
        )
    return redirect(url_for("home"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)