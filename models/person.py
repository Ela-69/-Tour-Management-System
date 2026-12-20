from abc import ABC, abstractmethod

from utils.validators import validate_email, validate_non_empty, validate_phone


class Person(ABC):
    def __init__(self, id: str, name: str, phone: str, email: str) -> None:
        self._id = validate_non_empty(id, "Mã định danh")
        self._name = validate_non_empty(name, "Họ tên")
        self._phone = validate_phone(phone)
        self._email = validate_email(email)

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = validate_non_empty(value, "Họ tên")

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = validate_phone(value)

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._email = validate_email(value)

    @abstractmethod
    def get_role(self) -> str:
        raise NotImplementedError

    def __str__(self) -> str:
        return f"[{self._id}] {self._name} ({self.get_role()}) | SĐT: {self._phone} | Email: {self._email}"
