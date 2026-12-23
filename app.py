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
    :root {
      color-scheme: light;
      --ink: #1d2b3a;
      --muted: #64748b;
      --accent: #2867c7;
      --accent-dark: #1d4f9a;
      --teal: #087f8c;
      --teal-dark: #06636d;
      --violet: #7251a3;
      --violet-dark: #593d83;
      --coral: #c65d3b;
      --coral-dark: #a4482c;
      --line: #e4eaf2;
      --surface: #fff;
    }
    * { box-sizing: border-box; }
    body {
      min-height: 100vh;
      margin: 0;
      color: var(--ink);
      background:
        radial-gradient(ellipse at 12% 10%, #e4efff 0, transparent 34rem),
        #f4f7fb;
      font-family: Inter, "Segoe UI", Arial, sans-serif;
      line-height: 1.5;
    }
    header {
      position: relative;
      overflow: hidden;
      padding: clamp(26px, 5vw, 48px) max(5%, calc((100% - 1100px)/2));
      color: white;
      background: linear-gradient(120deg, #173b68, #2867a8 62%, #4386b5);
      box-shadow: 0 12px 32px #173b6826;
      isolation: isolate;
    }
    header::after {
      position: absolute;
      z-index: -1;
      top: -110px;
      right: max(6%, calc((100% - 1100px)/2));
      width: 260px;
      height: 260px;
      border: 1px solid #ffffff36;
      border-radius: 50%;
      box-shadow: 0 0 0 26px #ffffff0d, 0 0 0 54px #ffffff0a;
      content: "";
    }
    h1 { margin: 0; font-size: clamp(1.8rem, 4vw, 2.6rem); letter-spacing: -.04em; }
    header p { margin: 6px 0 0; color: #dcecff; }
    main { width: min(1100px, 100%); margin: 30px auto; padding: 0 20px; }
    h2 { margin: 0 0 18px; font-size: 1.2rem; letter-spacing: -.02em; }
    h2::before {
      display: inline-block;
      width: 5px;
      height: 1.05em;
      margin: 0 10px -2px 0;
      border-radius: 5px;
      background: var(--panel-accent, var(--accent));
      content: "";
    }
    .panel {
      margin-bottom: 22px;
      padding: clamp(18px, 3vw, 26px);
      border: 1px solid #e8edf4;
      border-radius: 16px;
      background: var(--surface);
      box-shadow: 0 8px 26px #1e3a5f0d;
    }
    .panel--add { --panel-accent: var(--coral); }
    .panel--search { --panel-accent: var(--teal); }
    .panel--collection { --panel-accent: var(--violet); }
    form.inline { display: flex; flex-wrap: wrap; align-items: end; gap: 12px; }
    form.inline > div { flex: 1 1 200px; }
    label { display: block; margin-bottom: 6px; color: #52647a; font-size: .82rem; font-weight: 650; }
    input {
      width: 100%;
      min-width: 0;
      padding: 11px 13px;
      border: 1px solid #ced8e5;
      border-radius: 9px;
      background: #fbfdff;
      color: var(--ink);
      font: inherit;
      transition: border-color .18s ease, box-shadow .18s ease, background .18s ease;
    }
    input:focus { outline: none; border-color: var(--accent); background: white; box-shadow: 0 0 0 3px #2867c71c; }
    button, .button {
      display: inline-flex;
      min-height: 42px;
      align-items: center;
      justify-content: center;
      padding: 10px 16px;
      border: 0;
      border-radius: 9px;
      background: var(--accent);
      color: white;
      cursor: pointer;
      font: inherit;
      font-weight: 650;
      text-align: center;
      text-decoration: none;
      transition: background .18s ease, box-shadow .18s ease, transform .18s ease;
    }
    button:hover, .button:hover { transform: translateY(-1px); background: var(--accent-dark); box-shadow: 0 5px 12px #1d4f9a2b; }
    button:focus-visible, .button:focus-visible { outline: 3px solid #78a8f3; outline-offset: 2px; }
    .add-button { background: var(--coral); }
    .add-button:hover { background: var(--coral-dark); }
    .filter-button { background: var(--teal); }
    .filter-button:hover { background: var(--teal-dark); }
    .reset-button { background: var(--violet); }
    .reset-button:hover { background: var(--violet-dark); }
    .return { background: #21845a; } .return:hover { background: #176b47; }
    .danger { background: #b42318; } .danger:hover { background: #8f1b13; }
    .table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 11px; }
    table { width: 100%; min-width: 580px; border-collapse: collapse; }
    th, td { padding: 13px 15px; border-bottom: 1px solid var(--line); text-align: left; }
    th { background: #f7f9fc; color: #52647a; font-size: .78rem; font-weight: 700; letter-spacing: .045em; text-transform: uppercase; }
    tbody tr:last-child td { border-bottom: 0; }
    tbody tr { transition: background .15s ease; }
    tbody tr:hover { background: #f8fbff; }
    td form { margin: 0; }
    td button { min-height: 36px; padding: 7px 13px; font-size: .9rem; }
    .status { display: inline-flex; align-items: center; gap: 7px; font-size: .88rem; font-weight: 700; }
    .status::before { width: 8px; height: 8px; border-radius: 50%; background: currentColor; content: ""; }
    .available { color: #18764d; } .issued { color: #b42318; }
    .flash { margin-bottom: 16px; padding: 12px 15px; border: 1px solid #bfdbfe; border-left: 4px solid var(--accent); border-radius: 9px; background: #eff6ff; color: #234976; }
    .muted { color: var(--muted); }
    section .muted { margin: 14px 0 0; font-size: .9rem; }
    @media (max-width: 600px) {
      header { padding: 28px 20px; }
      header::after { right: -100px; }
      main { margin: 20px auto; padding: 0 14px; }
      .panel { margin-bottom: 16px; border-radius: 13px; }
      form.inline > div { flex-basis: 100%; }
      form.inline > button, form.inline > .button { flex: 1 1 auto; }
      th, td { padding: 10px 12px; }
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { scroll-behavior: auto !important; transition-duration: .01ms !important; }
    }
  </style>
</head>
<body>
<header><h1>Library Book Tracker</h1><p>Manage books, issues and returns</p></header>
<main>
  {% with messages = get_flashed_messages() %}
    {% for message in messages %}<div class="flash">{{ message }}</div>{% endfor %}
  {% endwith %}

  <section class="panel panel--add">
    <h2>Add a book</h2>
    <form class="inline" method="post" action="{{ url_for('add_book') }}">
      <div><label for="title">Book title</label><input id="title" name="title" maxlength="150" required></div>
      <div><label for="author">Author</label><input id="author" name="author" maxlength="120"></div>
    <button class="add-button" type="submit">Add book</button>
    </form>
  </section>

  <section class="panel panel--search">
    <h2>Find books</h2>
    <form class="inline" method="get" action="{{ url_for('index') }}">
      <div><label for="q">Search by title</label><input id="q" name="q" value="{{ query }}" placeholder="Enter a title"></div>
      <button type="submit">Search</button>
    <a class="button filter-button" href="{{ url_for('index', available='1') }}">Available books</a>
    <a class="button reset-button" href="{{ url_for('index') }}">Show all</a>
    </form>
    <p class="muted">{{ books|length }} book(s) shown</p>
  </section>

  <section class="panel panel--collection">
    <h2>Book collection</h2>
    {% if books %}
    <div class="table-wrap">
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
    </div>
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
