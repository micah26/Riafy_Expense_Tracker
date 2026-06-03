import sqlite3
import os
from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

app = Flask(__name__)
app.secret_key = "expense-tracker-secret-2024"

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")

CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Other"]


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                title     TEXT    NOT NULL,
                amount    REAL    NOT NULL,
                category  TEXT    NOT NULL,
                date      TEXT    NOT NULL,
                note      TEXT    DEFAULT '',
                is_future INTEGER DEFAULT 0
            )
        """)
        # Add is_future column if it doesn't exist (migration for existing DBs)
        try:
            conn.execute("ALTER TABLE expenses ADD COLUMN is_future INTEGER DEFAULT 0")
        except Exception:
            pass
        conn.commit()


# ---------------------------------------------------------------------------
# Validation helper
# ---------------------------------------------------------------------------

def validate_expense(title, amount_str, category, date_str, is_future=False):
    """Returns (error_message_or_None, cleaned_amount)."""
    if not title or not title.strip():
        return "Title is required.", None

    title_stripped = title.strip()

    if len(title_stripped) > 200:
        return "Title must be 200 characters or fewer.", None

    # Must be at least 3 words
    words = title_stripped.split()
    if len(words) < 3:
        return "Title must be at least 3 words. Please be more descriptive.", None

    # Must contain at least one non-numeric word
    non_numeric_words = [w for w in words if not w.replace('.', '').replace(',', '').replace('-', '').isdigit()]
    if len(non_numeric_words) == 0:
        return "Title must include at least some text, not just numbers.", None

    if not amount_str or not amount_str.strip():
        return "Amount is required.", None
    try:
        amount = float(amount_str)
    except ValueError:
        return "Amount must be a valid number.", None
    if amount <= 0:
        return "Amount must be greater than zero.", None
    if amount > 10_000_000:
        return "Amount seems unrealistically large. Please double-check.", None
    if category not in CATEGORIES:
        return f"Category must be one of: {', '.join(CATEGORIES)}.", None
    if not date_str:
        return "Date is required.", None
    try:
        expense_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return "Date is not valid.", None

    today = date.today()

    if is_future:
        # Future expense: date must be in next month or later
        # Next month start
        if today.month == 12:
            next_month_start = date(today.year + 1, 1, 1)
        else:
            next_month_start = date(today.year, today.month + 1, 1)
        if expense_date < next_month_start:
            return "Future expenses must be dated from next month or later.", None
    else:
        # Regular expense: date must be within current month (not future)
        current_month_start = date(today.year, today.month, 1)
        if expense_date < current_month_start:
            return "Regular expenses can only be dated within the current month.", None
        if expense_date > today:
            return "Regular expenses cannot be dated in the future. Use 'Future Expense' for upcoming expenses.", None

    return None, amount


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    conn = get_db()
    today = date.today()

    # ---- Month selection ----
    selected_year = request.args.get("year", str(today.year))
    selected_month = request.args.get("month", str(today.month))
    try:
        selected_year = int(selected_year)
        selected_month = int(selected_month)
    except ValueError:
        selected_year = today.year
        selected_month = today.month

    # ---- Filters from query params ----
    filter_category = request.args.get("category", "").strip()
    filter_date_from = request.args.get("date_from", "").strip()
    filter_date_to = request.args.get("date_to", "").strip()
    filter_title = request.args.get("title", "").strip()
    include_future = request.args.get("include_future", "0").strip() == "1"

    # Date range sanity check
    date_range_error = None
    if filter_date_from and filter_date_to:
        if filter_date_from > filter_date_to:
            date_range_error = "\"From\" date cannot be after \"To\" date."
            filter_date_from = ""
            filter_date_to = ""

    # ---- Build query for the selected month ----
    # Build month bounds
    import calendar
    last_day = calendar.monthrange(selected_year, selected_month)[1]
    month_start_str = f"{selected_year:04d}-{selected_month:02d}-01"
    month_end_str = f"{selected_year:04d}-{selected_month:02d}-{last_day:02d}"

    query = "SELECT * FROM expenses WHERE 1=1"
    params = []

    # By default, show selected month's expenses
    if not (filter_date_from or filter_date_to):
        query += " AND date >= ? AND date <= ?"
        params.extend([month_start_str, month_end_str])
    else:
        if filter_date_from:
            query += " AND date >= ?"
            params.append(filter_date_from)
        if filter_date_to:
            query += " AND date <= ?"
            params.append(filter_date_to)

    if not include_future:
        query += " AND (is_future = 0 OR is_future IS NULL)"

    if filter_category and filter_category in CATEGORIES:
        query += " AND category = ?"
        params.append(filter_category)

    if filter_title:
        query += " AND LOWER(title) LIKE ?"
        params.append(f"%{filter_title.lower()}%")

    query += " ORDER BY date DESC, id DESC"
    expenses = conn.execute(query, params).fetchall()

    # ---- Monthly summary for selected month ----
    summary_expenses = conn.execute(
        "SELECT category, amount, is_future FROM expenses WHERE date >= ? AND date <= ?",
        (month_start_str, month_end_str)
    ).fetchall()

    month_total = sum(row["amount"] for row in summary_expenses if not row["is_future"])
    future_total = sum(row["amount"] for row in summary_expenses if row["is_future"])

    category_totals = {cat: 0.0 for cat in CATEGORIES}
    for row in summary_expenses:
        if not row["is_future"]:
            category_totals[row["category"]] += row["amount"]

    # ---- Build month list for dropdown (last 24 months + next 12) ----
    month_options = []
    for delta in range(-23, 13):
        m = today.month + delta
        y = today.year + (m - 1) // 12
        m = ((m - 1) % 12) + 1
        month_options.append({
            "year": y,
            "month": m,
            "label": date(y, m, 1).strftime("%B %Y"),
            "is_current": (y == today.year and m == today.month),
            "is_selected": (y == selected_year and m == selected_month),
        })

    conn.close()

    filters_active = any([filter_category, filter_date_from, filter_date_to, filter_title, include_future])
    selected_month_label = date(selected_year, selected_month, 1).strftime("%B %Y")

    return render_template(
        "index.html",
        expenses=expenses,
        categories=CATEGORIES,
        filter_category=filter_category,
        filter_date_from=filter_date_from,
        filter_date_to=filter_date_to,
        filter_title=filter_title,
        include_future=include_future,
        date_range_error=date_range_error,
        filters_active=filters_active,
        month_total=month_total,
        future_total=future_total,
        category_totals=category_totals,
        current_month=today.strftime("%B %Y"),
        selected_month_label=selected_month_label,
        selected_year=selected_year,
        selected_month=selected_month,
        month_options=month_options,
        today=today.isoformat(),
    )


@app.route("/add", methods=["POST"])
def add_expense():
    title = request.form.get("title", "").strip()
    amount_str = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()
    date_str = request.form.get("date", "").strip()
    note = request.form.get("note", "").strip()
    is_future = request.form.get("is_future", "0") == "1"

    error, amount = validate_expense(title, amount_str, category, date_str, is_future)
    if error:
        flash(error, "error")
        return redirect(url_for("index"))

    with get_db() as conn:
        conn.execute(
            "INSERT INTO expenses (title, amount, category, date, note, is_future) VALUES (?, ?, ?, ?, ?, ?)",
            (title, amount, category, date_str, note, 1 if is_future else 0)
        )
        conn.commit()

    label = "Future expense" if is_future else "Expense"
    flash(f"{label} \"{title}\" added successfully.", "success")
    return redirect(url_for("index"))


@app.route("/edit/<int:expense_id>", methods=["GET", "POST"])
def edit_expense(expense_id):
    conn = get_db()
    expense = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()

    if expense is None:
        flash("Expense not found.", "error")
        conn.close()
        return redirect(url_for("index"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        amount_str = request.form.get("amount", "").strip()
        category = request.form.get("category", "").strip()
        date_str = request.form.get("date", "").strip()
        note = request.form.get("note", "").strip()
        is_future = bool(expense["is_future"])

        error, amount = validate_expense(title, amount_str, category, date_str, is_future)
        if error:
            flash(error, "error")
            conn.close()
            return redirect(url_for("index"))

        conn.execute(
            "UPDATE expenses SET title=?, amount=?, category=?, date=?, note=? WHERE id=?",
            (title, amount, category, date_str, note, expense_id)
        )
        conn.commit()
        conn.close()
        flash(f"Expense \"{title}\" updated.", "success")
        return redirect(url_for("index"))

    conn.close()
    return redirect(url_for("index", edit_id=expense_id))


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete_expense(expense_id):
    conn = get_db()
    expense = conn.execute("SELECT title FROM expenses WHERE id = ?", (expense_id,)).fetchone()

    if expense is None:
        flash("Expense not found.", "error")
    else:
        conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        conn.commit()
        flash(f"Expense \"{expense['title']}\" deleted.", "success")

    conn.close()
    return redirect(url_for("index"))


@app.route("/api/expense/<int:expense_id>")
def get_expense_json(expense_id):
    conn = get_db()
    expense = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    conn.close()

    if expense is None:
        return jsonify({"error": "Not found"}), 404

    return jsonify(dict(expense))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    init_db()
    print("\n  Expense Tracker running at http://127.0.0.1:5000\n")
    app.run(debug=True)