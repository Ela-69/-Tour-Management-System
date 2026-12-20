from __future__ import annotations

from datetime import date
from typing import Any

from models.person import Person
from utils.exceptions import GuideConflictError, ValidationError
from utils.validators import (
    validate_date,
    validate_date_range,
    validate_non_empty,
    validate_non_negative_int,
)


def _normalize_languages(languages: list[str]) -> list[str]:
    if not isinstance(languages, list):
        raise ValidationError("Danh sách ngôn ngữ phải là một list.")
    cleaned = [lang.strip() for lang in languages if isinstance(lang, str) and lang.strip()]
    if not cleaned:
        raise ValidationError("Hướng dẫn viên cần ít nhất một ngôn ngữ.")
    return list(dict.fromkeys(cleaned))


class TourGuide(Person):
    def __init__(
        self,
        id: str,
        name: str,
        phone: str,
        email: str,
        languages: list[str],
        experience_years: int,
        schedule: list[dict[str, str]] | None = None,
    ) -> None:
        super().__init__(id=id, name=name, phone=phone, email=email)
        self._languages: list[str] = _normalize_languages(languages)
        self._experience_years: int = validate_non_negative_int(
            experience_years, "Số năm kinh nghiệm"
        )
        self._schedule: list[dict[str, str]] = []
        for slot in schedule or []:
            self.add_assignment(
                tour_id=str(slot["tour_id"]),
                start=slot["start_date"],
                end=slot["end_date"],
            )

    @property
    def languages(self) -> list[str]:
        return list(self._languages)

    @languages.setter
    def languages(self, value: list[str]) -> None:
        self._languages = _normalize_languages(value)

    @property
    def experience_years(self) -> int:
        return self._experience_years

    @experience_years.setter
    def experience_years(self, value: int) -> None:
        self._experience_years = validate_non_negative_int(value, "Số năm kinh nghiệm")

    @property
    def schedule(self) -> list[dict[str, str]]:
        return [dict(slot) for slot in self._schedule]

    def get_role(self) -> str:
        return "Hướng dẫn viên"

    def is_available(
        self,
        start: date | str,
        end: date | str,
        exclude_tour_id: str | None = None,
    ) -> bool:
        s1 = validate_date(start, "Ngày bắt đầu")
        e1 = validate_date(end, "Ngày kết thúc")
        validate_date_range(s1, e1, allow_equal=True)
        for slot in self._schedule:
            if exclude_tour_id and slot["tour_id"] == exclude_tour_id:
                continue
            s2 = date.fromisoformat(slot["start_date"])
            e2 = date.fromisoformat(slot["end_date"])
            # Hai đoạn ngày đóng [s1, e1] và [s2, e2] giao nhau khi s1 <= e2 và e1 >= s2
            if s1 <= e2 and e1 >= s2:
                return False
        return True

    def add_assignment(self, tour_id: str, start: date | str, end: date | str) -> None:
        tid = validate_non_empty(tour_id, "Mã tour")
        s_date = validate_date(start, "Ngày bắt đầu")
        e_date = validate_date(end, "Ngày kết thúc")
        validate_date_range(s_date, e_date, allow_equal=True)
        if not self.is_available(s_date, e_date, exclude_tour_id=tid):
            raise GuideConflictError(
                f"Hướng dẫn viên '{self._id}' bị trùng lịch trong khoảng {s_date} -> {e_date}."
            )
        self.remove_assignment(tid)
        self._schedule.append(
            {
                "tour_id": tid,
                "start_date": s_date.isoformat(),
                "end_date": e_date.isoformat(),
            }
        )
        self._schedule.sort(key=lambda slot: slot["start_date"])

    def remove_assignment(self, tour_id: str) -> None:
        self._schedule = [slot for slot in self._schedule if slot["tour_id"] != tour_id]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "name": self._name,
            "phone": self._phone,
            "email": self._email,
            "languages": list(self._languages),
            "experience_years": self._experience_years,
            "schedule": [dict(slot) for slot in self._schedule],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TourGuide:
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            phone=str(data["phone"]),
            email=str(data["email"]),
            languages=list(data.get("languages", [])),
            experience_years=int(data.get("experience_years", 0)),
            schedule=list(data.get("schedule", [])),
        )
