from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional

from core.models import Order, Quote


class IMarketFeed(ABC):
    @abstractmethod
    async def stream(self) -> AsyncIterator[Quote]:
        raise NotImplementedError


class IStrategy(ABC):
    @abstractmethod
    def on_quote(self, quote: Quote, position_qty: int) -> Optional[Order]:
        raise NotImplementedError


class IRiskManager(ABC):
    @abstractmethod
    def check(self, order: Order, current_position_qty: int) -> bool:
        raise NotImplementedError


class IBroker(ABC):
    @abstractmethod
    async def place_order(self, order: Order) -> bool:
        raise NotImplementedError
