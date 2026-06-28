import time
import random
import re
import argparse
import codecs
from datetime import datetime
from typing import Iterable, Optional

import requests


# ---------- 模拟数据源配置 ----------
MOCK_BASE_PRICES = {
    "AAPL": 180.0,
    "MSFT": 380.0,
    "GOOGL": 140.0,
    "AMZN": 180.0,
    "TSLA": 250.0,
    "NVDA": 480.0,
    "600519": 1700.0,   # 茅台
    "000001": 12.0,     # 平安银行
    "600036": 35.0,     # 招商银行
    "00700": 350.0,     # 腾讯控股
}


class MockDataSource:
    """本地模拟数据源，支持带趋势的随机游走。"""

    def __init__(self, volatility: float = 0.015, seed: Optional[int] = None):
        self.volatility = volatility
        self.prices: dict[str, float] = {}
        if seed is not None:
            random.seed(seed)

    def get_price(self, symbol: str) -> float:
        base = MOCK_BASE_PRICES.get(symbol.upper(), 100.0)
        prev = self.prices.get(symbol, base)
        # 随机游走 + 均值回归
        drift = (base - prev) * 0.05
        noise = random.gauss(0, self.volatility * base)
        new_price = prev + drift + noise
        new_price = max(base * 0.5, min(base * 2.0, new_price))
        self.prices[symbol] = new_price
        return round(new_price, 2)


# 全局模拟数据源实例
_mock_ds: Optional[MockDataSource] = None


def _get_mock_ds() -> MockDataSource:
    global _mock_ds
    if _mock_ds is None:
        _mock_ds = MockDataSource(volatility=0.015)
    return _mock_ds


# ---------- 国内数据源1：新浪财经 ----------
def _to_sina_symbol(symbol: str) -> str:
    """将标准代码转换为新浪格式（沪深加后缀，港美原样）。"""
    sym = symbol.strip().upper()
    # 已是新浪格式
    if sym.endswith((".SH", ".SZ", ".HK", ".US")):
        return sym.lower()
    # A股
    if sym.startswith(("6", "5")) and len(sym) <= 6:
        return f"{sym.lower()}.sh"
    if sym.startswith(("0", "3", "4")) and len(sym) <= 6:
        return f"{sym.lower()}.sz"
    # 创业板
    if sym.startswith("300") and len(sym) <= 6:
        return f"{sym.lower()}.sz"
    # 科创板
    if sym.startswith("688") and len(sym) <= 6:
        return f"{sym.lower()}.sh"
    # 默认当美股处理
    return sym.lower()


def fetch_price_sina(symbol: str) -> float:
    """通过新浪财经接口获取实时价格（支持沪深、港股、美股）。"""
    sina_sym = _to_sina_symbol(symbol)
    url = f"http://hq.sinajs.cn/list={sina_sym}"
    headers = {
        "Referer": "http://finance.sina.com.cn",
        "User-Agent": "Mozilla/5.0",
    }
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    # 新浪返回 GBK 编码
    text = response.content.decode("gbk")
    # 解析 "var hq_str_xxx=\"...\";"
    m = re.search(r'"([^"]+)"', text)
    if not m or not m.group(1).strip():
        raise RuntimeError(f"no data for {symbol} (sina)")
    fields = m.group(1).split(",")
    if len(fields) < 4:
        raise RuntimeError(f"invalid data for {symbol}: {fields}")
    price_str = fields[3].strip()
    if not price_str or price_str == "0.00":
        raise RuntimeError(f"price zero for {symbol}")
    return float(price_str)


# ---------- 国内数据源2：腾讯财经（美股支持更好） ----------
def _to_tencent_symbol(symbol: str) -> str:
    """将标准代码转换为腾讯财经格式。"""
    sym = symbol.strip().upper()
    # 已是腾讯格式
    if sym.startswith(("us_", "hk_", "sh_", "sz_")):
        return sym.lower()
    # A股上证
    if sym.startswith(("6", "5")) and len(sym) <= 6:
        return f"sh{sym.lower()}"
    # A股深证/创业板/科创板
    if sym.startswith(("0", "3", "4", "688")) and len(sym) <= 6:
        return f"sz{sym.lower()}"
    # 默认当美股处理（腾讯用 us_ 前缀）
    return f"us_{sym.lower()}"


