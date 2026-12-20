from datetime import date
from typing import Any

from models.tour_guide import TourGuide
from utils.exceptions import GuideConflictError, NotFoundError, ValidationError
from utils.id_generator import generate_next_id
from utils.validators import (
    validate_date,
    validate_date_range,
    validate_email,
    validate_non_empty,
    validate_non_negative_int,
    validate_phone,
)


class GuideService:
    def __init__(self, guide_repo: Any, tour_repo: Any) -> None:
        self._guide_repo = guide_repo
        self._tour_repo = tour_repo

    def create_guide(
        self,
        name: str,
        phone: str,
        email: str,
        languages: list[str],
        experience_years: int,
        guide_id: str | None = None,
    ) -> TourGuide:
        new_id = guide_id or generate_next_id("G", (g.id for g in self._guide_repo.get_all()))
        guide = TourGuide(
            id=new_id,
            name=name,
            phone=phone,
            email=email,
            languages=languages,
            experience_years=experience_years,
        )
        self._guide_repo.add(guide)
        return guide

    def get_guide(self, guide_id: str) -> TourGuide:
        return self._guide_repo.get(guide_id)

    def get_all_guides(self) -> list[TourGuide]:
        return self._guide_repo.get_all()

    def search_guides(self, keyword: str) -> list[TourGuide]:
        cleaned = validate_non_empty(keyword, "Từ khóa tìm kiếm").lower()
        return [
            g
            for g in self._guide_repo.get_all()
            if cleaned in g.name.lower()
            or cleaned in g.phone
            or any(cleaned in lang.lower() for lang in g.languages)
        ]

    def update_guide(
        self,
        guide_id: str,
        name: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        languages: list[str] | None = None,
        experience_years: int | None = None,
    ) -> TourGuide:
        guide = self._guide_repo.get(guide_id)
        if name is not None:
            guide.name = validate_non_empty(name, "Họ tên")
        if phone is not None:
            guide.phone = validate_phone(phone)
        if email is not None:
            guide.email = validate_email(email)
        if languages is not None:
            guide.languages = languages
        if experience_years is not None:
            guide.experience_years = validate_non_negative_int(
                experience_years, "Số năm kinh nghiệm"
            )
        self._guide_repo.update(guide)
        return guide

    def delete_guide(self, guide_id: str, today: date | None = None) -> None:
        self._guide_repo.get(guide_id)
        current_date = today if today is not None else date.today()
        active_tours = [
            t.id
            for t in self._tour_repo.get_all()
            if t.guide_id == guide_id and current_date < t.start_date
        ]
        if active_tours:
            raise ValidationError(
                f"Không thể xóa HDV '{guide_id}' vì đang phụ trách tour chưa khởi hành: "
                f"{', '.join(active_tours)}."
            )
        self._guide_repo.delete(guide_id)

    def is_available(self, guide_id: str, start: date | str, end: date | str) -> bool:
        guide = self._guide_repo.get(guide_id)
        return guide.is_available(start, end)

    def find_available_guides(self, start: date | str, end: date | str) -> list[TourGuide]:
        s_date = validate_date(start, "Ngày bắt đầu")
        e_date = validate_date(end, "Ngày kết thúc")
        validate_date_range(s_date, e_date, allow_equal=True)
        return [g for g in self._guide_repo.get_all() if g.is_available(s_date, e_date)]

    def assign(self, guide_id: str, tour_id: str, start: date | str, end: date | str) -> None:
        guide = self._guide_repo.get(guide_id)
        if not guide.is_available(start, end, exclude_tour_id=tour_id):
            raise GuideConflictError(
                f"Hướng dẫn viên '{guide_id}' bị trùng lịch trong khoảng {start} -> {end}."
            )
        guide.add_assignment(tour_id, start, end)
        self._guide_repo.update(guide)

    def release(self, guide_id: str, tour_id: str) -> None:
        try:
            guide = self._guide_repo.get(guide_id)
        except NotFoundError:
            return
        guide.remove_assignment(tour_id)
        self._guide_repo.update(guide)
