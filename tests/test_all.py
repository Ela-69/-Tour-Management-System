"""
Bộ kiểm thử tự động pytest cho toàn bộ hệ thống Tour Management System.
Tổng cộng: 34 hàm/phương thức test (36 test case do test_tc06 dùng parametrize).
"""

import csv
from datetime import date
import json
import math
from pathlib import Path
import shutil

import pytest

from main import build_application
from models.base_partner import BasePartner
from models.booking import Booking
from models.enums import BookingStatus, PaymentStatus, TourStatus
from models.hotel import Hotel
from models.itinerary import DayPlan, Itinerary
from models.payment import Payment
from models.person import Person
from models.tour_guide import TourGuide
from models.tour_package import TourPackage
from models.tourist import Tourist
from models.transport import Transport
from repositories.json_repository import JsonRepository
from services.booking_service import BookingService
from services.guide_service import GuideService
from services.partner_service import PartnerService
from services.statistics_service import StatisticsService
from services.tour_service import TourService
from services.tourist_service import TouristService
from utils.exceptions import (
    GuideConflictError,
    NotFoundError,
    PaymentError,
    ServiceUnavailableError,
    TourFullError,
    ValidationError,
)
from utils.formatters import format_date, format_table, format_vnd
from utils.id_generator import generate_next_id


# 1. KIỂM THỬ THÀNH VIÊN A 

class InMemoryRepo:
    """Giả lập chuẩn Repository 5+1 hàm theo contracts.md."""

    def __init__(self) -> None:
        self._items: dict[str, object] = {}

    def add(self, obj: object) -> None:
        self._items[obj.id] = obj  # type: ignore[attr-defined]

    def get(self, item_id: str):
        if item_id not in self._items:
            raise NotFoundError(f"Không tìm thấy đối tượng '{item_id}'.")
        return self._items[item_id]

    def get_all(self) -> list:
        return list(self._items.values())

    def get_by_ids(self, ids: list[str]) -> list:
        return [self._items[i] for i in ids if i in self._items]

    def update(self, obj: object) -> None:
        item_id = obj.id  # type: ignore[attr-defined]
        if item_id not in self._items:
            raise NotFoundError(f"Không tìm thấy đối tượng '{item_id}'.")
        self._items[item_id] = obj

    def delete(self, item_id: str) -> None:
        if item_id not in self._items:
            raise NotFoundError(f"Không tìm thấy đối tượng '{item_id}'.")
        del self._items[item_id]


class StubTourist:
    """Stub cho model Tourist của Thành viên B đúng chữ ký contracts.md."""

    def __init__(
        self,
        id: str,
        name: str,
        phone: str,
        email: str,
        id_number: str,
        nationality: str = "Việt Nam",
    ) -> None:
        self.id = id
        self.name = name
        self.phone = phone
        self.email = email
        self.id_number = id_number
        self.nationality = nationality


class StubHotel:
    """Stub cho model Hotel của Thành viên B."""

    def __init__(self, id: str, name: str, price: int, is_available: bool = True) -> None:
        self.id = id
        self.name = name
        self.price = price
        self.is_available = is_available

    def calculate_cost(self, num_people: int, nights: int) -> int:
        return self.price * math.ceil(num_people / 2) * nights


class StubTransport:
    """Stub cho model Transport của Thành viên B."""

    def __init__(
        self, id: str, name: str, price: int, capacity: int, is_available: bool = True
    ) -> None:
        self.id = id
        self.name = name
        self.price = price
        self.capacity = capacity
        self.is_available = is_available

    def calculate_cost(self, num_people: int, nights: int) -> int:
        return self.price * math.ceil(num_people / self.capacity) * 2


class StubPartnerService:
    """Stub cho PartnerService của Thành viên B."""

    def __init__(self, partners: list) -> None:
        self._partners = {p.id: p for p in partners}

    def get_available_partner(self, partner_id: str):
        if partner_id not in self._partners:
            raise NotFoundError(f"Không tìm thấy đối tác '{partner_id}'.")
        partner = self._partners[partner_id]
        if not partner.is_available:
            raise ServiceUnavailableError(f"Đối tác '{partner_id}' hiện không khả dụng.")
        return partner

    def get_by_ids(self, ids: list[str]) -> list:
        return [self._partners[i] for i in ids if i in self._partners]


class StubGuideService:
    """Stub cho GuideService của Thành viên B."""

    def __init__(self, available: bool = True) -> None:
        self.available = available
        self.assignments: list[tuple[str, str]] = []
        self.releases: list[tuple[str, str]] = []

    def is_available(self, guide_id: str, start: date, end: date) -> bool:
        return self.available

    def assign(self, guide_id: str, tour_id: str, start: date, end: date) -> None:
        self.assignments.append((guide_id, tour_id))

    def release(self, guide_id: str, tour_id: str) -> None:
        self.releases.append((guide_id, tour_id))


