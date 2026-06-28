import time
from typing import AsyncIterator

import pytest

from core.engine import TradingEngine
from core.interfaces import IBroker, IMarketFeed, IRiskManager, IStrategy
from core.models import Order, Quote


class DummyFeed(IMarketFeed):
    async def stream(self) -> AsyncIterator[Quote]:
        yield Quote("AAPL", 99.0, time.time())
        yield Quote("AAPL", 99.0, time.time())
        yield Quote("AAPL", 109.0, time.time())


class DummyStrategy(IStrategy):
    def on_quote(self, quote: Quote, position_qty: int) -> Order | None:
        if quote.price <= 100:
            return Order("AAPL", "BUY", 100, quote.price)
        if quote.price >= 108 and position_qty > 0:
            return Order("AAPL", "SELL", position_qty, quote.price)
        return None


class DummyRisk(IRiskManager):
    def check(self, order: Order, current_position_qty: int) -> bool:
        return True


class SpyBroker(IBroker):
    def __init__(self) -> None:
        self.orders: list[Order] = []

    async def place_order(self, order: Order) -> bool:
        self.orders.append(order)
        return True


@pytest.mark.asyncio
async def test_engine_dedupe_and_fill() -> None:
    feed = DummyFeed()
    strategy = DummyStrategy()
    risk = DummyRisk()
    broker = SpyBroker()

    engine = TradingEngine(feed, strategy, risk, broker, dedupe_ttl_sec=60)
    await engine.run()

    assert len(broker.orders) == 2
    assert broker.orders[0].side == "BUY"
    assert broker.orders[1].side == "SELL"
    assert engine.position_qty == 0
