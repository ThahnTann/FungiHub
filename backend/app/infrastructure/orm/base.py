"""Phần dùng chung cho các bảng"""
from sqlalchemy import Enum, MetaData
from sqlalchemy.orm import registry

metadata = MetaData(naming_convention={
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
})
mapper = registry(metadata=metadata)


def enum_column(enum_class) -> Enum:
    """Lưu enum thành chuỗi ngắn để đổi DB nào cũng chạy được"""
    return Enum(enum_class, native_enum=False, length=20, create_constraint=False)
