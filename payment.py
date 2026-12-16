"""Lớp thành phần Payment đại diện cho một giao dịch thanh toán của Booking."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from utils.validators import validate_non_empty, validate_positive_int


class Payment:
    """Bản ghi một lần thanh toán (Composition bên trong Booking)."""

    def __init__(
        self,
        amount: int,
        method: str = "CASH",
        paid_at: datetime | str | None = None,
    ) -> None:
        self.amount: int = validate_positive_int(amount, "Số tiền thanh toán")
        self.method: str = validate_non_empty(method, "Phương thức thanh toán").upper()
        if paid_at is None:
            self.paid_at: datetime = datetime.now()
        elif isinstance(paid_at, datetime):
            self.paid_at = paid_at
        else:
            self.paid_at = datetime.fromisoformat(str(paid_at))

    def to_dict(self) -> dict[str, Any]:
        """Serialize Payment sang dictionary JSON (giờ thanh toán chuẩn ISO-8601)."""
        return {
            "amount": self.amount,
            "method": self.method,
            "paid_at": self.paid_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Payment:
        """Khởi tạo đối tượng Payment từ dictionary JSON."""
        return cls(
            amount=int(data["amount"]),
            method=str(data.get("method", "CASH")),
            paid_at=data.get("paid_at"),
        )

    def __str__(self) -> str:
        return (
            f"{self.amount:,} VND ({self.method}) lúc "
            f"{self.paid_at.strftime('%Y-%m-%d %H:%M:%S')}"
        )
