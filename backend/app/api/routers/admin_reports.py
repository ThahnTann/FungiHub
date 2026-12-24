"""API thống kê doanh thu (chỉ ADMIN)"""
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import ReportServiceDep, require_role
from app.domain.enums import Role

router = APIRouter(prefix="/api/admin", tags=["Quản trị: thống kê"], dependencies=[Depends(require_role(Role.ADMIN))])


@router.get("/reports/overview")
def overview(reports: ReportServiceDep) -> dict:
    return reports.overview()


@router.get("/reports/revenue")
def revenue(reports: ReportServiceDep, days: Annotated[int, Query(ge=1, le=366)] = 7) -> dict:
    return reports.revenue(days)
