from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class WatchRule:
    symbol: str
    lower: float
    upper: float


@dataclass(frozen=True)
class Settings:
    provider: str
    poll_interval_sec: float
    watchlist: list[WatchRule]


def _to_rule(raw: dict[str, Any]) -> WatchRule:
    symbol = str(raw["symbol"]).upper().strip()
    lower = float(raw["lower"])
    upper = float(raw["upper"])
    if not symbol:
        raise ValueError("symbol 不能为空")
    if lower >= upper:
        raise ValueError(f"{symbol} 的 lower 必须小于 upper")
    return WatchRule(symbol=symbol, lower=lower, upper=upper)


def load_settings(config_path: str | Path) -> Settings:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))
    provider = str(data.get("provider", "mock")).strip().lower()
    if provider not in {"mock", "yahoo"}:
        raise ValueError("provider 仅支持 mock 或 yahoo")

    poll_interval_sec = float(data.get("poll_interval_sec", 5.0))
    if poll_interval_sec <= 0:
        raise ValueError("poll_interval_sec 必须大于 0")

    raw_watchlist = data.get("watchlist", [])
    if not isinstance(raw_watchlist, list) or not raw_watchlist:
        raise ValueError("watchlist 不能为空")

    watchlist = [_to_rule(item) for item in raw_watchlist]
    return Settings(provider=provider, poll_interval_sec=poll_interval_sec, watchlist=watchlist)
