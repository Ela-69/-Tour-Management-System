"""Bộ kiểm thử tự động pytest cho toàn bộ phần việc của Thành viên A.

Bao phủ đầy đủ các test case bắt buộc theo kế hoạch:
TC01, TC02, TC03, TC04, TC05, TC06, TC07, TC08, TC09, TC10,
TC11, TC12, TC13, TC14, TC19, TC22a, TC22b, TC22c, TC22d.
"""

from datetime import date, timedelta
import math
import pytest

from models.booking import Booking
from models.enums import BookingStatus, PaymentStatus, TourStatus
from models.itinerary import DayPlan, Itinerary
from models.payment import Payment
from models.tour_package import TourPackage
from services.booking_service import BookingService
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


# --- Lightweight In-Memory Test Doubles for Member B's Contracts ---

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
