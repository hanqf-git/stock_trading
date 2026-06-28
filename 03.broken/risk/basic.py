import logging

from core.interfaces import IRiskManager
from core.models import Order


logger = logging.getLogger(__name__)


class BasicRiskManager(IRiskManager):
    def __init__(self, max_position_qty: int, max_single_order_value: float) -> None:
        self.max_position_qty = max_position_qty
        self.max_single_order_value = max_single_order_value

    def check(self, order: Order, current_position_qty: int) -> bool:
        if order.qty * order.price > self.max_single_order_value:
            logger.warning("RISK reject: single order value too large")
            return False

        if order.side == "BUY" and current_position_qty + order.qty > self.max_position_qty:
            logger.warning("RISK reject: position limit exceeded")
            return False

        if order.side == "SELL" and order.qty > current_position_qty:
            logger.warning("RISK reject: sell > current position")
            return False

        return True
