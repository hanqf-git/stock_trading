from core.models import Order
from risk.basic import BasicRiskManager


def test_reject_large_order_value() -> None:
    risk = BasicRiskManager(max_position_qty=300, max_single_order_value=1000)
    assert not risk.check(Order("AAPL", "BUY", 100, 20), current_position_qty=0)


def test_reject_sell_over_position() -> None:
    risk = BasicRiskManager(max_position_qty=300, max_single_order_value=100000)
    assert not risk.check(Order("AAPL", "SELL", 200, 20), current_position_qty=100)


def test_accept_normal_order() -> None:
    risk = BasicRiskManager(max_position_qty=300, max_single_order_value=100000)
    assert risk.check(Order("AAPL", "BUY", 100, 20), current_position_qty=100)