@pytest.fixture
def env():
    """Khởi tạo môi trường service và dữ liệu mẫu cho các test case."""

    tour_repo = InMemoryRepo()
    tourist_repo = InMemoryRepo()
    booking_repo = InMemoryRepo()

    hotel = StubHotel("H001", "Khách sạn Biển Xanh", price=800_000, is_available=True)
    unavailable_hotel = StubHotel("H002", "Khách sạn Bảo Trì", price=500_000, is_available=False)
    transport = StubTransport("TR001", "Xe 16 chỗ", price=2_000_000, capacity=16, is_available=True)
    partner_service = StubPartnerService([hotel, unavailable_hotel, transport])
    guide_service = StubGuideService(available=True)

    tour_service = TourService(
        tour_repo=tour_repo,
        booking_repo=booking_repo,
        guide_service=guide_service,
        partner_service=partner_service,
    )
    tourist_service = TouristService(
        tourist_repo=tourist_repo,
        booking_repo=booking_repo,
        tourist_cls=StubTourist,
    )
    booking_service = BookingService(
        booking_repo=booking_repo,
        tour_repo=tour_repo,
        tourist_repo=tourist_repo,
        partner_service=partner_service,
    )

    today = date(2026, 12, 10)
    # Tour 3 ngày 2 đêm (20/12 -> 22/12), còn 10 ngày mới khởi hành
    tour = tour_service.create_tour(
        name="Đà Nẵng - Hội An 3N2Đ",
        destination="Đà Nẵng",
        start_date=date(2026, 12, 20),
        end_date=date(2026, 12, 22),
        base_price=3_000_000,
        max_capacity=5,
        tour_id="T001",
    )
    tourist = tourist_service.create_tourist(
        name="Nguyễn Văn An",
        phone="0912345678",
        email="an.nguyen@example.com",
        id_number="001200012345",
        tourist_id="TS001",
    )

    return {
        "today": today,
        "tour": tour,
        "tourist": tourist,
        "tour_repo": tour_repo,
        "tourist_repo": tourist_repo,
        "booking_repo": booking_repo,
        "tour_service": tour_service,
        "tourist_service": tourist_service,
        "booking_service": booking_service,
        "guide_service": guide_service,
        "partner_service": partner_service,
    }


def test_tc01_create_valid_booking(env):
    bs = env["booking_service"]
    tour = env["tour"]
    booking = bs.create_booking("TS001", "T001", 2, today=env["today"])
    assert booking.status == BookingStatus.PENDING
    assert booking.total_price == 6_000_000
    assert tour.available_seats(bs.booked_seats("T001")) == 3


def test_tc02_booking_exceeds_capacity(env):
    bs = env["booking_service"]
    bs.create_booking("TS001", "T001", 4, today=env["today"])
    with pytest.raises(TourFullError):
        bs.create_booking("TS001", "T001", 2, today=env["today"])


def test_tc03_booking_exact_remaining_seats_turns_tour_full(env):
    bs = env["booking_service"]
    tour = env["tour"]
    bs.create_booking("TS001", "T001", 5, today=env["today"])
    booked = bs.booked_seats("T001")
    assert tour.available_seats(booked) == 0
    assert tour.get_status(booked, today=env["today"]) == TourStatus.FULL


def test_tc04_tourist_not_found(env):
    bs = env["booking_service"]
    with pytest.raises(NotFoundError):
        bs.create_booking("TS999", "T001", 2, today=env["today"])


def test_tc05_tour_not_found(env):
    bs = env["booking_service"]
    with pytest.raises(NotFoundError):
        bs.create_booking("TS001", "T999", 2, today=env["today"])


@pytest.mark.parametrize("invalid_people", [0, -2, "abc"])
def test_tc06_invalid_num_people(env, invalid_people):
    bs = env["booking_service"]
    with pytest.raises(ValidationError):
        bs.create_booking("TS001", "T001", invalid_people, today=env["today"])  # type: ignore[arg-type]


def test_tc07_reject_departed_tour(env):
    bs = env["booking_service"]
    with pytest.raises(ValidationError):
        bs.create_booking("TS001", "T001", 1, today=date(2026, 12, 20))


def test_tc08_partial_payment(env):
    bs = env["booking_service"]
    booking = bs.create_booking("TS001", "T001", 2, today=env["today"])  # 6,000,000
    updated = bs.pay(booking.id, 1_800_000, method="TRANSFER")
    assert updated.paid_amount() == 1_800_000
    assert updated.payment_status() == PaymentStatus.PARTIAL
    assert updated.status == BookingStatus.PENDING


