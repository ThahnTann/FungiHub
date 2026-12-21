"""Lỗi nghiệp vụ"""


class DomainError(Exception):
    title = "Lỗi nghiệp vụ"

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class ValidationError(DomainError):
    title = "Dữ liệu không hợp lệ"


class NotFoundError(DomainError):
    title = "Không tìm thấy"


class ConflictError(DomainError):
    title = "Dữ liệu bị xung đột"


class OutOfStockError(ConflictError):
    title = "Hết hàng"


class PriceChangedError(ConflictError):
    title = "Giá đã thay đổi"


class InvalidTransitionError(DomainError):
    title = "Không thể chuyển trạng thái"


class AuthenticationError(DomainError):
    title = "Chưa đăng nhập"


class PermissionDeniedError(DomainError):
    title = "Không có quyền"


class TooManyRequestsError(DomainError):
    title = "Thao tác quá nhanh"