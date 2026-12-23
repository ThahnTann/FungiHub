"""Kiểu dữ liệu dùng chung cho các DTO"""
from datetime import datetime
from typing import Annotated, Generic, TypeVar

from pydantic import AfterValidator, BaseModel, ConfigDict, PlainSerializer

T = TypeVar("T")

# DB lưu giờ UTC không kèm múi giờ, nên khi trả JSON phải thêm "Z" để trình duyệt hiểu đúng
UtcDatetime = Annotated[datetime, PlainSerializer(lambda value: value.isoformat() + "Z", return_type=str)]


def _safe_image(value: str) -> str:
    if value and not value.startswith(("images/", "https://")):
        raise ValueError("Ảnh phải nằm trong thư mục images/ hoặc là địa chỉ https://")
    return value


ImagePath = Annotated[str, AfterValidator(_safe_image)]


class Dto(BaseModel):
    """DTO đọc được thẳng từ đối tượng domain (from_attributes)"""
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)


class Page(Dto, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
