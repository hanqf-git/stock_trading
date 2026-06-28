from typing import Optional

from core.interfaces import IStrategy
from core.models import Order, Quote


class ThresholdStrategy(IStrategy):
    def __init__(self, symbol: str, buy_below: float, sell_above: float, lot_size: int = 100) -> None:
        self.symbol = symbol
        self.buy_below = buy_below
        self.sell_above = sell_above
        self.lot_size = lot_size

    def on_quote(self, quote: Quote, position_qty: int) -> Optional[Order]:
        if quote.symbol != self.symbol:
            return None

        if quote.price <= self.buy_below:
            return Order(self.symbol, "BUY", self.lot_size, quote.price)

        if quote.price >= self.sell_above and position_qty > 0:
            return Order(self.symbol, "SELL", position_qty, quote.price)

        return None
