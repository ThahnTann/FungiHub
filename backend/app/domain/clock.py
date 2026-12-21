"""Thời gian dùng chung"""
from datetime import date, datetime, timedelta, timezone

VN_TZ = timezone(timedelta(hours=7))


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_vn(moment: datetime) -> datetime:
    return moment.replace(tzinfo=timezone.utc).astimezone(VN_TZ)


def today_vn() -> date:
    return datetime.now(VN_TZ).date()