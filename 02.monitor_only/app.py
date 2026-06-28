from __future__ import annotations

import argparse
import datetime as dt
import time

from config import Settings, WatchRule, load_settings
from price_provider import PriceProvider, build_provider


def _zone(price: float, rule: WatchRule) -> str:
    if price < rule.lower:
        return "below"
    if price > rule.upper:
        return "above"
    return "between"


def _format_ts() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Monitor:
    def __init__(self, settings: Settings, provider: PriceProvider) -> None:
        self.settings = settings
        self.provider = provider
        self.last_zone: dict[str, str] = {}

    def run_once(self) -> None:
        for rule in self.settings.watchlist:
            try:
                price = self.provider.get_price(rule.symbol)
            except Exception as exc:
                print(f"[{_format_ts()}] [ERROR] {rule.symbol}: {exc}")
                continue

            now_zone = _zone(price, rule)
            prev_zone = self.last_zone.get(rule.symbol)
            self.last_zone[rule.symbol] = now_zone

            print(f"[{_format_ts()}] {rule.symbol} price={price:.2f} zone={now_zone}")

            # 只在状态变化且处于上/下突破时提醒，避免持续刷屏。
            if now_zone != prev_zone and now_zone in {"above", "below"}:
                if now_zone == "above":
                    print(
                        f"[{_format_ts()}] [ALERT] {rule.symbol} 高于阈值: "
                        f"当前 {price:.2f} > upper {rule.upper:.2f}"
                    )
                else:
                    print(
                        f"[{_format_ts()}] [ALERT] {rule.symbol} 低于阈值: "
                        f"当前 {price:.2f} < lower {rule.lower:.2f}"
                    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="最小化股价阈值提醒系统")
    parser.add_argument(
        "--config",
        default="config.example.json",
        help="配置文件路径（JSON）",
    )
    parser.add_argument("--once", action="store_true", help="仅执行一次轮询")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = load_settings(args.config)
    provider = build_provider(settings.provider)
    monitor = Monitor(settings=settings, provider=provider)

    if args.once:
        monitor.run_once()
        return

    print(
        f"[{_format_ts()}] Monitor started. provider={settings.provider}, "
        f"interval={settings.poll_interval_sec}s"
    )
    try:
        while True:
            monitor.run_once()
            time.sleep(settings.poll_interval_sec)
    except KeyboardInterrupt:
        print(f"[{_format_ts()}] Monitor stopped.")


if __name__ == "__main__":
    main()