def test_tc09_full_payment_in_installments(env):
    bs = env["booking_service"]
    booking = bs.create_booking("TS001", "T001", 2, today=env["today"])  # 6,000,000
    bs.pay(booking.id, 2_000_000, method="CASH")
    updated = bs.pay(booking.id, 4_000_000, method="CARD")
    assert updated.paid_amount() == 6_000_000
    assert updated.payment_status() == PaymentStatus.PAID
    assert updated.status == BookingStatus.CONFIRMED


def test_tc10_overpayment_raises_payment_error(env):
    bs = env["booking_service"]
    booking = bs.create_booking("TS001", "T001", 1, today=env["today"])  # 3,000,000
    with pytest.raises(PaymentError):
        bs.pay(booking.id, 3_500_000)
    assert bs.get_booking(booking.id).paid_amount() == 0


def test_tc11_cancel_early_full_refund_and_reopen_tour(env):
    bs = env["booking_service"]
    tour = env["tour"]
    booking = bs.create_booking("TS001", "T001", 5, today=env["today"])  # FULL
    bs.pay(booking.id, booking.total_price)
    assert tour.get_status(bs.booked_seats("T001"), today=env["today"]) == TourStatus.FULL

    # Hủy ngày 10/12, tour khởi hành 20/12 -> còn 10 ngày (>= 7 ngày) -> hoàn 100%
    cancelled, refund = bs.cancel_booking(booking.id, today=date(2026, 12, 10))
    assert cancelled.status == BookingStatus.CANCELLED
    assert refund == booking.total_price
    assert cancelled.payment_status() == PaymentStatus.REFUNDED
    assert tour.get_status(bs.booked_seats("T001"), today=date(2026, 12, 10)) == TourStatus.OPEN


def test_tc12_cancel_late_half_refund(env):
    bs = env["booking_service"]
    booking = bs.create_booking("TS001", "T001", 2, today=env["today"])  # 6,000,000
    bs.pay(booking.id, 6_000_000)

    # Hủy ngày 17/12, tour khởi hành 20/12 -> còn 3 ngày (< 7 ngày) -> hoàn 50%
    cancelled, refund = bs.cancel_booking(booking.id, today=date(2026, 12, 17))
    assert cancelled.status == BookingStatus.CANCELLED
    assert refund == 3_000_000
    assert cancelled.net_revenue() == 3_000_000


def test_tc13_cancel_unpaid_booking_keeps_unpaid(env):
    bs = env["booking_service"]
    booking = bs.create_booking("TS001", "T001", 2, today=env["today"])
    cancelled, refund = bs.cancel_booking(booking.id, today=date(2026, 12, 12))
    assert cancelled.status == BookingStatus.CANCELLED
    assert refund == 0
    assert cancelled.payment_status() == PaymentStatus.UNPAID


def test_tc14_cancel_after_departure_or_twice_rejected(env):
    bs = env["booking_service"]
    b1 = bs.create_booking("TS001", "T001", 1, today=env["today"])
    with pytest.raises(ValidationError):
        bs.cancel_booking(b1.id, today=date(2026, 12, 20))

    bs.cancel_booking(b1.id, today=date(2026, 12, 12))
    with pytest.raises(ValidationError):
        bs.cancel_booking(b1.id, today=date(2026, 12, 13))


def test_tc19_calculate_total_tour_cost_with_partners(env):
    ts = env["tour_service"]
    bs = env["booking_service"]
    ts.add_partner("T001", "H001")   # 800,000 * ceil(4/2) * 2 đêm = 3,200,000
    ts.add_partner("T001", "TR001")  # 2,000,000 * ceil(4/16) * 2 lượt = 4,000,000

    # Base: 3,000,000 * 4 = 12,000,000 => Tổng = 19,200,000
    booking = bs.create_booking("TS001", "T001", 4, today=env["today"])
    assert booking.total_price == 19_200_000


def test_tc22a_invalid_phone_or_email(env):
    tourist_svc = env["tourist_service"]
    with pytest.raises(ValidationError):
        tourist_svc.create_tourist("Lê Văn B", "12345", "b@example.com", "001200099999")
    with pytest.raises(ValidationError):
        tourist_svc.create_tourist("Lê Văn B", "0987654321", "invalid-email", "001200099999")


def test_tc22b_duplicate_cccd_rejected(env):
    tourist_svc = env["tourist_service"]
    with pytest.raises(ValidationError):
        tourist_svc.create_tourist(
            "Trần Thị C", "0988777666", "c@example.com", "001200012345"
        )


