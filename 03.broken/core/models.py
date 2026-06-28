from dataclasses import dataclass


@dataclass
class Quote:
    symbol: str
    price: float
    ts: float


@dataclass
class Order:
    symbol: str
    side: str
    qty: int
    price: float
