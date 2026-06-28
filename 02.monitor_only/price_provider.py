from __future__ import annotations

import random
from typing import Protocol


class PriceProvider(Protocol):
    def get_price(self, symbol: str) -> float:
        ...


class MockPriceProvider:
    def __init__(self) -> None:
        self._last: dict[str, float] = {}

    def get_price(self, symbol: str) -> float:
        base = self._last.get(symbol)
        if base is None:
            base = random.uniform(80.0, 220.0)
        new_price = max(0.01, base + random.uniform(-1.8, 1.8))
        self._last[symbol] = new_price
        return round(new_price, 2)


class YahooPriceProvider:
    def __init__(self) -> None:
        try:
            import yfinance as yf  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "未安装 yfinance，请先执行: pip install -r requirements.txt"
            ) from exc
        self._yf = yf

    def get_price(self, symbol: str) -> float:
        ticker = self._yf.Ticker(symbol)

        # fast_info 更快，取不到时再走 history 兜底。
        fast_info = getattr(ticker, "fast_info", None)
        if fast_info:
            last_price = fast_info.get("lastPrice")
            if last_price is not None:
                return float(last_price)

        hist = ticker.history(period="1d", interval="1m")
        if hist.empty:
            raise RuntimeError(f"无法获取 {symbol} 的价格")
        return float(hist["Close"].iloc[-1])


def build_provider(name: str) -> PriceProvider:
    if name == "mock":
        return MockPriceProvider()
    if name == "yahoo":
        return YahooPriceProvider()
    raise ValueError(f"不支持的数据源: {name}")
