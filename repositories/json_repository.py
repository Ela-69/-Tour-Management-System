import json
import os
from pathlib import Path
import tempfile
from typing import Any, Generic, TypeVar

from repositories.base_repository import BaseRepository
from utils.exceptions import NotFoundError, ValidationError

T = TypeVar("T")


class JsonRepository(BaseRepository[T], Generic[T]):
    def __init__(self, file_path: Path | str, model_cls: type[T]) -> None:
        self._file_path = Path(file_path)
        self._model_cls = model_cls

    def _load(self) -> list[T]:
        if not self._file_path.exists():
            return []
        try:
            raw = self._file_path.read_text(encoding="utf-8").strip()
            if not raw:
                return []
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValidationError(
                f"Tệp dữ liệu '{self._file_path.name}' bị hỏng cú pháp JSON (dòng {exc.lineno})."
            ) from exc
        if not isinstance(data, list):
            raise ValidationError(
                f"Cấu trúc tệp '{self._file_path.name}' không hợp lệ (yêu cầu mảng JSON)."
            )
        return [self._model_cls.from_dict(item) for item in data]  # type: ignore[attr-defined]

    def _save(self, items: list[T]) -> None:
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        payload: list[dict[str, Any]] = [item.to_dict() for item in items]  # type: ignore[attr-defined]
        # Atomic write: ghi ra tệp tạm cùng thư mục rồi đổi tên để tránh hỏng file khi ngắt đột ngột
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self._file_path.parent,
                delete=False,
                suffix=".tmp",
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
                json.dump(payload, tmp_file, ensure_ascii=False, indent=2)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_path, self._file_path)
        except Exception:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise

    def add(self, obj: T) -> None:
        items = self._load()
        obj_id = obj.id  # type: ignore[attr-defined]
        if any(item.id == obj_id for item in items):  # type: ignore[attr-defined]
            raise ValidationError(f"Mã '{obj_id}' đã tồn tại trong {self._file_path.name}.")
        items.append(obj)
        self._save(items)

    def get(self, item_id: str) -> T:
        for item in self._load():
            if item.id == item_id:  # type: ignore[attr-defined]
                return item
        raise NotFoundError(f"Không tìm thấy mã '{item_id}'.")

    def get_all(self) -> list[T]:
        return self._load()

    def get_by_ids(self, ids: list[str]) -> list[T]:
        lookup = {item.id: item for item in self._load()}  # type: ignore[attr-defined]
        return [lookup[item_id] for item_id in ids if item_id in lookup]

    def update(self, obj: T) -> None:
        items = self._load()
        obj_id = obj.id  # type: ignore[attr-defined]
        for idx, item in enumerate(items):
            if item.id == obj_id:  # type: ignore[attr-defined]
                items[idx] = obj
                self._save(items)
                return
        raise NotFoundError(f"Không tìm thấy mã '{obj_id}' để cập nhật.")

    def delete(self, item_id: str) -> None:
        items = self._load()
        filtered = [item for item in items if item.id != item_id]  # type: ignore[attr-defined]
        if len(filtered) == len(items):
            raise NotFoundError(f"Không tìm thấy mã '{item_id}' để xóa.")
        self._save(filtered)
