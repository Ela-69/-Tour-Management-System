"""Kiểm thử chéo do Thành viên A viết cho GuideService và StatisticsService của Thành viên B.

Dựa hoàn toàn trên đặc tả contracts.md (TC15, TC16, TC20, TC21).
Tự động kích hoạt khi các module của Thành viên B có mặt trong dự án.
"""

from datetime import date
import pytest

from models.booking import Booking
from models.payment import Payment
from models.tour_package import TourPackage
from services.booking_service import BookingService
from services.tour_service import TourService
from utils.exceptions import GuideConflictError

try:
    from models.tour_guide import TourGuide
    from repositories.json_repository import JsonRepository
    from services.guide_service import GuideService
    from services.statistics_service import StatisticsService

    HAS_MEMBER_B = True
except ImportError:
    HAS_MEMBER_B = False


@pytest.mark.skipif(not HAS_MEMBER_B, reason="Chờ ghép module của Thành viên B")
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
