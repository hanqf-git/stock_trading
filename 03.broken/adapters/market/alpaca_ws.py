import asyncio
import json
import logging
import time
from typing import AsyncIterator

import websockets

from core.interfaces import IMarketFeed
from core.models import Quote


logger = logging.getLogger(__name__)


class AlpacaWsFeed(IMarketFeed):
    def __init__(self, symbol: str, api_key: str, api_secret: str, use_iex: bool = True) -> None:
        self.symbol = symbol
        self.api_key = api_key
        self.api_secret = api_secret
        self.url = "wss://stream.data.alpaca.markets/v2/iex" if use_iex else "wss://stream.data.alpaca.markets/v2/sip"

    async def stream(self) -> AsyncIterator[Quote]:
        backoff = 1
        max_backoff = 30

        while True:
            try:
                logger.info("WS connecting: %s", self.url)
                async with websockets.connect(self.url, ping_interval=20, ping_timeout=20) as ws:
                    await ws.send(
                        json.dumps(
                            {
                                "action": "auth",
                                "key": self.api_key,
                                "secret": self.api_secret,
                            }
                        )
                    )
                    await ws.send(
                        json.dumps(
                            {
                                "action": "subscribe",
                                "quotes": [self.symbol],
                            }
                        )
                    )
                    logger.info("WS subscribed quotes=%s", self.symbol)
                    backoff = 1

                    while True:
                        raw = await ws.recv()
                        events = json.loads(raw)
                        if not isinstance(events, list):
                            continue

                        for event in events:
                            if event.get("T") != "q" or event.get("S") != self.symbol:
                                continue
                            bid_price = event.get("bp")
                            ask_price = event.get("ap")
                            if bid_price is None or ask_price is None:
                                continue
                            mid = (float(bid_price) + float(ask_price)) / 2.0
                            yield Quote(symbol=self.symbol, price=mid, ts=time.time())

            except Exception as ex:
                logger.exception("WS error, reconnect in %ss: %s", backoff, ex)
                await asyncio.sleep(backoff)
                backoff = min(max_backoff, backoff * 2)