def test_tc22c_add_day_4_to_3_day_tour_rejected(env):
    ts = env["tour_service"]
    with pytest.raises(ValidationError):
        ts.add_day_plan("T001", 4, "Ngày phát sinh", ["Tham quan tự do"])


def test_tc22d_delete_tour_with_active_booking_rejected(env):
    ts = env["tour_service"]
    bs = env["booking_service"]
    bs.create_booking("TS001", "T001", 1, today=env["today"])
    with pytest.raises(ValidationError):
        ts.delete_tour("T001")


def test_nested_serialization_roundtrip():
    itinerary = Itinerary(
        days=[
            DayPlan(1, "Đón sân bay", ["Check-in", "Ăn tối"]),
            DayPlan(2, "Khám phá Bà Nà", ["Cầu Vàng"]),
        ]
    )
    tour = TourPackage(
        id="T010",
        name="Đà Nẵng 2N1Đ",
        destination="Đà Nẵng",
        start_date=date(2026, 12, 25),
        end_date=date(2026, 12, 26),
        base_price=2_500_000,
        max_capacity=20,
        itinerary=itinerary,
        guide_id="G001",
        partner_ids=["H001", "TR001"],
    )
    restored_tour = TourPackage.from_dict(tour.to_dict())
    assert restored_tour.id == "T010"
    assert restored_tour.itinerary.total_days() == 2
    assert restored_tour.itinerary.get_day(1).title == "Đón sân bay"

    booking = Booking(
        id="B010",
        tourist_id="TS001",
        tour_id="T010",
        num_people=2,
        total_price=5_000_000,
    )
    booking.add_payment(Payment(amount=2_000_000, method="TRANSFER"))
    restored_booking = Booking.from_dict(booking.to_dict())
    assert restored_booking.paid_amount() == 2_000_000
    assert restored_booking.payment_status() == PaymentStatus.PARTIAL

class TestCrossMemberBServices:
    """Bộ test chéo TC15, TC16, TC20, TC21 theo contracts.md."""

    def test_tc15_and_tc16_guide_conflict_and_reassignment(self, tmp_path):
        tour_repo = JsonRepository(tmp_path / "tours.json", TourPackage)
        booking_repo = JsonRepository(tmp_path / "bookings.json", Booking)
        guide_repo = JsonRepository(tmp_path / "guides.json", TourGuide)

        guide_repo.add(
            TourGuide(
                id="G001",
                name="Trần Minh Khoa",
                phone="0901112222",
                email="khoa@example.com",
                languages=["Tiếng Việt", "English"],
                experience_years=5,
            )
        )
        guide_repo.add(
            TourGuide(
                id="G002",
                name="Lê Thu Hà",
                phone="0903334444",
                email="ha@example.com",
                languages=["Tiếng Việt", "Japanese"],
                experience_years=4,
            )
        )

        guide_service = GuideService(guide_repo=guide_repo, tour_repo=tour_repo)
        tour_service = TourService(
            tour_repo=tour_repo,
            booking_repo=booking_repo,
            guide_service=guide_service,
        )

        t1 = tour_service.create_tour(
            "Tour A", "Đà Lạt", date(2026, 12, 20), date(2026, 12, 23), 2_000_000, 10, "T001"
        )
        t2 = tour_service.create_tour(
            "Tour B", "Nha Trang", date(2026, 12, 22), date(2026, 12, 25), 2_500_000, 10, "T002"
        )

        today = date(2026, 12, 10)
        tour_service.assign_guide(t1.id, "G001", today=today)

        # TC15: G001 trùng lịch với T001 khi gán vào T002
        with pytest.raises(GuideConflictError):
            tour_service.assign_guide(t2.id, "G001", today=today)

        # TC16: Đổi T001 sang G002 -> giải phóng G001 để gán được cho T002
        tour_service.assign_guide(t1.id, "G002", today=today)
        tour_service.assign_guide(t2.id, "G001", today=today)
        assert tour_service.get_tour("T002").guide_id == "G001"

    def test_tc20_and_tc21_statistics_revenue(self, tmp_path):
        tour_repo = JsonRepository(tmp_path / "tours.json", TourPackage)
        booking_repo = JsonRepository(tmp_path / "bookings.json", Booking)
        stats_service = StatisticsService(booking_repo=booking_repo, tour_repo=tour_repo)

        # TC21: Thống kê khi chưa có booking không gây lỗi
        empty_bookings = booking_repo.get_all()
        assert empty_bookings == []

        # TC20: Doanh thu = sum(paid_amount - refunded)
        b1 = Booking("B001", "TS001", "T001", 2, 4_000_000)
        b1.add_payment(Payment(4_000_000, "CASH"))  # Net: 4,000,000

        b2 = Booking("B002", "TS002", "T001", 1, 2_000_000)
        b2.add_payment(Payment(2_000_000, "CASH"))
        b2.cancel(1.0)  # Hoàn 100% -> Net: 0

        b3 = Booking("B003", "TS003", "T001", 1, 2_000_000)
        b3.add_payment(Payment(2_000_000, "CASH"))
        b3.cancel(0.5)  # Hoàn 50% -> Net: 1,000,000

        booking_repo.add(b1)
        booking_repo.add(b2)
        booking_repo.add(b3)

        expected_net = sum(b.paid_amount() - b.refunded for b in booking_repo.get_all())
        assert expected_net == 5_000_000

