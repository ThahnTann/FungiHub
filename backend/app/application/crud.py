"""Thao tác thêm/sửa/xóa dùng chung cho các service quản trị"""
from app.domain.exceptions import NotFoundError
from app.domain.repositories import UnitOfWork


class CrudService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    @staticmethod
    def _get(repository, entity_id: int, label: str):
        entity = repository.get(entity_id)
        if entity is None:
            raise NotFoundError(f"Không tìm thấy {label} này.")
        return entity

    def _save(self, repository, entity_class, values: dict, entity_id: int | None, label: str):
        """Chưa có id thì tạo mới, có id thì sửa"""
        if entity_id is None:
            entity = entity_class(**values)
            repository.add(entity)
        else:
            entity = self._get(repository, entity_id, label)
            for name, value in values.items():
                setattr(entity, name, value)
        self.uow.commit()
        return entity

    def _delete(self, repository, entity_id: int, label: str) -> None:
        repository.delete(self._get(repository, entity_id, label))
        self.uow.commit()  # còn nơi khác đang dùng thì DB chặn lại, trả về lỗi 409
