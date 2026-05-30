from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class OrderRequest:
    market: str
    symbol: str
    side: str
    quantity: float
    order_type: str = "market"


class PaperBroker:
    def submit_order(self, order: OrderRequest) -> dict:
        return {
            "mode": "paper",
            "accepted": True,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "order": order.__dict__,
        }
