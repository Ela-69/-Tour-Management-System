from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar("T")


class BaseRepository(ABC, Generic[T]):
    @abstractmethod
    def add(self, obj: T) -> None:
        raise NotImplementedError

    @abstractmethod
    def get(self, item_id: str) -> T:
        raise NotImplementedError

    @abstractmethod
    def get_all(self) -> list[T]:
        raise NotImplementedError

    @abstractmethod
    def get_by_ids(self, ids: list[str]) -> list[T]:
        raise NotImplementedError

    @abstractmethod
    def update(self, obj: T) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, item_id: str) -> None:
        raise NotImplementedError
