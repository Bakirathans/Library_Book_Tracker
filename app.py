from flask import Flask, render_template_string, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

# Store the database outside the source code directory when running in Docker.
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
DATABASE = DATA_DIR / "library.db"

PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Library Book Tracker</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: Arial, sans-serif; margin: 0; background: #f4f6f9; color: #202938; }
    header { background: #243b53; color: white; padding: 22px max(5%, calc((100% - 1100px)/2)); }
    main { max-width: 1100px; margin: 28px auto; padding: 0 18px; }
    h1 { margin: 0; } h2 { margin-top: 0; }
    .panel { background: white; padding: 22px; border-radius: 10px; margin-bottom: 22px; box-shadow: 0 2px 8px #0000000c; }
    form.inline { display: flex; flex-wrap: wrap; gap: 10px; align-items: end; }
    label { display: block; font-size: 13px; margin-bottom: 5px; color: #52606d; }
    input { padding: 10px; border: 1px solid #cbd2d9; border-radius: 6px; min-width: 180px; }
    button, .button { border: 0; border-radius: 6px; padding: 10px 14px; background: #1769aa; color: white; cursor: pointer; text-decoration: none; }
    button:hover, .button:hover { background: #0f5285; }
    .return { background: #238636; } .return:hover { background: #196c2e; }
    .danger { background: #b42318; } .danger:hover { background: #8f1b13; }
    table { width: 100%; border-collapse: collapse; }
    th, td { text-align: left; padding: 12px 9px; border-bottom: 1px solid #e4e7eb; }
    th { color: #52606d; font-size: 13px; }
    .status { font-weight: bold; } .available { color: #238636; } .issued { color: #b42318; }
    .flash { padding: 11px; background: #e8f3ff; border-radius: 6px; margin-bottom: 15px; }
    .muted { color: #627d98; } .actions { display: flex; gap: 7px; }
    @media (max-width: 650px) { table { font-size: 13px; } th, td { padding: 8px 4px; } input { min-width: 130px; } }
  </style>
</head>
<body>
<header><h1>Library Book Tracker</h1><p style="margin-bottom:0">Manage books, issues and returns</p></header>
<main>
  {% with messages = get_flashed_messages() %}
    {% for message in messages %}<div class="flash">{{ message }}</div>{% endfor %}
  {% endwith %}

  <section class="panel">
    <h2>Add a book</h2>
    <form class="inline" method="post" action="{{ url_for('add_book') }}">
      <div><label for="title">Book title</label><input id="title" name="title" maxlength="150" required></div>
      <div><label for="author">Author</label><input id="author" name="author" maxlength="120"></div>
      <button type="submit">Add book</button>
    </form>
  </section>

  <section class="panel">
    <h2>Find books</h2>
    <form class="inline" method="get" action="{{ url_for('index') }}">
      <div><label for="q">Search by title</label><input id="q" name="q" value="{{ query }}" placeholder="Enter a title"></div>
      <button type="submit">Search</button>
      <a class="button" href="{{ url_for('index', available='1') }}">Available books</a>
      <a class="button" href="{{ url_for('index') }}">Show all</a>
    </form>
    <p class="muted">{{ books|length }} book(s) shown</p>
  </section>

  <section class="panel">
    <h2>Book collection</h2>
    {% if books %}
    <table>
      <thead><tr><th>Title</th><th>Author</th><th>Status</th><th>Action</th></tr></thead>
      <tbody>
      {% for book in books %}
        <tr>
          <td>{{ book['title'] }}</td>
          <td>{{ book['author'] or '—' }}</td>
          <td class="status {{ 'available' if book['status'] == 'Available' else 'issued' }}">{{ book['status'] }}</td>
          <td>
            {% if book['status'] == 'Available' %}
              <form method="post" action="{{ url_for('issue_book', book_id=book['id']) }}"><button type="submit">Issue</button></form>
            {% else %}
              <form method="post" action="{{ url_for('return_book', book_id=book['id']) }}"><button class="return" type="submit">Return</button></form>
            {% endif %}
          </td>
        </tr>
      {% endfor %}
      </tbody>
    </table>
    {% else %}
      <p class="muted">No books found. Add a book or change your search.</p>
    {% endif %}
  </section>
</main>
</body>
</html>
"""

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT,
                status TEXT NOT NULL DEFAULT 'Available'
                    CHECK(status IN ('Available', 'Issued'))
            )
        """)

@app.route("/")
def index():
    query = request.args.get("q", "").strip()
    available_only = request.args.get("available") == "1"

    sql = "SELECT * FROM books WHERE 1=1"
    parameters = []
    if query:
        sql += " AND title LIKE ?"
        parameters.append(f"%{query}%")
    if available_only:
        sql += " AND status = 'Available'"
    sql += " ORDER BY title COLLATE NOCASE"

    with get_db() as db:
        books = db.execute(sql, parameters).fetchall()

    return render_template_string(PAGE, books=books, query=query)

@app.route("/add", methods=["POST"])
def add_book():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    if not title:
        flash("Book title is required.")
        return redirect(url_for("index"))

    with get_db() as db:
        db.execute("INSERT INTO books (title, author) VALUES (?, ?)", (title, author))
    flash(f'"{title}" was added.')
    return redirect(url_for("index"))

@app.route("/issue/<int:book_id>", methods=["POST"])
def issue_book(book_id):
    with get_db() as db:
        cursor = db.execute(
            "UPDATE books SET status = 'Issued' WHERE id = ? AND status = 'Available'",
            (book_id,)
        )
    flash("Book issued." if cursor.rowcount else "Book was not available.")
    return redirect(url_for("index"))

@app.route("/return/<int:book_id>", methods=["POST"])
def return_book(book_id):
    with get_db() as db:
        cursor = db.execute(
            "UPDATE books SET status = 'Available' WHERE id = ? AND status = 'Issued'",
            (book_id,)
        )
    flash("Book returned." if cursor.rowcount else "Book was not marked as issued.")
    return redirect(url_for("index"))

initialize_database()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