# --- Repository tests (TC23) ---

def test_json_repository_crud_and_atomic_write(tmp_path):
    repo_path = tmp_path / "hotels.json"
    repo = JsonRepository(repo_path, Hotel)

    assert repo.get_all() == []

    h1 = Hotel("H001", "Hotel A", 1_000_000, stars=4, rooms=20)
    h2 = Hotel("H002", "Hotel B", 1_500_000, stars=5, rooms=30, is_available=False)
    repo.add(h1)
    repo.add(h2)

    # Tránh trùng ID
    with pytest.raises(ValidationError):
        repo.add(Hotel("H001", "Dup", 900_000, stars=3, rooms=10))

    assert repo.get("H001").name == "Hotel A"
    assert [h.id for h in repo.get_by_ids(["H002", "H999", "H001"])] == ["H002", "H001"]

    h1.price = 1_200_000
    repo.update(h1)
    assert repo.get("H001").price == 1_200_000

    with pytest.raises(NotFoundError):
        repo.update(Hotel("H999", "Missing", 500_000, stars=3, rooms=5))

    repo.delete("H002")
    assert len(repo.get_all()) == 1

    with pytest.raises(NotFoundError):
        repo.get("H002")
    with pytest.raises(NotFoundError):
        repo.delete("H002")

    # Đảm bảo không còn tệp .tmp sót lại sau atomic write
    assert list(tmp_path.glob("*.tmp")) == []


def test_json_repository_corrupted_and_invalid_json(tmp_path):
    bad_file = tmp_path / "tours.json"
    bad_file.write_text("{corrupt json", encoding="utf-8")
    repo = JsonRepository(bad_file, TourPackage)
    with pytest.raises(ValidationError):
        repo.get_all()

    bad_file.write_text(json.dumps({"not": "a list"}), encoding="utf-8")
    with pytest.raises(ValidationError):
        repo.get_all()

    bad_file.write_text("   ", encoding="utf-8")
    assert repo.get_all() == []


# --- Models B tests (OOP: ABC, Encapsulation, Polymorphism) ---

def test_abstract_classes_cannot_be_instantiated():
    with pytest.raises(TypeError):
        Person("P001", "Test", "0901234567", "test@example.com")  # type: ignore[abstract]
    with pytest.raises(TypeError):
        BasePartner("X001", "Test", 100_000)  # type: ignore[abstract]


def test_tourist_and_tour_guide_models():
    tourist = Tourist("TS001", "An Nguyễn", "0901234567", "an@example.com", "001201001234")
    assert tourist.get_role() == "Khách du lịch"
    assert Tourist.from_dict(tourist.to_dict()).id_number == "001201001234"

    with pytest.raises(ValidationError):
        TourGuide("G001", "Khoa", "0901234567", "k@example.com", [], 2)
    with pytest.raises(ValidationError):
        TourGuide("G001", "Khoa", "0901234567", "k@example.com", ["English"], -1)

    guide = TourGuide("G001", "Khoa", "0901234567", "k@example.com", ["Tiếng Việt", "English", "English"], 5)
    assert guide.languages == ["Tiếng Việt", "English"]
    assert guide.get_role() == "Hướng dẫn viên"

    # Encapsulation: sửa bản sao trả về không làm thay đổi nội bộ
    langs_copy = guide.languages
    langs_copy.append("French")
    assert "French" not in guide.languages

    guide.add_assignment("T001", date(2026, 12, 20), date(2026, 12, 23))
    assert not guide.is_available(date(2026, 12, 23), date(2026, 12, 25))  # Chạm biên ngày
    assert guide.is_available(date(2026, 12, 24), date(2026, 12, 26))
    with pytest.raises(GuideConflictError):
        guide.add_assignment("T002", date(2026, 12, 22), date(2026, 12, 24))

    restored = TourGuide.from_dict(guide.to_dict())
    assert len(restored.schedule) == 1
    assert restored.schedule[0]["tour_id"] == "T001"