def fetch_price_tencent(symbol: str) -> float:
    """通过腾讯财经接口获取实时价格（支持沪深、港股、美股）。"""
    tencent_sym = _to_tencent_symbol(symbol)
    url = f"https://qt.gtimg.cn/q={tencent_sym}"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    text = response.text.strip()
    if not text or text == "no data":
        raise RuntimeError(f"no data for {symbol} (tencent)")
    # 腾讯返回格式: v_pvjclvC="1~2~3~4~5~6~7~8~9~10~11~12~13~14~15"
    m = re.search(r'"([^"]+)"', text)
    if not m or not m.group(1).strip():
        raise RuntimeError(f"no data for {symbol} (tencent)")
    fields = m.group(1).split("~")
    if len(fields) < 4:
        raise RuntimeError(f"invalid data for {symbol}: {fields}")
    price_str = fields[3].strip()
    if not price_str or price_str in {"0", "0.00", "--"}:
        raise RuntimeError(f"price zero for {symbol}")
    return float(price_str)


# ---------- 备选数据源：Yahoo Finance CSV ----------
def fetch_price_yahoo(symbol: str) -> float:
    """Fetch price via Yahoo Finance CSV endpoint (no auth required)."""
    url = f"https://query1.finance.yahoo.com/v7/finance/download/{symbol}?period1=0&period2=9999999999&interval=1d&events=history&includeAdjustedClose=true"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()
    lines = [l.strip() for l in response.text.splitlines() if l.strip()]
    if len(lines) < 2:
        raise RuntimeError(f"no data for {symbol}")
    parts = lines[-1].split(",")
    if len(parts) < 5 or parts[4] == "null":
        raise RuntimeError(f"invalid data for {symbol}")
    return float(parts[4])


# ---------- 主入口：按优先级尝试各数据源 ----------
def fetch_price(symbol: str, use_mock: bool = False) -> float:
    """按优先级尝试：腾讯财经 → 新浪财经 → Yahoo → 模拟价格。"""
    if use_mock:
        return _get_mock_ds().get_price(symbol)
    # 1. 腾讯财经（国内最快，美股支持好）
    try:
        return fetch_price_tencent(symbol)
    except Exception as tencent_err:
        print(f"  [WARN] Tencent failed for {symbol}: {tencent_err}")
    # 2. 新浪财经（沪深支持好）
    try:
        return fetch_price_sina(symbol)
    except Exception as sina_err:
        print(f"  [WARN] Sina failed for {symbol}: {sina_err}")
    # 3. Yahoo Finance CSV
    try:
        return fetch_price_yahoo(symbol)
    except Exception as yahoo_err:
        print(f"  [WARN] Yahoo failed for {symbol}: {yahoo_err}")
    # 4. 本地模拟（保底）
    print(f"  [INFO] Using mock price for {symbol}")
    return _get_mock_ds().get_price(symbol)


def monitor(symbols: Iterable[str], threshold: float = 0.03, interval: int = 30, use_mock: bool = False) -> None:
    last_prices: dict[str, float] = {}

    while True:
        for symbol in symbols:
            try:
                price = fetch_price(symbol, use_mock=use_mock)
                previous = last_prices.get(symbol, price)
                change = (price - previous) / previous if previous else 0.0

                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                mode_tag = "[MOCK]" if use_mock else ""
                print(f"[{now}] {mode_tag} {symbol} price={price:.2f} change={change:.2%}")

                if abs(change) >= threshold:
                    print(f"ALERT: {symbol} moved {change:.2%} since last check")

                last_prices[symbol] = price
            except Exception as exc:
                print(f"[{symbol}] error: {exc}")

        time.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stock Price Monitor")
    parser.add_argument("--symbols", nargs="+", default=["AAPL", "MSFT"], help="Stock symbols to monitor")
    parser.add_argument("--threshold", type=float, default=0.02, help="Alert threshold (e.g. 0.02 = 2%%)")
    parser.add_argument("--interval", type=int, default=60, help="Polling interval in seconds")
    parser.add_argument("--mock", action="store_true", help="Use mock data source (no network required)")
    args = parser.parse_args()

    print(f"Starting monitor: symbols={args.symbols}, threshold={args.threshold}, interval={args.interval}s, mock={args.mock}")
    monitor(args.symbols, threshold=args.threshold, interval=args.interval, use_mock=args.mock)
