# Expense Tracker

A personal expense tracker web application built with Flask and SQLite for managing day-to-day spending, planning upcoming expenses, and reviewing monthly financial activity through a clean and focused interface.

---

## How to Run

**Requirements:** Python 3.8+

```bash
# 1. Navigate to the project directory
cd expense-tracker

# 2. Install dependency
pip install flask

# 3. Start the application
python app.py

# 4. Open in browser
http://127.0.0.1:5000
```

The SQLite database (`expenses.db`) is automatically created on first run. No additional setup is required.

---

## Stack Choices and Tradeoffs

| Choice                            | Why                                                                                                   |
| --------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Flask                             | Lightweight, easy to understand, and sufficient for the project scope without unnecessary complexity. |
| SQLite                            | File-based database with zero configuration. Ideal for a personal expense tracker running locally.    |
| sqlite3 (Python Standard Library) | Avoids ORM overhead and keeps database interactions simple and transparent.                           |
| Vanilla HTML, CSS, and JavaScript | No build tools, package managers, or frontend frameworks required.                                    |
| Single Template Architecture      | Easier to maintain and review for a project of this size.                                             |
| JSON API Endpoints                | Used for modal-based interactions and smoother user experience without full page reloads.             |

---

## Features

### Expense Management

* Add regular expenses with:

  * Title
  * Amount
  * Category
  * Date
  * Optional note

* Edit existing expenses through a pre-populated modal.

* Delete expenses with confirmation protection.

* View expense details in a dedicated read-only view mode.

* All expenses are stored locally using SQLite.

---

### Future Expense Planning

The application supports both completed expenses and planned future expenses.

#### Regular Expenses

* Intended for expenses that have already occurred.
* Date selection is restricted to the current month.
* Users cannot select future dates.
* Maximum selectable date is always today.

#### Future Expenses

* Managed separately from regular expenses.
* Intended for planned upcoming spending.
* Date selection starts from the next month onwards.
* Current-month and past dates are not allowed.
* Helps distinguish actual spending from planned spending.

This separation prevents future entries from affecting current financial summaries.

---

### Monthly Summary Dashboard

A monthly summary section provides a quick overview of spending activity.

Features include:

* Total spending for the selected month.
* Category-wise spending breakdown.
* Proportional category bars.
* Categories remain visible even when spending is zero.
* Modern month selector for quickly switching between months.
* Instant summary updates when a different month is selected.

The summary focuses on a single month at a time, making historical spending easier to review.

---

### Smart Expense Listing

The expense table is synchronized with the selected month.

#### Default Behaviour

* Displays only expenses from the current month.
* Keeps the interface focused and uncluttered.

#### Month Selection

* Selecting a different month automatically updates the table.
* Only expenses belonging to the selected month are shown.
* Historical months can be reviewed instantly.

#### Future Expenses

* Hidden by default.
* Can be included when the future-expense filter is enabled.

This ensures that the expense list always matches the context shown in the summary section.

---

### Advanced Filtering

Users can refine results using multiple filters.

#### Category Filter

* View expenses from a specific category.
* Option to show all categories.

#### Date Range Filter

* From and To date selection.
* Supports flexible date-based searches.

#### Title Search

* Case-insensitive text matching.
* Partial matches supported.

#### Future Expense Toggle

A dedicated filter allows users to include or exclude future expenses.

**Disabled (Default)**

* Future expenses are hidden.
* Date filtering is limited to valid historical ranges.
* Summaries reflect completed spending only.

**Enabled**

* Future expenses become visible.
* Extended date ranges become available.
* Planned expenses can be reviewed separately.

#### Clear Filters

* One-click reset for all active filters.

---

## Validation Rules

Several validation checks ensure cleaner and more meaningful expense records.

### Title Validation

* Must contain descriptive text.
* Numeric-only titles are not allowed.
* Users are prompted to enter a meaningful expense name.

Examples:

✅ Grocery Shopping

✅ Electricity Bill

✅ Monthly Internet Recharge

❌ 12345

❌ 999

❌ 111111

### Amount Validation

* Must be numeric.
* Must be greater than zero.
* Extremely large values are rejected to prevent accidental input mistakes.

### Date Validation

#### Regular Expense

* Restricted to dates within the current month.
* Future dates are not allowed.

#### Future Expense

* Restricted to dates beginning from the next month.
* Current-month and past dates are not allowed.

---

## Expense View Mode

Each expense includes a dedicated **View** action.

The view mode provides:

* Read-only presentation of expense details.
* Clear visual hierarchy.
* Easy-to-scan layout.
* Quick inspection without entering edit mode.

Displayed information includes:

* Title
* Amount
* Category
* Date
* Notes

This improves usability when reviewing expense history.

---

## User Experience Improvements

The interface has been refined for better readability and accessibility.

### Typography

* Larger text sizing for improved readability.
* Better spacing between content sections.
* Comfortable viewing at standard browser zoom levels.

### Layout

* Increased usable content width.
* Improved balance between information density and whitespace.
* Better responsiveness across screen sizes.

### Visual Design

The application uses a professional finance-oriented color palette rather than a generic bright blue theme.

Suggested color direction:

* Primary: Deep Slate / Charcoal
* Success: Muted Green
* Warning: Soft Amber
* Danger: Modern Red
* Background: Light Neutral Gray

This creates a cleaner and more professional appearance while maintaining strong visual contrast.

---

## Edge Cases Handled

| Case                           | Handling                              |
| ------------------------------ | ------------------------------------- |
| Empty form submission          | Rejected with validation messages     |
| Invalid amount                 | Rejected by both client and server    |
| Numeric-only title             | Rejected with descriptive feedback    |
| From date greater than To date | Filter reset with warning message     |
| No expenses available          | Dedicated empty-state message         |
| No filter results              | Clear message with reset option       |
| Accidental deletion            | Confirmation dialog required          |
| Missing note                   | Hidden gracefully                     |
| Zero-spend categories          | Still displayed in monthly summary    |
| SQL injection attempts         | Prevented using parameterized queries |

---

## Data Model

```sql
CREATE TABLE expenses (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    title     TEXT NOT NULL,
    amount    REAL NOT NULL,
    category  TEXT NOT NULL,
    date      TEXT NOT NULL,
    note      TEXT DEFAULT '',
    is_future INTEGER DEFAULT 0
);
```

### Design Decisions

**Amount stored as REAL**

Suitable for a personal expense tracker where accounting-grade precision is not required.

**Date stored as TEXT**

SQLite does not provide a dedicated DATE type. ISO date strings sort correctly and simplify querying.

**Future Expense Flag**

Separates planned spending from completed spending without requiring a separate table.

**Fixed Categories**

A dedicated category table was intentionally avoided to keep the application simple and maintainable.

---

## Out of Scope

* User authentication
* Multi-user support
* Multi-currency support
* Cloud synchronization
* Deployment infrastructure
* Automated test suite
* Third-party chart libraries
* CSS frameworks

The focus of the project is a simple, reliable, and easy-to-run personal expense tracking application.
