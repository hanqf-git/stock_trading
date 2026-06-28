import logging

from core.interfaces import IBroker
from core.models import Order


logger = logging.getLogger(__name__)


class PaperBroker(IBroker):
    async def place_order(self, order: Order) -> bool:
        logger.info("PAPER %s %s %s @ %.4f", order.side, order.qty, order.symbol, order.price)
        return True
