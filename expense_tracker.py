"""
Personal Expense Tracker
=========================
Track income and expenses with categories, monthly budgets and charts.
SQLite storage + rich terminal interface.
"""

import sqlite3
import argparse
from datetime import datetime, date
from pathlib import Path
from collections import defaultdict
from typing import Optional
import calendar

# Optional: matplotlib for charts
try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

# ── ANSI Colors ───────────────────────────────────────────────────────────────
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
CYAN = "\033[96m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

DB_FILE = "expenses.db"

EXPENSE_CATEGORIES = [
    "Food & Dining", "Transportation", "Housing", "Health", "Entertainment",
    "Shopping", "Education", "Travel", "Utilities", "Other"
]
INCOME_CATEGORIES = ["Salary", "Freelance", "Investment", "Gift", "Other Income"]


# ── Database ──────────────────────────────────────────────────────────────────

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS transactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                type        TEXT    NOT NULL CHECK(type IN ('expense', 'income')),
                amount      REAL    NOT NULL CHECK(amount > 0),
                category    TEXT    NOT NULL,
                description TEXT,
                date        TEXT    NOT NULL,
                created_at  TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS budgets (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                category    TEXT    NOT NULL,
                month       TEXT    NOT NULL,
                limit_amt   REAL    NOT NULL,
                UNIQUE(category, month)
            );
        """)
        conn.commit()


# ── Transactions ──────────────────────────────────────────────────────────────

def add_transaction(type_: str, amount: float, category: str,
                    description: str = "", tx_date: Optional[str] = None):
    if amount <= 0:
        print(f"{RED}Amount must be positive.{RESET}")
        return

    tx_date = tx_date or date.today().isoformat()

    try:
        datetime.strptime(tx_date, "%Y-%m-%d")
    except ValueError:
        print(f"{RED}Date must be in YYYY-MM-DD format.{RESET}")
        return

    with get_db() as conn:
        conn.execute(
            "INSERT INTO transactions (type, amount, category, description, date, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (type_, amount, category, description, tx_date, datetime.now().isoformat())
        )
        conn.commit()

    symbol = "+" if type_ == "income" else "-"
    color = GREEN if type_ == "income" else RED
    print(f"{color}✔ {type_.capitalize()} recorded: {symbol}R${amount:.2f} [{category}]{RESET}")

    # Check budget after adding expense
    if type_ == "expense":
        _check_budget_alert(category, tx_date[:7])


def _check_budget_alert(category: str, month: str):
    with get_db() as conn:
        budget = conn.execute(
            "SELECT limit_amt FROM budgets WHERE category=? AND month=?", (category, month)
        ).fetchone()
        if not budget:
            return
        spent = conn.execute(
            "SELECT SUM(amount) FROM transactions WHERE type='expense' AND category=? AND date LIKE ?",
            (category, f"{month}%")
        ).fetchone()[0] or 0

    pct = (spent / budget["limit_amt"]) * 100
    if pct >= 100:
        print(f"  {RED}⚠ BUDGET EXCEEDED for '{category}': R${spent:.2f} / R${budget['limit_amt']:.2f}{RESET}")
    elif pct >= 80:
        print(f"  {YELLOW}⚠ Budget warning for '{category}': {pct:.0f}% used (R${spent:.2f} / R${budget['limit_amt']:.2f}){RESET}")


def list_transactions(month: Optional[str] = None, type_: Optional[str] = None,
                      category: Optional[str] = None, limit: int = 20):
    query = "SELECT * FROM transactions WHERE 1=1"
    params: list = []
    if month:
        query += " AND date LIKE ?"
        params.append(f"{month}%")
    if type_:
        query += " AND type = ?"
        params.append(type_)
    if category:
        query += " AND category = ?"
        params.append(category)
    query += f" ORDER BY date DESC, created_at DESC LIMIT {limit}"

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()

    if not rows:
        print(f"{YELLOW}No transactions found.{RESET}")
        return

    print(f"\n{BOLD}{CYAN}{'ID':<5} {'Date':<12} {'Type':<10} {'Category':<20} {'Amount':>10}  {'Description'}{RESET}")
    print("─" * 72)
    for row in rows:
        color = GREEN if row["type"] == "income" else RED
        symbol = "+" if row["type"] == "income" else "-"
        amount_str = f"{color}{symbol}R${row['amount']:>8.2f}{RESET}"
        desc = (row["description"] or "")[:20]
        print(f"{row['id']:<5} {row['date']:<12} {row['type']:<10} {row['category']:<20} {amount_str}  {DIM}{desc}{RESET}")
    print()


# ── Summary ───────────────────────────────────────────────────────────────────

def monthly_summary(month: Optional[str] = None):
    month = month or date.today().strftime("%Y-%m")

    with get_db() as conn:
        income = conn.execute(
            "SELECT SUM(amount) FROM transactions WHERE type='income' AND date LIKE ?",
            (f"{month}%",)
        ).fetchone()[0] or 0

        expenses = conn.execute(
            "SELECT SUM(amount) FROM transactions WHERE type='expense' AND date LIKE ?",
            (f"{month}%",)
        ).fetchone()[0] or 0

        by_category = conn.execute(
            "SELECT category, SUM(amount) as total FROM transactions "
            "WHERE type='expense' AND date LIKE ? GROUP BY category ORDER BY total DESC",
            (f"{month}%",)
        ).fetchall()

        budgets = conn.execute(
            "SELECT category, limit_amt FROM budgets WHERE month=?", (month,)
        ).fetchall()

    balance = income - expenses
    balance_color = GREEN if balance >= 0 else RED

    y, m = month.split("-")
    month_name = calendar.month_name[int(m)]

    print(f"\n{BOLD}{CYAN}📅 Summary: {month_name} {y}{RESET}")
    print("─" * 42)
    print(f"  {GREEN}Total Income  : R${income:>10.2f}{RESET}")
    print(f"  {RED}Total Expenses: R${expenses:>10.2f}{RESET}")
    print(f"  {balance_color}{BOLD}Balance       : R${balance:>10.2f}{RESET}")
    print("─" * 42)

    if by_category:
        budget_map = {b["category"]: b["limit_amt"] for b in budgets}
        print(f"\n  {BOLD}Expenses by Category:{RESET}")
        for row in by_category:
            pct_bar = ""
            if row["category"] in budget_map:
                lim = budget_map[row["category"]]
                pct = min(row["total"] / lim, 1.0)
                filled = int(pct * 12)
                bar_color = RED if pct >= 1.0 else YELLOW if pct >= 0.8 else GREEN
                pct_bar = f" {bar_color}[{'█' * filled}{'░' * (12 - filled)}] {pct*100:.0f}% of R${lim:.0f}{RESET}"
            print(f"    {row['category']:<20} R${row['total']:>8.2f}{pct_bar}")
    print()


# ── Budgets ───────────────────────────────────────────────────────────────────

def set_budget(category: str, limit_amt: float, month: Optional[str] = None):
    month = month or date.today().strftime("%Y-%m")
    with get_db() as conn:
        conn.execute(
            "INSERT INTO budgets (category, month, limit_amt) VALUES (?, ?, ?) "
            "ON CONFLICT(category, month) DO UPDATE SET limit_amt=excluded.limit_amt",
            (category, month, limit_amt)
        )
        conn.commit()
    print(f"{GREEN}✔ Budget set: {category} → R${limit_amt:.2f} for {month}{RESET}")


# ── Chart ─────────────────────────────────────────────────────────────────────

def plot_month(month: Optional[str] = None):
    if not HAS_MATPLOTLIB:
        print(f"{YELLOW}matplotlib not installed. Run: pip install matplotlib{RESET}")
        return

    month = month or date.today().strftime("%Y-%m")

    with get_db() as conn:
        rows = conn.execute(
            "SELECT category, SUM(amount) as total FROM transactions "
            "WHERE type='expense' AND date LIKE ? GROUP BY category ORDER BY total DESC",
            (f"{month}%",)
        ).fetchall()

    if not rows:
        print(f"{YELLOW}No expense data for {month}.{RESET}")
        return

    categories = [r["category"] for r in rows]
    totals = [r["total"] for r in rows]
    colors = plt.cm.Set3(range(len(categories)))  # type: ignore

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(f"Expense Report — {month}", fontsize=14, fontweight="bold")

    # Pie
    wedges, _, autotexts = ax1.pie(totals, autopct="%1.1f%%", colors=colors,
                                    startangle=140, pctdistance=0.82)
    for at in autotexts:
        at.set_fontsize(8)
    ax1.legend(wedges, categories, loc="lower left", fontsize=8)
    ax1.set_title("Spending Distribution")

    # Horizontal bar
    y = range(len(categories))
    bars = ax2.barh(y, totals, color=colors)
    ax2.set_yticks(y)
    ax2.set_yticklabels(categories)
    ax2.bar_label(bars, labels=[f"R${v:.0f}" for v in totals], padding=4, fontsize=8)
    ax2.set_title("Spending by Category")
    ax2.set_xlabel("Amount (R$)")
    ax2.spines[["top", "right"]].set_visible(False)

    plt.tight_layout()
    out = Path(f"chart_{month}.png")
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"{GREEN}✔ Chart saved → {out}{RESET}")
    plt.show()


# ── Categories helper ─────────────────────────────────────────────────────────

def print_categories():
    print(f"\n{BOLD}Expense Categories:{RESET}")
    for i, c in enumerate(EXPENSE_CATEGORIES, 1):
        print(f"  {i:>2}. {c}")
    print(f"\n{BOLD}Income Categories:{RESET}")
    for i, c in enumerate(INCOME_CATEGORIES, 1):
        print(f"  {i:>2}. {c}")
    print()


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    init_db()

    parser = argparse.ArgumentParser(
        prog="expense_tracker",
        description="💰 Personal Expense Tracker",
    )
    sub = parser.add_subparsers(dest="cmd")

    # expense
    p = sub.add_parser("expense", help="Add an expense")
    p.add_argument("amount", type=float)
    p.add_argument("category")
    p.add_argument("-d", "--description", default="")
    p.add_argument("--date", dest="tx_date", metavar="YYYY-MM-DD")

    # income
    p = sub.add_parser("income", help="Add income")
    p.add_argument("amount", type=float)
    p.add_argument("category")
    p.add_argument("-d", "--description", default="")
    p.add_argument("--date", dest="tx_date", metavar="YYYY-MM-DD")

    # list
    p = sub.add_parser("list", help="List transactions")
    p.add_argument("-m", "--month", metavar="YYYY-MM")
    p.add_argument("-t", "--type", choices=["expense", "income"], dest="type_")
    p.add_argument("-c", "--category")
    p.add_argument("-n", "--limit", type=int, default=20)

    # summary
    p = sub.add_parser("summary", help="Monthly summary")
    p.add_argument("-m", "--month", metavar="YYYY-MM")

    # budget
    p = sub.add_parser("budget", help="Set a monthly budget for a category")
    p.add_argument("category")
    p.add_argument("limit", type=float)
    p.add_argument("-m", "--month", metavar="YYYY-MM")

    # chart
    p = sub.add_parser("chart", help="Generate expense chart")
    p.add_argument("-m", "--month", metavar="YYYY-MM")

    # categories
    sub.add_parser("categories", help="List available categories")

    args = parser.parse_args()

    if args.cmd == "expense":
        add_transaction("expense", args.amount, args.category, args.description, args.tx_date)
    elif args.cmd == "income":
        add_transaction("income", args.amount, args.category, args.description, args.tx_date)
    elif args.cmd == "list":
        list_transactions(args.month, args.type_, args.category, args.limit)
    elif args.cmd == "summary":
        monthly_summary(args.month)
    elif args.cmd == "budget":
        set_budget(args.category, args.limit, args.month)
    elif args.cmd == "chart":
        plot_month(args.month)
    elif args.cmd == "categories":
        print_categories()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
