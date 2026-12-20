from datetime import date
from typing import Any

from models.base_partner import BasePartner
from models.hotel import Hotel
from models.transport import Transport
from utils.exceptions import NotFoundError, ServiceUnavailableError, ValidationError
from utils.id_generator import generate_next_id


class PartnerService:
    def __init__(self, hotel_repo: Any, transport_repo: Any, tour_repo: Any) -> None:
        self._hotel_repo = hotel_repo
        self._transport_repo = transport_repo
        self._tour_repo = tour_repo

    def _find_partner(self, partner_id: str) -> tuple[BasePartner, Any]:
        for repo in (self._hotel_repo, self._transport_repo):
            try:
                return repo.get(partner_id), repo
            except NotFoundError:
                continue
        raise NotFoundError(f"Không tìm thấy đối tác '{partner_id}'.")

    def _ensure_not_in_upcoming_tours(self, partner_id: str, today: date | None = None) -> None:
        current_date = today if today is not None else date.today()
        active_tours = [
            t.id
            for t in self._tour_repo.get_all()
            if partner_id in t.partner_ids and current_date < t.start_date
        ]
        if active_tours:
            raise ValidationError(
                f"Không thể xóa đối tác '{partner_id}' vì đang gắn vào tour chưa khởi hành: "
                f"{', '.join(active_tours)}."
            )

    def get_partner(self, partner_id: str) -> BasePartner:
        partner, _ = self._find_partner(partner_id)
        return partner

    def get_available_partner(self, partner_id: str) -> BasePartner:
        partner = self.get_partner(partner_id)
        if not partner.is_available:
            raise ServiceUnavailableError(f"Đối tác '{partner_id}' hiện không khả dụng.")
        return partner

    def get_by_ids(self, partner_ids: list[str]) -> list[BasePartner]:
        # Trả về cả đối tác tạm ngưng để không làm gãy việc tính giá tour đã gắn từ trước
        lookup: dict[str, BasePartner] = {
            p.id: p
            for p in (*self._hotel_repo.get_all(), *self._transport_repo.get_all())
        }
        return [lookup[pid] for pid in partner_ids if pid in lookup]

    def set_availability(self, partner_id: str, is_available: bool) -> BasePartner:
        partner, repo = self._find_partner(partner_id)
        partner.set_available(is_available)
        repo.update(partner)
        return partner

    def create_hotel(
        self,
        name: str,
        price: int,
        stars: int,
        rooms: int,
        is_available: bool = True,
        hotel_id: str | None = None,
    ) -> Hotel:
        new_id = hotel_id or generate_next_id("H", (h.id for h in self._hotel_repo.get_all()))
        hotel = Hotel(
            id=new_id,
            name=name,
            price=price,
            stars=stars,
            rooms=rooms,
            is_available=is_available,
        )
        self._hotel_repo.add(hotel)
        return hotel

    def get_hotel(self, hotel_id: str) -> Hotel:
        return self._hotel_repo.get(hotel_id)

    def get_all_hotels(self) -> list[Hotel]:
        return self._hotel_repo.get_all()

    def update_hotel(
        self,
        hotel_id: str,
        name: str | None = None,
        price: int | None = None,
        stars: int | None = None,
        rooms: int | None = None,
        is_available: bool | None = None,
    ) -> Hotel:
        hotel = self._hotel_repo.get(hotel_id)
        if name is not None:
            hotel.name = name
        if price is not None:
            hotel.price = price
        if stars is not None:
            hotel.stars = stars
        if rooms is not None:
            hotel.rooms = rooms
        if is_available is not None:
            hotel.set_available(is_available)
        self._hotel_repo.update(hotel)
        return hotel

    def delete_hotel(self, hotel_id: str, today: date | None = None) -> None:
        self._hotel_repo.get(hotel_id)
        self._ensure_not_in_upcoming_tours(hotel_id, today=today)
        self._hotel_repo.delete(hotel_id)

    def create_transport(
        self,
        name: str,
        vehicle_type: str,
        capacity: int,
        price: int,
        is_available: bool = True,
        transport_id: str | None = None,
    ) -> Transport:
        new_id = transport_id or generate_next_id(
            "TR", (t.id for t in self._transport_repo.get_all())
        )
        transport = Transport(
            id=new_id,
            name=name,
            price=price,
            vehicle_type=vehicle_type,
            capacity=capacity,
            is_available=is_available,
        )
        self._transport_repo.add(transport)
        return transport

    def get_transport(self, transport_id: str) -> Transport:
        return self._transport_repo.get(transport_id)

    def get_all_transports(self) -> list[Transport]:
        return self._transport_repo.get_all()

    def update_transport(
        self,
        transport_id: str,
        name: str | None = None,
        vehicle_type: str | None = None,
        capacity: int | None = None,
        price: int | None = None,
        is_available: bool | None = None,
    ) -> Transport:
        transport = self._transport_repo.get(transport_id)
        if name is not None:
            transport.name = name
        if vehicle_type is not None:
            transport.vehicle_type = vehicle_type
        if capacity is not None:
            transport.capacity = capacity
        if price is not None:
            transport.price = price
        if is_available is not None:
            transport.set_available(is_available)
        self._transport_repo.update(transport)
        return transport

    def delete_transport(self, transport_id: str, today: date | None = None) -> None:
        self._transport_repo.get(transport_id)
        self._ensure_not_in_upcoming_tours(transport_id, today=today)
        self._transport_repo.delete(transport_id)
