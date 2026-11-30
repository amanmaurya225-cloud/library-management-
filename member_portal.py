from datetime import date
from functools import wraps

import MySQLdb
from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash)
from werkzeug.security import check_password_hash

import config

FINE_PER_DAY = 5  # must match the calculate_fine trigger

app = Flask(__name__, template_folder="member_templates")
app.secret_key = config.SECRET_KEY
# Separate cookie name so staff and member logins don't clash.
# Browser cookies are shared between ports on the same host.
app.config["SESSION_COOKIE_NAME"] = "member_session"


def get_db():
    return MySQLdb.connect(
        host=config.DB_HOST,
        user=config.DB_USER,
        passwd=config.DB_PASSWORD,
        db=config.DB_NAME,
    )


def query(sql, params=(), one=False):
    conn = get_db()
    try:
        cur = conn.cursor(MySQLdb.cursors.DictCursor)
        cur.execute(sql, params)
        return cur.fetchone() if one else cur.fetchall()
    finally:
        conn.close()


def member_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "member_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def load_loans(member_id):
    """Loans for ONE member, with state and amount due worked out."""
    rows = query(
        """
        SELECT ir.issue_id, b.title, b.author,
               ir.issue_date, ir.due_date, ir.return_date,
               ir.fine, ir.fine_status
        FROM issue_records ir
        JOIN books b ON b.book_id = ir.book_id
        WHERE ir.member_id = %s
        ORDER BY ir.issue_date DESC, ir.issue_id DESC
        """,
        (member_id,),
    )
    today = date.today()
    for r in rows:
        if r["return_date"] is not None:
            r["state"] = "Returned"
            # Fine was stored by the trigger when the book came back
            r["amount_due"] = r["fine"] if r["fine_status"] == "Unpaid" else 0
        else:
            late_days = (today - r["due_date"]).days
            if late_days > 0:
                r["state"] = "Overdue"
                # Still accruing, so calculated here rather than stored
                r["amount_due"] = late_days * FINE_PER_DAY
            else:
                r["state"] = "Issued"
                r["amount_due"] = 0
    return rows


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        member = query(
            "SELECT member_id, name, password FROM members WHERE email = %s",
            (email,), one=True)
        if (member and member["password"]
                and check_password_hash(member["password"], password)):
            session.clear()
            session["member_id"] = member["member_id"]
            session["member_name"] = member["name"]
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@member_required
def dashboard():
    loans = load_loans(session["member_id"])
    active = [l for l in loans if l["return_date"] is None]
    overdue = [l for l in active if l["state"] == "Overdue"]
    available = query(
        "SELECT COUNT(*) AS n FROM books WHERE available_copies > 0",
        one=True)
    return render_template(
        "dashboard.html",
        member_name=session["member_name"],
        active_loans=active,
        active_count=len(active),
        overdue_count=len(overdue),
        returned_count=len(loans) - len(active),
        total_due=sum(l["amount_due"] for l in loans),
        available_count=available["n"],
    )


@app.route("/my-books")
@member_required
def my_books():
    loans = load_loans(session["member_id"])
    return render_template(
        "my_books.html",
        active_loans=[l for l in loans if l["return_date"] is None],
        past_loans=[l for l in loans if l["return_date"] is not None],
    )


@app.route("/books")
@member_required
def books():
    search = request.args.get("q", "").strip()
    sql = """SELECT title, author, genre, isbn, available_copies, total_copies
             FROM books
             WHERE available_copies > 0"""
    params = ()
    if search:
        sql += " AND (title LIKE %s OR author LIKE %s OR genre LIKE %s)"
        like = f"%{search}%"
        params = (like, like, like)
    sql += " ORDER BY title"
    return render_template("books.html",
                           books=query(sql, params), search=search)


if __name__ == "__main__":
    app.run(port=5001, debug=True)