import logging
import time

from core.interfaces import IBroker, IMarketFeed, IRiskManager, IStrategy
from core.models import Order


logger = logging.getLogger(__name__)


class TradingEngine:
    def __init__(
        self,
        feed: IMarketFeed,
        strategy: IStrategy,
        risk: IRiskManager,
        broker: IBroker,
        dedupe_ttl_sec: float = 2.0,
    ) -> None:
        self.feed = feed
        self.strategy = strategy
        self.risk = risk
        self.broker = broker
        self.position_qty = 0
        self.dedupe_ttl_sec = dedupe_ttl_sec
        self._recent_orders: dict[str, float] = {}

    def _order_key(self, order: Order) -> str:
        return f"{order.symbol}|{order.side}|{order.qty}|{order.price:.4f}"

    def _cleanup_old_orders(self, now: float) -> None:
        expired = [k for k, ts in self._recent_orders.items() if now - ts > self.dedupe_ttl_sec]
        for key in expired:
            self._recent_orders.pop(key, None)

    def _is_duplicate(self, order: Order, now: float) -> bool:
        self._cleanup_old_orders(now)
        return self._order_key(order) in self._recent_orders

    def _remember_order(self, order: Order, now: float) -> None:
        self._recent_orders[self._order_key(order)] = now

    async def run(self) -> None:
        logger.info("ENGINE started")
        async for quote in self.feed.stream():
            logger.info("QUOTE %s %.4f", quote.symbol, quote.price)
            order = self.strategy.on_quote(quote, self.position_qty)
            if not order:
                continue

            now = time.time()
            if self._is_duplicate(order, now):
                logger.info("DEDUP skipped duplicate order: %s", order)
                continue

            if not self.risk.check(order, self.position_qty):
                continue

            self._remember_order(order, now)
            ok = await self.broker.place_order(order)
            if ok:
                if order.side == "BUY":
                    self.position_qty += order.qty
                else:
                    self.position_qty -= order.qty
                logger.info("FILLED position=%s", self.position_qty)
