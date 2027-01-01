"""API quản lý nhân viên và xem danh sách khách hàng (chỉ ADMIN)"""
from fastapi import APIRouter

from app.api.deps import CurrentAdmin, HasherDep, UowDep
from app.application.auth_service import validate_password
from app.application.dto.users import CustomerOut, StaffIn, StaffOut, StaffUpdateIn
from app.domain.enums import Role
from app.domain.exceptions import ConflictError, NotFoundError, ValidationError
from app.domain.receiver import validate_name
from app.domain.users import StaffUser

router = APIRouter(prefix="/api/admin", tags=["Quản trị: tài khoản"])


@router.get("/customers")
def list_customers(_admin: CurrentAdmin, uow: UowDep) -> list[CustomerOut]:
    return [CustomerOut.model_validate(c) for c in uow.customers.list_all()]


@router.get("/staff")
def list_staff(_admin: CurrentAdmin, uow: UowDep) -> list[StaffOut]:
    return [StaffOut.model_validate(s) for s in uow.staff.list_all()]


def ensure_staff_role(role: Role) -> Role:
    if role is Role.CUSTOMER:
        raise ValidationError("Vai trò phải là ADMIN hoặc STAFF.")
    return role


@router.post("/staff", status_code=201)
def create_staff(data: StaffIn, _admin: CurrentAdmin, uow: UowDep, hasher: HasherDep) -> StaffOut:
    if uow.staff.get_by_username(data.username):
        raise ConflictError("Tên đăng nhập này đã có người dùng.")
    staff = StaffUser(
        username=data.username, full_name=validate_name(data.full_name),
        password_hash=hasher.hash(validate_password(data.password)), role=ensure_staff_role(data.role),
    )
    uow.staff.add(staff)
    uow.commit()
    return StaffOut.model_validate(staff)


@router.put("/staff/{staff_id}")
def update_staff(
    staff_id: int, data: StaffUpdateIn, admin: CurrentAdmin, uow: UowDep, hasher: HasherDep,
) -> StaffOut:
    staff = uow.staff.get(staff_id)
    if staff is None:
        raise NotFoundError("Không tìm thấy nhân viên này.")
    if staff.id == admin.id and (not data.is_active or data.role is not Role.ADMIN):
        raise ValidationError("Bạn không thể tự khóa hoặc tự hạ quyền tài khoản của mình.")
    staff.full_name = validate_name(data.full_name)
    staff.role = ensure_staff_role(data.role)
    staff.is_active = data.is_active
    if data.password:
        staff.password_hash = hasher.hash(validate_password(data.password))
    if data.password or not data.is_active:
        uow.refresh_tokens.revoke_all(Role.ADMIN, staff.id)
        uow.refresh_tokens.revoke_all(Role.STAFF, staff.id)
    uow.commit()
    return StaffOut.model_validate(staff)
