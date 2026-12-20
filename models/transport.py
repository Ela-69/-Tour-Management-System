from __future__ import annotations

import math
from typing import Any

from models.base_partner import BasePartner
from utils.validators import validate_non_empty, validate_positive_int


class Transport(BasePartner):
    def __init__(
        self,
        id: str,
        name: str,
        price: int,
        vehicle_type: str,
        capacity: int,
        is_available: bool = True,
    ) -> None:
        super().__init__(id=id, name=name, price=price, is_available=is_available)
        self._vehicle_type = validate_non_empty(vehicle_type, "Loại phương tiện")
        self._capacity = validate_positive_int(capacity, "Sức chứa")

    @property
    def vehicle_type(self) -> str:
        return self._vehicle_type

    @vehicle_type.setter
    def vehicle_type(self, value: str) -> None:
        self._vehicle_type = validate_non_empty(value, "Loại phương tiện")

    @property
    def capacity(self) -> int:
        return self._capacity

    @capacity.setter
    def capacity(self, value: int) -> None:
        self._capacity = validate_positive_int(value, "Sức chứa")

    def calculate_cost(self, num_people: int, nights: int) -> int:
        people = validate_positive_int(num_people, "Số người")
        # Tự động điều phối đủ số xe và nhân 2 lượt (đi + về)
        num_vehicles = math.ceil(people / self._capacity)
        return self._price * num_vehicles * 2

    def describe(self) -> str:
        return f"Xe {self._name} ({self._vehicle_type}, {self._capacity} chỗ)"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "name": self._name,
            "price": self._price,
            "vehicle_type": self._vehicle_type,
            "capacity": self._capacity,
            "is_available": self._is_available,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Transport:
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            price=int(data["price"]),
            vehicle_type=str(data["vehicle_type"]),
            capacity=int(data["capacity"]),
            is_available=bool(data.get("is_available", True)),
        )
