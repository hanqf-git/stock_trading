import os
from dataclasses import dataclass


@dataclass
class Settings:
    symbol: str = os.getenv("SYMBOL", "AAPL")
    buy_below: float = float(os.getenv("BUY_BELOW", "100"))
    sell_above: float = float(os.getenv("SELL_ABOVE", "108"))
    lot_size: int = int(os.getenv("LOT_SIZE", "100"))
    max_position_qty: int = int(os.getenv("MAX_POSITION_QTY", "300"))
    max_single_order_value: float = float(os.getenv("MAX_SINGLE_ORDER_VALUE", "15000"))

    market_mode: str = os.getenv("MARKET_MODE", "mock")
    alpaca_key: str = os.getenv("ALPACA_API_KEY", "")
    alpaca_secret: str = os.getenv("ALPACA_API_SECRET", "")
    alpaca_use_iex: bool = os.getenv("ALPACA_USE_IEX", "true").lower() == "true"

    log_file: str = os.getenv("LOG_FILE", "logs/trader.log")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
