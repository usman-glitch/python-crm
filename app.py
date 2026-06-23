from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
DB = "crm.db"

# --- db setup ---
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            company TEXT,
            status TEXT DEFAULT 'lead',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            note TEXT,
            created_at TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        );
    """)
    conn.commit()
    conn.close()

# --- routes ---

@app.route("/")
def index():
    conn = get_db()
    search = request.args.get("search", "")
    status_filter = request.args.get("status", "")
    query = "SELECT * FROM customers WHERE 1=1"
    params = []
    if search:
        query += " AND (name LIKE ? OR email LIKE ? OR company LIKE ?)"
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]
    if status_filter:
        query += " AND status = ?"
        params.append(status_filter)
    query += " ORDER BY created_at DESC"
    customers = conn.execute(query, params).fetchall()
    # counts for dashboard
    counts = {}
    for s in ["lead", "active", "inactive"]:
        counts[s] = conn.execute("SELECT COUNT(*) FROM customers WHERE status=?", (s,)).fetchone()[0]
    conn.close()
    return render_template("index.html", customers=customers, counts=counts,
                           search=search, status_filter=status_filter)

@app.route("/add", methods=["GET", "POST"])
def add_customer():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            "INSERT INTO customers (name, email, phone, company, status, created_at) VALUES (?,?,?,?,?,?)",
            (request.form["name"], request.form["email"], request.form["phone"],
             request.form["company"], request.form["status"], datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conn.commit()
        conn.close()
        return redirect(url_for("index"))
    return render_template("add.html")

@app.route("/customer/<int:cid>")
def view_customer(cid):
    conn = get_db()
    customer = conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
    notes = conn.execute("SELECT * FROM notes WHERE customer_id=? ORDER BY created_at DESC", (cid,)).fetchall()
    conn.close()
    if not customer:
        return redirect(url_for("index"))
    return render_template("customer.html", customer=customer, notes=notes)

@app.route("/customer/<int:cid>/edit", methods=["GET", "POST"])
def edit_customer(cid):
    conn = get_db()
    customer = conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
    if request.method == "POST":
        conn.execute(
            "UPDATE customers SET name=?, email=?, phone=?, company=?, status=? WHERE id=?",
            (request.form["name"], request.form["email"], request.form["phone"],
             request.form["company"], request.form["status"], cid)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("view_customer", cid=cid))
    conn.close()
    return render_template("edit.html", customer=customer)

@app.route("/customer/<int:cid>/delete")
def delete_customer(cid):
    conn = get_db()
    conn.execute("DELETE FROM notes WHERE customer_id=?", (cid,))
    conn.execute("DELETE FROM customers WHERE id=?", (cid,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

@app.route("/customer/<int:cid>/note", methods=["POST"])
def add_note(cid):
    note = request.form.get("note", "").strip()
    if note:
        conn = get_db()
        conn.execute("INSERT INTO notes (customer_id, note, created_at) VALUES (?,?,?)",
                     (cid, note, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        conn.close()
    return redirect(url_for("view_customer", cid=cid))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
