from __future__ import annotations

from typing import Any

from models.person import Person
from utils.validators import validate_cccd, validate_non_empty


class Tourist(Person):
    def __init__(
        self,
        id: str,
        name: str,
        phone: str,
        email: str,
        id_number: str,
        nationality: str = "Việt Nam",
    ) -> None:
        super().__init__(id=id, name=name, phone=phone, email=email)
        self._id_number = validate_cccd(id_number)
        self._nationality = validate_non_empty(nationality, "Quốc tịch")

    @property
    def id_number(self) -> str:
        return self._id_number

    @id_number.setter
    def id_number(self, value: str) -> None:
        self._id_number = validate_cccd(value)

    @property
    def nationality(self) -> str:
        return self._nationality

    @nationality.setter
    def nationality(self, value: str) -> None:
        self._nationality = validate_non_empty(value, "Quốc tịch")

    def get_role(self) -> str:
        return "Khách du lịch"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "name": self._name,
            "phone": self._phone,
            "email": self._email,
            "id_number": self._id_number,
            "nationality": self._nationality,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Tourist:
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            phone=str(data["phone"]),
            email=str(data["email"]),
            id_number=str(data["id_number"]),
            nationality=str(data.get("nationality", "Việt Nam")),
        )
