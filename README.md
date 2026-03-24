# 💰 Personal Expense Tracker

A CLI-based personal finance tracker with SQLite storage, monthly budgets, visual reports and budget alerts. Practical and polished — perfect for showing real-world Python skills.

## Features
- Record expenses and income with category and description
- Monthly summary with balance (income − expenses)
- Set monthly budgets per category with progress bars
- Budget alerts when you reach 80% or exceed a budget
- Pie and bar charts per month (requires matplotlib)
- Filter transactions by month, type, or category
- All data stored locally in SQLite (no server needed)

## Requirements
```bash
# Core (only standard library needed for tracking)
# Optional: for chart generation
pip install -r requirements.txt
```

## Usage

```bash
# Add an expense
python expense_tracker.py expense 59.90 "Food & Dining" -d "Lunch with team"

# Add income
python expense_tracker.py income 5000.00 Salary -d "Monthly salary"

# View monthly summary
python expense_tracker.py summary
python expense_tracker.py summary -m 2024-11

# List recent transactions
python expense_tracker.py list
python expense_tracker.py list -m 2024-12 -t expense

# Set a monthly budget
python expense_tracker.py budget "Food & Dining" 800.00

# Generate chart
python expense_tracker.py chart
python expense_tracker.py chart -m 2024-11

# See all categories
python expense_tracker.py categories
```

## Sample Output

```
📅 Summary: December 2024
──────────────────────────────────────────
  Total Income  :    R$5000.00
  Total Expenses:    R$2340.50
  Balance       :    R$2659.50
──────────────────────────────────────────

  Expenses by Category:
    Food & Dining        R$  620.00 [████████░░░░] 78% of R$800
    Transportation       R$  350.00 [████░░░░░░░░] 58% of R$600
    Housing              R$ 1200.00 [████████████] 100% of R$1200 ⚠
```

## Skills Demonstrated
- SQLite with `sqlite3` (including `ON CONFLICT` upsert)
- Argparse for complex CLI
- Budget logic and real-time alerting
- Data aggregation and filtering
- Matplotlib for pie + bar charts
- Date handling and calendar module
