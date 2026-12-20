from __future__ import annotations

import math
from typing import Any

from models.base_partner import BasePartner
from utils.exceptions import ValidationError
from utils.validators import validate_non_negative_int, validate_positive_int


def _validate_stars(stars: Any) -> int:
    value = validate_positive_int(stars, "Hạng sao")
    if value > 5:
        raise ValidationError("Hạng sao khách sạn phải nằm trong khoảng 1 đến 5.")
    return value


class Hotel(BasePartner):
    def __init__(
        self,
        id: str,
        name: str,
        price: int,
        stars: int,
        rooms: int,
        is_available: bool = True,
    ) -> None:
        super().__init__(id=id, name=name, price=price, is_available=is_available)
        self._stars = _validate_stars(stars)
        self._rooms = validate_positive_int(rooms, "Số phòng")

    @property
    def stars(self) -> int:
        return self._stars

    @stars.setter
    def stars(self, value: int) -> None:
        self._stars = _validate_stars(value)

    @property
    def rooms(self) -> int:
        return self._rooms

    @rooms.setter
    def rooms(self, value: int) -> None:
        self._rooms = validate_positive_int(value, "Số phòng")

    def calculate_cost(self, num_people: int, nights: int) -> int:
        people = validate_positive_int(num_people, "Số người")
        valid_nights = validate_non_negative_int(nights, "Số đêm")
        # Quy ước phòng đôi tiêu chuẩn (2 khách/phòng), làm tròn lên cho khách lẻ
        num_rooms = math.ceil(people / 2)
        return self._price * num_rooms * valid_nights

    def describe(self) -> str:
        return f"Khách sạn {self._name} ({self._stars} sao, {self._rooms} phòng)"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "name": self._name,
            "price": self._price,
            "stars": self._stars,
            "rooms": self._rooms,
            "is_available": self._is_available,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Hotel:
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            price=int(data["price"]),
            stars=int(data["stars"]),
            rooms=int(data["rooms"]),
            is_available=bool(data.get("is_available", True)),
        )
