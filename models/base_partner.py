from abc import ABC, abstractmethod

from utils.exceptions import ValidationError
from utils.validators import validate_non_empty, validate_positive_int


class BasePartner(ABC):
    def __init__(
        self,
        id: str,
        name: str,
        price: int,
        is_available: bool = True,
    ) -> None:
        self._id = validate_non_empty(id, "Mã đối tác")
        self._name = validate_non_empty(name, "Tên đối tác")
        self._price = validate_positive_int(price, "Đơn giá dịch vụ")
        if not isinstance(is_available, bool):
            raise ValidationError("Trạng thái khả dụng phải là kiểu bool.")
        self._is_available = is_available

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = validate_non_empty(value, "Tên đối tác")

    @property
    def price(self) -> int:
        return self._price

    @price.setter
    def price(self, value: int) -> None:
        self._price = validate_positive_int(value, "Đơn giá dịch vụ")

    @property
    def is_available(self) -> bool:
        return self._is_available

    def set_available(self, available: bool) -> None:
        if not isinstance(available, bool):
            raise ValidationError("Trạng thái khả dụng phải là kiểu bool.")
        self._is_available = available

    @abstractmethod
    def calculate_cost(self, num_people: int, nights: int) -> int:
        raise NotImplementedError

    @abstractmethod
    def describe(self) -> str:
        raise NotImplementedError

    def __str__(self) -> str:
        status = "Sẵn sàng" if self._is_available else "Tạm ngưng"
        return f"[{self._id}] {self.describe()} | Giá: {self._price:,} VND | {status}"
