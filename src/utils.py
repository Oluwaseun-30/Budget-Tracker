from __future__ import annotations
from datetime import datetime, date

VALID_TYPES = {"income", "expense"}

def parse_date(s: str) -> date:
    try:
        return datetime.strptime(s.strip(), "%Y-%m-%d").date()
    except ValueError as e:
        raise ValueError("Invalid date. Use YYYY-MM-DD (e.g., 2025-12-20).") from e

def parse_amount(s: str) -> float:
    try:
        val = float(s)
    except ValueError as e:
        raise ValueError("Amount must be a number (e.g., 12.50).") from e
    if val <= 0:
        raise ValueError("Amount must be > 0.")
    return val

def normalize_type(s: str) -> str:
    t = s.strip().lower()
    if t not in VALID_TYPES:
        raise ValueError("Type must be 'income' or 'expense'.")
    return t

def clean_text(s: str, field_name: str, max_len: int = 120) -> str:
    s2 = s.strip()
    if not s2:
        raise ValueError(f"{field_name} cannot be empty.")
    if len(s2) > max_len:
        raise ValueError(f"{field_name} is too long (max {max_len} chars).")
    return s2

def parse_month(s: str) -> str:
    """
    Accepts YYYY-MM and returns it normalized.
    """
    s = s.strip()
    try:
        datetime.strptime(s, "%Y-%m")
    except ValueError as e:
        raise ValueError("Invalid month. Use YYYY-MM (e.g., 2025-12).") from e
    return s
