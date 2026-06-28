from core.models import Quote
from strategy.threshold import ThresholdStrategy


def test_buy_signal() -> None:
    strategy = ThresholdStrategy("AAPL", buy_below=100, sell_above=108, lot_size=100)
    order = strategy.on_quote(Quote("AAPL", 99, 0), position_qty=0)
    assert order is not None
    assert order.side == "BUY"
    assert order.qty == 100


def test_sell_signal() -> None:
    strategy = ThresholdStrategy("AAPL", buy_below=100, sell_above=108, lot_size=100)
    order = strategy.on_quote(Quote("AAPL", 109, 0), position_qty=200)
    assert order is not None
    assert order.side == "SELL"
    assert order.qty == 200
