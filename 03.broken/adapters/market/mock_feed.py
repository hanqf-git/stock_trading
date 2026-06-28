import asyncio
import time
from typing import AsyncIterator

from core.interfaces import IMarketFeed
from core.models import Quote


class MockFeed(IMarketFeed):
    def __init__(self, symbol: str, prices: list[float], interval_sec: float = 0.3) -> None:
        self.symbol = symbol
        self.prices = prices
        self.interval_sec = interval_sec

    async def stream(self) -> AsyncIterator[Quote]:
        for price in self.prices:
            yield Quote(symbol=self.symbol, price=price, ts=time.time())
            await asyncio.sleep(self.interval_sec)