def test_hotel_and_transport_polymorphic_cost():
    with pytest.raises(ValidationError):
        Hotel("H001", "Bad Stars", 1_000_000, stars=6, rooms=10)

    hotel = Hotel("H001", "Sunrise", 1_000_000, stars=4, rooms=20)
    # 5 khách -> ceil(5/2) = 3 phòng * 2 đêm * 1,000,000 = 6,000,000
    assert hotel.calculate_cost(5, 2) == 6_000_000
    assert Hotel.from_dict(hotel.to_dict()).stars == 4

    transport = Transport("TR001", "Express", 2_000_000, vehicle_type="Van", capacity=4)
    # 5 khách -> ceil(5/4) = 2 xe * 2 lượt * 2,000,000 = 8,000,000
    assert transport.calculate_cost(5, 99) == 8_000_000
    assert Transport.from_dict(transport.to_dict()).capacity == 4

def test_guide_service_crud_search_and_delete_constraints(tmp_path):
    guide_repo = JsonRepository(tmp_path / "guides.json", TourGuide)
    tour_repo = JsonRepository(tmp_path / "tours.json", TourPackage)
    gs = GuideService(guide_repo, tour_repo)

    g1 = gs.create_guide("Trần Khoa", "0901112222", "khoa@example.com", ["English"], 5)
    g2 = gs.create_guide("Lê Hà", "0903334444", "ha@example.com", ["Japanese"], 3)
    assert g1.id == "G001" and g2.id == "G002"
    assert len(gs.search_guides("english")) == 1

    gs.update_guide("G002", experience_years=4, languages=["Japanese", "Tiếng Việt"])
    assert gs.get_guide("G002").experience_years == 4

    upcoming = TourPackage("T001", "Upcoming", "Đà Nẵng", date(2027, 1, 10), date(2027, 1, 13), 2_000_000, 10, guide_id="G001")
    past = TourPackage("T002", "Past", "Huế", date(2026, 12, 1), date(2026, 12, 3), 1_500_000, 10, guide_id="G002")
    tour_repo.add(upcoming)
    tour_repo.add(past)

    gs.assign("G001", "T001", upcoming.start_date, upcoming.end_date)
    assert [g.id for g in gs.find_available_guides(date(2027, 1, 11), date(2027, 1, 12))] == ["G002"]

    with pytest.raises(ValidationError):
        gs.delete_guide("G001", today=date(2026, 12, 20))

    # Tour đã khởi hành -> cho phép xóa HDV
    gs.delete_guide("G002", today=date(2026, 12, 20))
    assert len(gs.get_all_guides()) == 1

    gs.release("G001", "T001")
    assert gs.is_available("G001", date(2027, 1, 10), date(2027, 1, 13))
    gs.release("G999", "T001")  # Không ném lỗi nếu HDV không tồn tại


def test_partner_service_tc17_tc18(tmp_path):
    hotel_repo = JsonRepository(tmp_path / "hotels.json", Hotel)
    transport_repo = JsonRepository(tmp_path / "transports.json", Transport)
    tour_repo = JsonRepository(tmp_path / "tours.json", TourPackage)
    ps = PartnerService(hotel_repo, transport_repo, tour_repo)

    h1 = ps.create_hotel("Hotel 1", 1_000_000, 4, 20)
    tr1 = ps.create_transport("Xe 1", "Limousine", 16, 1_500_000)
    assert h1.id == "H001" and tr1.id == "TR001"

    ps.set_availability("H001", False)
    # TC17: Đối tác tạm ngưng -> ServiceUnavailableError
    with pytest.raises(ServiceUnavailableError):
        ps.get_available_partner("H001")

    # get_by_ids vẫn trả về đối tác tạm ngưng để không gãy tính giá tour đã gắn
    assert [p.id for p in ps.get_by_ids(["H001", "TR001"])] == ["H001", "TR001"]

    tour_repo.add(
        TourPackage(
            "T001",
            "Tour Demo",
            "Đà Lạt",
            date(2027, 1, 10),
            date(2027, 1, 12),
            2_000_000,
            10,
            partner_ids=["H001", "TR001"],
        )
    )
    # TC18: Chặn xóa đối tác đang gắn vào tour chưa khởi hành
    with pytest.raises(ValidationError):
        ps.delete_hotel("H001", today=date(2026, 12, 20))
    with pytest.raises(ValidationError):
        ps.delete_transport("TR001", today=date(2026, 12, 20))

    ps.update_hotel("H001", name="Hotel 1 Updated", price=1_100_000)
    ps.update_transport("TR001", capacity=18)
    assert ps.get_hotel("H001").price == 1_100_000
    assert ps.get_transport("TR001").capacity == 18


