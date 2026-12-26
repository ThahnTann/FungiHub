"""Phần chung của mọi repository: lấy theo id, thêm, xóa, liệt kê"""
from sqlalchemy import select
from sqlalchemy.orm import Session


class SqlRepository:
    entity: type  # lớp con khai báo

    def __init__(self, session: Session, entity: type | None = None):
        self.session = session
        self.entity = entity or self.entity

    def get(self, entity_id):
        return self.session.get(self.entity, entity_id)

    def add(self, entity) -> None:
        self.session.add(entity)

    def delete(self, entity) -> None:
        self.session.delete(entity)

    def list_all(self) -> list:
        return list(self.session.scalars(select(self.entity).order_by(self.entity.id)))
