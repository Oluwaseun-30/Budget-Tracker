from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from src.models import Transaction

DEFAULT_DB_PATH = Path("budget.db")

class BudgetDB:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH):
        self.db_path = db_path

    def connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    def init_db(self) -> None:
        with self.connect() as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    ttype TEXT NOT NULL CHECK (ttype IN ('income','expense'))
                );
            """)
            con.execute("CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);")
            con.execute("CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category);")

            con.execute("""
                CREATE TABLE IF NOT EXISTS budgets (
                    category TEXT PRIMARY KEY,
                    monthly_limit REAL NOT NULL CHECK (monthly_limit > 0)
                );
            """)
            con.execute("CREATE INDEX IF NOT EXISTS idx_budgets_category ON budgets(category);")


    def add_transaction(self, tx: Transaction) -> int:
        with self.connect() as con:
            cur = con.execute(
                "INSERT INTO transactions(date, amount, category, description, ttype) VALUES (?, ?, ?, ?, ?)",
                (tx.tdate.isoformat(), tx.amount, tx.category, tx.description, tx.ttype),
            )
            return int(cur.lastrowid)

    def list_transactions(
        self,
        limit: int = 20,
        month: Optional[str] = None,
        category: Optional[str] = None
    ) -> list[sqlite3.Row]:
        query = "SELECT id, date, amount, category, description, ttype FROM transactions"
        params: list[object] = []
        where = []

        if month:
            where.append("date LIKE ?")
            params.append(f"{month}-%")

        if category:
            where.append("LOWER(category) = LOWER(?)")
            params.append(category)

        if where:
            query += " WHERE " + " AND ".join(where)

        query += " ORDER BY date DESC, id DESC LIMIT ?"
        params.append(limit)

        with self.connect() as con:
            return con.execute(query, params).fetchall()

    def monthly_summary(self, month: str) -> dict:
        """
        Returns totals for a given month (YYYY-MM).
        """
        with self.connect() as con:
            row = con.execute(
                """
                SELECT
                    COUNT(*) AS tx_count,
                    COALESCE(SUM(CASE WHEN ttype='income' THEN amount END), 0) AS total_income,
                    COALESCE(SUM(CASE WHEN ttype='expense' THEN amount END), 0) AS total_expense
                FROM transactions
                WHERE date LIKE ?;
                """,
                (f"{month}-%",),
            ).fetchone()

        total_income = float(row["total_income"])
        total_expense = float(row["total_expense"])
        return {
            "month": month,
            "count": int(row["tx_count"]),
            "income": total_income,
            "expense": total_expense,
            "net": total_income - total_expense,
        }

    def category_breakdown(self, month: str, ttype: str = "expense") -> list[sqlite3.Row]:
        """
        Returns rows of (category, total) for a given month and type.
        """
        with self.connect() as con:
            rows = con.execute(
                """
                SELECT
                    category,
                    SUM(amount) AS total
                FROM transactions
                WHERE date LIKE ?
                    AND ttype = ?
                GROUP BY category
                ORDER BY total DESC;
                """,
                (f"{month}-%", ttype),
            ).fetchall()
        return rows

    def set_budget(self, category: str, monthly_limit: float) -> None:
        with self.connect() as con:
            con.execute(
                """
                INSERT INTO budgets(category, monthly_limit)
                VALUES(LOWER(?), ?)
                ON CONFLICT(category) DO UPDATE SET monthly_limit=excluded.monthly_limit;
                """,
                (category, monthly_limit),
            )

    def get_budgets(self) -> list[sqlite3.Row]:
        with self.connect() as con:
            return con.execute(
                "SELECT category, monthly_limit FROM budgets ORDER BY category ASC;"
            ).fetchall()

    def budget_report(self, month: str) -> list[sqlite3.Row]:
        """
        Returns category budgets + spent for that month (expenses only),
        including categories with budgets even if spent is 0.
        """
        with self.connect() as con:
            return con.execute(
                """
                SELECT
                    b.category AS category,
                    b.monthly_limit AS monthly_limit,
                    COALESCE(SUM(t.amount), 0) AS spent
                FROM budgets b
                LEFT JOIN transactions t
                    ON LOWER(t.category) = b.category
                   AND t.ttype = 'expense'
                   AND t.date LIKE ?
                GROUP BY b.category, b.monthly_limit
                ORDER BY (spent - monthly_limit) DESC;
                """,
                (f"{month}-%",),
            ).fetchall()

    def export_transactions(
        self,
        month: Optional[str] = None,
        category: Optional[str] = None
    ) -> list[sqlite3.Row]:
        """
        Returns transactions for exporting (optionally filtered).
        """
        query = "SELECT id, date, amount, category, description, ttype FROM transactions"
        params: list[object] = []
        where = []

        if month:
            where.append("date LIKE ?")
            params.append(f"{month}-%")

        if category:
            where.append("LOWER(category) = LOWER(?)")
            params.append(category)

        if where:
            query += " WHERE " + " AND ".join(where)

        query += " ORDER BY date ASC, id ASC"

        with self.connect() as con:
            return con.execute(query, params).fetchall()