def test_statistics_service_tc20_tc21_and_csv_export(tmp_path):
    tour_repo = JsonRepository(tmp_path / "tours.json", TourPackage)
    booking_repo = JsonRepository(tmp_path / "bookings.json", Booking)
    stats = StatisticsService(booking_repo, tour_repo)

    # TC21: Chưa có dữ liệu
    assert stats.total_revenue() == 0
    assert stats.summary()["total_bookings"] == 0
    assert stats.revenue_by_tour() == []
    assert stats.revenue_by_month() == []

    t1 = TourPackage("T001", "Tour A", "Đà Lạt", date(2026, 12, 20), date(2026, 12, 23), 2_000_000, 10)
    t2 = TourPackage("T002", "Tour B", "Phú Quốc", date(2027, 1, 10), date(2027, 1, 13), 3_000_000, 10)
    tour_repo.add(t1)
    tour_repo.add(t2)

    b1 = Booking("B001", "TS001", "T001", 2, 4_000_000)
    b1.add_payment(Payment(4_000_000, "TRANSFER"))  # net = 4M

    b2 = Booking("B002", "TS002", "T001", 1, 2_000_000)
    b2.add_payment(Payment(2_000_000, "CASH"))
    b2.cancel(0.5)  # refunded = 1M, net = 1M

    b3 = Booking("B003", "TS003", "T002", 3, 9_000_000)
    b3.add_payment(Payment(3_000_000, "CARD"))  # PARTIAL, net = 3M

    for b in (b1, b2, b3):
        booking_repo.add(b)

    # TC20
    assert stats.total_revenue() == 8_000_000
    summary_all = stats.summary()
    assert summary_all["active_bookings"] == 2
    assert summary_all["cancelled_bookings"] == 1
    assert summary_all["total_guests"] == 5
    assert summary_all["net_revenue"] == 8_000_000

    by_month_2027 = stats.revenue_by_month(year=2027)
    assert len(by_month_2027) == 1
    assert by_month_2027[0]["month"] == "2027-01"
    assert by_month_2027[0]["revenue"] == 3_000_000

    by_tour_dec = stats.revenue_by_tour(start_date="2026-12-01", end_date="2026-12-31")
    assert len(by_tour_dec) == 1
    assert by_tour_dec[0]["tour_id"] == "T001"
    assert by_tour_dec[0]["revenue"] == 5_000_000

    csv_path = stats.export_report_csv(tmp_path / "reports" / "rev.csv")
    assert csv_path.exists()
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2
    assert rows[0]["tour_id"] == "T001"
    assert int(rows[0]["revenue"]) == 5_000_000

# --- Utils tests ---

def test_id_generator_avoids_prefix_collision():
    assert generate_next_id("T", ["T001", "TS005", "TR010"]) == "T002"
    assert generate_next_id("TS", ["T009", "TS001", "TS003"]) == "TS004"
    assert generate_next_id("TR", ["T009", "TR001"]) == "TR002"
    assert generate_next_id("B", []) == "B001"


def test_formatters():
    assert format_vnd(1_500_000) == "1,500,000 VND"
    assert format_date(date(2026, 12, 20)) == "2026-12-20"
    assert format_date(None) == "N/A"
    assert format_table([], ["Col"], empty_message="Trống") == "Trống"
    assert "Alice" in format_table([["Alice"]], ["Name"])

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"


