import sqlite3
from datetime import datetime
from typing import List, Optional
from domain.models import ExpenseRecord, ExtractedExpense


class ExpenseDatabase:
    def __init__(self, db_path: str = "expenses.db") -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Create the expenses table if it doesn't exist."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    technician TEXT,
                    category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'EGP',
                    description TEXT,
                    expense_date TEXT,
                    source_text TEXT,
                    has_receipt_image INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save_expense(
        self,
        expense: ExtractedExpense,
        technician: str,
        source_text: str,
        has_receipt_image: bool,
    ) -> int:
        """Insert a verified expense record and return its ID."""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        expense_date = expense.expense_date or datetime.now().strftime("%Y-%m-%d")

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO expenses (
                    technician, category, amount, currency,
                    description, expense_date, source_text,
                    has_receipt_image, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    technician.strip() or "Unknown",
                    expense.category,
                    expense.amount,
                    expense.currency or "EGP",
                    expense.description,
                    expense_date,
                    source_text,
                    1 if has_receipt_image else 0,
                    now,
                ),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def get_all_expenses(self) -> List[ExpenseRecord]:
        """Fetch all saved expenses ordered by newest first."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM expenses ORDER BY id DESC"
            ).fetchall()

        return [
            ExpenseRecord(
                id=row["id"],
                technician=row["technician"] or "Unknown",
                category=row["category"],
                amount=float(row["amount"]),
                currency=row["currency"] or "EGP",
                description=row["description"] or "",
                expense_date=row["expense_date"] or "",
                source_text=row["source_text"] or "",
                has_receipt_image=bool(row["has_receipt_image"]),
                created_at=row["created_at"],
            )
            for row in rows
        ]