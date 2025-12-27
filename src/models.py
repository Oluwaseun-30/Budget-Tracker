from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True)
class Transaction:
    tdate: date
    amount: float
    category: str
    description: str
    ttype: str  # "income" or "expense"
