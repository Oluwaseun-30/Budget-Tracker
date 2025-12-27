from __future__ import annotations

import csv
import argparse
from pathlib import Path
from datetime import date, datetime

from src.models import Transaction
from src.storage import BudgetDB, DEFAULT_DB_PATH
from src.utils import parse_date, parse_amount, normalize_type, clean_text, parse_month

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="budget", description="Budget Tracker (Day 1: add + list)")
    p.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Path to SQLite database file")

    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="Initialize the database")

    add = sub.add_parser("add", help="Add a transaction")
    add.add_argument("--date", dest="tdate", default=None, help="YYYY-MM-DD (default: today)")
    add.add_argument("--amount", required=True, help="Positive number (e.g., 12.50)")
    add.add_argument("--category", required=True, help="Category (e.g., Food)")
    add.add_argument("--desc", required=True, help="Description (e.g., Groceries)")
    add.add_argument("--type", dest="ttype", required=True, help="income or expense")

    ls = sub.add_parser("list", help="List transactions")
    ls.add_argument("--limit", type=int, default=20, help="Max rows to show (default: 20)")
    ls.add_argument("--month", default=None, help="Filter by month: YYYY-MM (e.g., 2025-12)")
    ls.add_argument("--category", default=None, help="Filter by category (case-insensitive)")
    
    summ = sub.add_parser("summary", help="Monthly totals: income, expenses, net")
    summ.add_argument("--month", default=None, help="YYYY-MM (default: current month)")

    cat = sub.add_parser("categories", help="Category totals for a month")
    cat.add_argument("--month", default=None, help="YYYY-MM (default: current month)")
    cat.add_argument("--type", dest="ttype", default="expense", help="income or expense (default: expense)")

    bset = sub.add_parser("budget-set", help="Set/update a monthly budget for a category")
    bset.add_argument("--category", required=True, help="Category name (e.g., Food)")
    bset.add_argument("--limit", required=True, help="Monthly limit (e.g., 300)")

    bshow = sub.add_parser("budget-show", help="Show budgets vs spending for a month (expenses)")
    bshow.add_argument("--month", default=None, help="YYYY-MM (default: current month)")

    ex = sub.add_parser("export", help="Export transactions to a CSV file")
    ex.add_argument("--out", required=True, help="Output CSV filename (e.g., transactions.csv)")
    ex.add_argument("--month", default=None, help="Filter by month: YYYY-MM")
    ex.add_argument("--category", default=None, help="Filter by category")



    return p

def cmd_init(db: BudgetDB) -> None:
    db.init_db()
    print(f"✅ Database initialized at: {db.db_path.resolve()}")

def cmd_add(db: BudgetDB, args: argparse.Namespace) -> None:
    db.init_db()

    tdate = date.today() if args.tdate is None else parse_date(args.tdate)
    amount = parse_amount(args.amount)
    category = clean_text(args.category, "Category", max_len=60)
    desc = clean_text(args.desc, "Description", max_len=200)
    ttype = normalize_type(args.ttype)

    tx = Transaction(tdate=tdate, amount=amount, category=category, description=desc, ttype=ttype)
    new_id = db.add_transaction(tx)
    print(f"✅ Added transaction #{new_id}: {tdate} | {ttype} | {amount:.2f} | {category} | {desc}")

def cmd_list(db: BudgetDB, args: argparse.Namespace) -> None:
    db.init_db()
    rows = db.list_transactions(limit=args.limit, month=args.month, category=args.category)

    if not rows:
        print("(no transactions found)")
        return

    print(f"{'ID':>4}  {'DATE':10}  {'TYPE':7}  {'AMOUNT':>10}  {'CATEGORY':12}  DESCRIPTION")
    print("-" * 70)
    for r in rows:
        print(f"{r['id']:>4}  {r['date']:10}  {r['ttype']:7}  {r['amount']:>10.2f}  {r['category'][:12]:12}  {r['description']}")

