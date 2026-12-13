from contextlib import contextmanager
import json
import sqlite3

from flask import Flask, Response, render_template, request, redirect, url_for

app = Flask(__name__)
DB_NAME = "contacts.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT
            )
            """
        )


@app.route("/")
def index():
    sort = request.args.get("sort", "asc")
    order = "DESC" if sort == "desc" else "ASC"
    edit_id = request.args.get("edit")
    statuses = {
        "import_success": ("Імпорт завершено. Контакти додано.", "success"),
        "missing_file": ("Виберіть JSON-файл для імпорту.", "error"),
        "invalid_json": ("Файл містить некоректний JSON.", "error"),
        "invalid_format": (
            "JSON має бути списком контактів із непорожніми name і phone.",
            "error",
        ),
    }

    with get_db() as conn:
        contacts = conn.execute(
            f"SELECT * FROM contacts ORDER BY name COLLATE NOCASE {order}"
        ).fetchall()
        edit_contact = None
        if edit_id:
            edit_contact = conn.execute(
                "SELECT * FROM contacts WHERE id = ?", (edit_id,)
            ).fetchone()

    return render_template(
        "index.html",
        contacts=contacts,
        edit_contact=edit_contact,
        sort=sort,
        notice=statuses.get(request.args.get("status")),
    )


@app.route("/add", methods=["POST"])
def add():
    name = request.form["name"].strip()
    phone = request.form["phone"].strip()
    email = request.form.get("email", "").strip()

    if name and phone:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO contacts (name, phone, email) VALUES (?, ?, ?)",
                (name, phone, email),
            )
    return redirect(url_for("index"))


@app.route("/import", methods=["POST"])
def import_contacts():
    upload = request.files.get("json_file")
    if upload is None or not upload.filename:
        return redirect(url_for("index", status="missing_file"))

    try:
        data = json.load(upload.stream)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return redirect(url_for("index", status="invalid_json"))

    if not isinstance(data, list):
        return redirect(url_for("index", status="invalid_format"))

    contacts_to_import = []
    for contact in data:
        if not isinstance(contact, dict):
            return redirect(url_for("index", status="invalid_format"))
        name = contact.get("name")
        phone = contact.get("phone")
        email = contact.get("email", "")
        if (
            not isinstance(name, str)
            or not name.strip()
            or not isinstance(phone, str)
            or not phone.strip()
            or (email is not None and not isinstance(email, str))
        ):
            return redirect(url_for("index", status="invalid_format"))
        contacts_to_import.append(
            (name.strip(), phone.strip(), (email or "").strip())
        )

    with get_db() as conn:
        conn.executemany(
            "INSERT INTO contacts (name, phone, email) VALUES (?, ?, ?)",
            contacts_to_import,
        )
    return redirect(url_for("index", status="import_success"))


@app.route("/export")
def export_contacts():
    with get_db() as conn:
        contacts = conn.execute(
            "SELECT name, phone, email FROM contacts ORDER BY name COLLATE NOCASE"
        ).fetchall()

    payload = json.dumps(
        [dict(contact) for contact in contacts],
        ensure_ascii=False,
        indent=2,
    )
    return Response(
        payload,
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=contacts.json"},
    )


#TODO: Validate the input data for the update and delete routes to ensure that the contact_id exists in the database before performing the operations. Additionally, consider adding error handling to manage cases where the database connection fails or the SQL queries do not execute as expected.
#TODO: Error handling for the add route to manage cases where the database connection fails or the SQL query does not execute as expected. Consider returning an appropriate error message to the user in such cases.

@app.route("/update/<int:contact_id>", methods=["POST"])
def update(contact_id):
    name = request.form["name"].strip()
    phone = request.form["phone"].strip()
    email = request.form.get("email", "").strip()

    if name and phone:
        with get_db() as conn:
            conn.execute(
                "UPDATE contacts SET name = ?, phone = ?, email = ? WHERE id = ?",
                (name, phone, email, contact_id),
            )
    return redirect(url_for("index"))


@app.route("/delete/<int:contact_id>", methods=["POST"])
def delete(contact_id):
    with get_db() as conn:
        conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)