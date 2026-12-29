"""Tài khoản nội bộ (phần của Thiện)"""
from app.config import Settings
from app.domain.enums import Role


def staff_accounts(settings: Settings) -> list[tuple[str, str, Role, str]]:
    """(tên đăng nhập, họ tên, vai trò, mật khẩu)"""
    return [
        ("admin", "Quản trị viên", Role.ADMIN, settings.seed_admin_password),
        ("nhanvien", "Nhân viên cửa hàng", Role.STAFF, settings.seed_staff_password),
    ]
