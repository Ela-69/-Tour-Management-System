"""Điểm vào chương trình cho hệ thống Tour Management System.

Module này đóng vai trò Composition Root theo kiến trúc phân lớp:
    UI -> Service -> Repository -> Data (JSON)

Nhiệm vụ chính 
    1. Đảm bảo thư mục lưu trữ dữ liệu tồn tại.
    2. Khởi tạo các đối tượng Repository (tầng truy xuất dữ liệu JSON).
    3. Khởi tạo các đối tượng Service (tầng xử lý nghiệp vụ) và tiêm phụ thuộc (DI).
    4. Khởi tạo các Menu giao diện Console và chạy vòng lặp điều hướng chính.
    5. Bắt các ngoại lệ cấp cao nhất để chương trình thoát an toàn.
"""

from pathlib import Path
import sys

from models.booking import Booking
from models.hotel import Hotel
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
from ui.booking_menu import BookingMenu
from ui.guide_menu import GuideMenu
from ui.main_menu import MainMenu
from ui.partner_menu import PartnerMenu
from ui.stats_menu import StatsMenu
from ui.tour_menu import TourMenu
from ui.tourist_menu import TouristMenu
from utils.exceptions import TourManagementError

BASE_DIR: Path = Path(__file__).resolve().parent
DATA_DIR: Path = BASE_DIR / "data"


def ensure_data_directory(data_dir: Path = DATA_DIR) -> None:
    """Tạo thư mục lưu trữ dữ liệu JSON nếu chưa tồn tại."""
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "sample").mkdir(parents=True, exist_ok=True)


def build_application(data_dir: Path = DATA_DIR) -> MainMenu:
    """Khởi tạo toàn bộ cây phụ thuộc (Dependency Injection) và trả về MainMenu."""
    # 1. Tầng Repository: lưu trữ JSON cho từng thực thể độc lập
    tour_repo = JsonRepository(data_dir / "tours.json", TourPackage)
    tourist_repo = JsonRepository(data_dir / "tourists.json", Tourist)
    guide_repo = JsonRepository(data_dir / "guides.json", TourGuide)
    hotel_repo = JsonRepository(data_dir / "hotels.json", Hotel)
    transport_repo = JsonRepository(data_dir / "transports.json", Transport)
    booking_repo = JsonRepository(data_dir / "bookings.json", Booking)

    # 2. Tầng Service: xử lý nghiệp vụ & ràng buộc dữ liệu
    tourist_service = TouristService(
        tourist_repo=tourist_repo,
        booking_repo=booking_repo,
    )
    guide_service = GuideService(
        guide_repo=guide_repo,
        tour_repo=tour_repo,
    )
    partner_service = PartnerService(
        hotel_repo=hotel_repo,
        transport_repo=transport_repo,
        tour_repo=tour_repo,
    )
    tour_service = TourService(
        tour_repo=tour_repo,
        booking_repo=booking_repo,
        guide_service=guide_service,
        partner_service=partner_service,
    )
    booking_service = BookingService(
        booking_repo=booking_repo,
        tour_repo=tour_repo,
        tourist_repo=tourist_repo,
        partner_service=partner_service,
    )
    statistics_service = StatisticsService(
        booking_repo=booking_repo,
        tour_repo=tour_repo,
    )

    # 3. Tầng UI: chỉ nhận input, hiển thị bảng tabulate và bắt exception
    tour_menu = TourMenu(
        tour_service=tour_service,
        guide_service=guide_service,
        partner_service=partner_service,
        booking_service=booking_service,
    )
    booking_menu = BookingMenu(
        booking_service=booking_service,
        tour_service=tour_service,
        tourist_service=tourist_service,
    )
    tourist_menu = TouristMenu(tourist_service=tourist_service)
    guide_menu = GuideMenu(guide_service=guide_service)
    partner_menu = PartnerMenu(partner_service=partner_service)
    stats_menu = StatsMenu(statistics_service=statistics_service)

    return MainMenu(
        tour_menu=tour_menu,
        booking_menu=booking_menu,
        tourist_menu=tourist_menu,
        guide_menu=guide_menu,
        partner_menu=partner_menu,
        stats_menu=stats_menu,
    )


def main() -> None:
    """Điểm khởi chạy chính của ứng dụng Console Tour Management System."""
    try:
        ensure_data_directory(DATA_DIR)
        app = build_application(DATA_DIR)
        app.run()
    except (KeyboardInterrupt, EOFError):
        print("\nĐã thoát chương trình theo yêu cầu người dùng. Tạm biệt!")
        sys.exit(0)
    except TourManagementError as exc:
        print(f"\n[LỖI HỆ THỐNG] {exc}")
        sys.exit(1)
    except Exception as exc:
        print(f"\n[LỖI KHÔNG MONG MUỐN] Đã xảy ra sự cố: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