def cmd_summary(db: BudgetDB, args: argparse.Namespace) -> None:
    db.init_db()

    month = args.month
    if month is None:
        month = datetime.today().strftime("%Y-%m")
    else:
        month = parse_month(month)

    s = db.monthly_summary(month)

    print(f"📅 Month: {s['month']}")
    print(f"Transactions: {s['count']}")
    print(f"Total income:  {s['income']:.2f}")
    print(f"Total expense: {s['expense']:.2f}")
    print(f"Net:          {s['net']:.2f}")


def run_cli(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    db = BudgetDB(db_path=args.db)

    if args.cmd == "init":
        cmd_init(db)
    elif args.cmd == "add":
        cmd_add(db, args)
    elif args.cmd == "list":
        cmd_list(db, args)
    elif args.cmd == "summary":
        cmd_summary(db, args)
    elif args.cmd == "categories":
        cmd_categories(db, args)
    elif args.cmd == "budget-set":
        cmd_budget_set(db, args)
    elif args.cmd == "budget-show":
        cmd_budget_show(db, args)
    elif args.cmd == "export":
        cmd_export(db, args)
    else:
        parser.error("Unknown command")

def cmd_categories(db: BudgetDB, args: argparse.Namespace) -> None:
    db.init_db()

    # month default
    month = args.month
    if month is None:
        month = datetime.today().strftime("%Y-%m")
    else:
        month = parse_month(month)

    ttype = normalize_type(args.ttype)

    rows = db.category_breakdown(month=month, ttype=ttype)

    print(f"📅 Month: {month} | Type: {ttype}")
    if not rows:
        print("(no transactions found)")
        return

    total = 0.0
    print(f"{'CATEGORY':20}  {'TOTAL':>12}")
    print("-" * 35)
    for r in rows:
        cat = r["category"]
        amt = float(r["total"])
        total += amt
        print(f"{cat[:20]:20}  {amt:>12.2f}")

    print("-" * 35)
    print(f"{'TOTAL':20}  {total:>12.2f}")

def cmd_budget_set(db: BudgetDB, args: argparse.Namespace) -> None:
    db.init_db()

    category = clean_text(args.category, "Category", max_len=60)
    limit_val = parse_amount(args.limit)  # reuse: positive number

    db.set_budget(category, limit_val)
    print(f"✅ Budget set: {category} = {limit_val:.2f} per month")

def cmd_budget_show(db: BudgetDB, args: argparse.Namespace) -> None:
    db.init_db()

    month = args.month
    if month is None:
        month = datetime.today().strftime("%Y-%m")
    else:
        month = parse_month(month)

    rows = db.budget_report(month)

    print(f"📅 Budget report for {month} (expenses)")
    if not rows:
        print("(no budgets set yet)")
        return

    print(f"{'CATEGORY':20}  {'LIMIT':>10}  {'SPENT':>10}  {'LEFT':>10}  STATUS")
    print("-" * 65)

    for r in rows:
        cat = r["category"]
        limit_val = float(r["monthly_limit"])
        spent = float(r["spent"])
        left = limit_val - spent
        status = "OK" if left >= 0 else "OVER"
        print(f"{cat[:20]:20}  {limit_val:>10.2f}  {spent:>10.2f}  {left:>10.2f}  {status}")

def cmd_export(db: BudgetDB, args: argparse.Namespace) -> None:
    db.init_db()

    out_path = Path(args.out)

    month = args.month
    if month is not None:
        month = parse_month(month)

    category = args.category

    rows = db.export_transactions(month=month, category=category)

    # write csv
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "date", "amount", "category", "description", "type"])
        for r in rows:
            w.writerow([r["id"], r["date"], f"{float(r['amount']):.2f}", r["category"], r["description"], r["ttype"]])

    print(f"✅ Exported {len(rows)} transaction(s) to: {out_path.resolve()}")