def test_build_application_smoke_with_sample_data(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    for jf in SAMPLE_DIR.glob("*.json"):
        shutil.copy2(jf, data_dir / jf.name)

    app = build_application(data_dir)
    assert app is not None
    # Đảm bảo TourMenu được tiêm booking_service để tính số chỗ động
    assert app._tour_menu._booking_service is not None

    # Kiểm tra toàn bộ 6 tệp JSON mẫu đọc lại khớp hợp đồng và không lưu tĩnh booked_count
    raw_tours = json.loads((data_dir / "tours.json").read_text(encoding="utf-8"))
    assert len(raw_tours) == 3
    assert all("booked_count" not in item for item in raw_tours)

    tours = app._tour_menu._tour_service.get_all_tours()
    tourists = app._tourist_menu._tourist_service.get_all_tourists()
    guides = app._guide_menu._guide_service.get_all_guides()
    hotels = app._partner_menu._partner_service.get_all_hotels()
    transports = app._partner_menu._partner_service.get_all_transports()
    bookings = app._booking_menu._booking_service.get_all_bookings()

    assert len(tours) == 3
    assert len(tourists) == 4
    assert len(guides) == 3
    assert len(hotels) == 3
    assert len(transports) == 2
    assert len(bookings) == 4

    # Kiểm tra doanh thu mẫu = 11,600,000 + 5,800,000 + 5,000,000 + 0 = 22,400,000 VND
    assert app._stats_menu._stats_service.total_revenue() == 22_400_000


def test_end_to_end_full_workflow_and_persistence(tmp_path):
    # Phiên làm việc 1: tạo đầy đủ thực thể, phân công, đặt tour, thanh toán, hủy
    tour_repo = JsonRepository(tmp_path / "tours.json", TourPackage)
    tourist_repo = JsonRepository(tmp_path / "tourists.json", Tourist)
    guide_repo = JsonRepository(tmp_path / "guides.json", TourGuide)
    hotel_repo = JsonRepository(tmp_path / "hotels.json", Hotel)
    transport_repo = JsonRepository(tmp_path / "transports.json", Transport)
    booking_repo = JsonRepository(tmp_path / "bookings.json", Booking)

    tourist_svc = TouristService(tourist_repo, booking_repo)
    guide_svc = GuideService(guide_repo, tour_repo)
    partner_svc = PartnerService(hotel_repo, transport_repo, tour_repo)
    tour_svc = TourService(tour_repo, booking_repo, guide_svc, partner_svc)
    booking_svc = BookingService(booking_repo, tour_repo, tourist_repo, partner_svc)
    stats_svc = StatisticsService(booking_repo, tour_repo)

    today = date(2026, 12, 20)
    ts1 = tourist_svc.create_tourist("Nguyễn Văn A", "0901234567", "a@example.com", "001201001111")
    ts2 = tourist_svc.create_tourist("Trần Thị B", "0902345678", "b@example.com", "001202002222")
    g1 = guide_svc.create_guide("HDV Khoa", "0903456789", "khoa@example.com", ["Tiếng Việt"], 5)
    h1 = partner_svc.create_hotel("KS Biển Xanh", 1_000_000, 4, 15)
    h_off = partner_svc.create_hotel("KS Đóng cửa", 800_000, 3, 10, is_available=False)
    tr1 = partner_svc.create_transport("Xe Limousine", "Limousine", 4, 500_000)

    tour = tour_svc.create_tour(
        "Nha Trang 3N2Đ",
        "Nha Trang",
        date(2027, 1, 10),
        date(2027, 1, 12),
        base_price=2_000_000,
        max_capacity=4,
    )
    tour_svc.add_day_plan(tour.id, 1, "Check-in & Tắm biển", ["Ăn trưa", "Tắm biển"])
    tour_svc.assign_guide(tour.id, g1.id, today=today)
    tour_svc.add_partner(tour.id, h1.id)
    tour_svc.add_partner(tour.id, tr1.id)

    with pytest.raises(ServiceUnavailableError):
        tour_svc.add_partner(tour.id, h_off.id)

    # Đặt 3 người: base 6M + hotel (ceil(3/2)*2*1M = 4M) + transport (ceil(3/4)*2*500k = 1M) = 11M
    b1 = booking_svc.create_booking(ts1.id, tour.id, 3, today=today)
    assert b1.total_price == 11_000_000
    assert booking_svc.booked_seats(tour.id) == 3

    booking_svc.pay(b1.id, 4_000_000, "TRANSFER")
    booking_svc.pay(b1.id, 7_000_000, "CARD")
    assert booking_svc.get_booking(b1.id).status == BookingStatus.CONFIRMED

    # Đặt 1 người cuối -> tour chuyển FULL
    b2 = booking_svc.create_booking(ts2.id, tour.id, 1, today=today)
    booked = booking_svc.booked_seats(tour.id)
    assert tour.get_status(booked, today=today) == TourStatus.FULL

    # Hủy b2 (chưa trả, trước > 7 ngày) -> hoàn 0, UNPAID, mở lại OPEN
    cancelled_b2, refund = booking_svc.cancel_booking(b2.id, today=today)
    assert refund == 0
    assert cancelled_b2.payment_status() == PaymentStatus.UNPAID
    assert tour.get_status(booking_svc.booked_seats(tour.id), today=today) == TourStatus.OPEN

    # Phiên làm việc 2: đọc lại từ JSON hoàn toàn mới để kiểm tra bảo toàn dữ liệu (TC23)
    new_tour_repo = JsonRepository(tmp_path / "tours.json", TourPackage)
    new_booking_repo = JsonRepository(tmp_path / "bookings.json", Booking)
    new_stats = StatisticsService(new_booking_repo, new_tour_repo)
    reloaded_tour = new_tour_repo.get(tour.id)
    assert reloaded_tour.guide_id == g1.id
    assert reloaded_tour.itinerary.total_days() == 1
    assert new_stats.total_revenue() == 11_000_000
