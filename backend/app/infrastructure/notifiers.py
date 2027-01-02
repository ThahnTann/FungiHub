"""Các kênh thông báo đơn hàng (Observer)"""
import logging

from app.application.ports import OrderEvent, OrderObserver
from app.domain.order import Order

logger = logging.getLogger("fungihub.orders")


class LogNotifier(OrderObserver):
    """Ghi nhật ký"""

    def notify(self, event: OrderEvent, order: Order) -> None:
        logger.info("%s code=%s status=%s total=%s channel=%s",
                    event.value, order.code, order.status.value, order.total, order.channel.value)


class EmailNotifier(OrderObserver):
    """Bản đồ án: chỉ giả lập gửi email bằng cách ghi log"""

    def notify(self, event: OrderEvent, order: Order) -> None:
        if event is OrderEvent.CREATED:
            logger.info("[email giả lập] Báo cửa hàng có đơn mới %s", order.code)
