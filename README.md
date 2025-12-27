# Budget Tracker (Python + SQLite)

A command-line budget tracker that stores transactions in SQLite and supports summaries, budgets, and CSV export.

## Features
- Add and list transactions (income/expense)
- Monthly summary: income, expense, net
- Category breakdown by month
- Set monthly budgets per category + overspending report
- Export transactions to CSV

## Tech Stack
Python, SQLite, argparse, CSV

## Getting Started
Requires Python 3.10+.

Initialize the database:
```bash
py -m src.main init
