import asyncio
import logging

from dotenv import load_dotenv

from adapters.broker.paper_broker import PaperBroker
from adapters.market.alpaca_ws import AlpacaWsFeed
from adapters.market.mock_feed import MockFeed
from config import Settings
from core.engine import TradingEngine
from core.logging_setup import setup_logging
from risk.basic import BasicRiskManager
from strategy.threshold import ThresholdStrategy


async def main() -> None:
    load_dotenv()
    settings = Settings()

    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    setup_logging(log_file=settings.log_file, level=level)

    if settings.market_mode == "alpaca":
        feed = AlpacaWsFeed(
            symbol=settings.symbol,
            api_key=settings.alpaca_key,
            api_secret=settings.alpaca_secret,
            use_iex=settings.alpaca_use_iex,
        )
    else:
        feed = MockFeed(
            symbol=settings.symbol,
            prices=[105, 103, 99, 99, 98, 101, 107, 110, 108],
            interval_sec=0.2,
        )

    strategy = ThresholdStrategy(
        symbol=settings.symbol,
        buy_below=settings.buy_below,
        sell_above=settings.sell_above,
        lot_size=settings.lot_size,
    )
    risk = BasicRiskManager(
        max_position_qty=settings.max_position_qty,
        max_single_order_value=settings.max_single_order_value,
    )
    broker = PaperBroker()

    engine = TradingEngine(feed, strategy, risk, broker, dedupe_ttl_sec=2.0)
    await engine.run()


if __name__ == "__main__":
    asyncio.run(main())