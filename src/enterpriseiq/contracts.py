"""Single source of truth for CSV fields, types, nullability, keys and relations."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class Field:
    kind: str = "text"
    nullable: bool = False
    minimum: int | None = None
    choices: tuple[str, ...] = ()
    reference: str | None = None


def key(reference: str | None = None, nullable: bool = False) -> Field:
    return Field(nullable=nullable, reference=reference)


def money(minimum: int = 0) -> Field:
    return Field("int", minimum=minimum)


SCHEMA: dict[str, dict[str, Field]] = {
    "regions": {"region_id": key(), "region_name": Field()},
    "channels": {"channel_id": key(), "channel_name": Field()},
    "customers": {
        "customer_id": key(), "region_id": key("regions"),
        "segment": Field(choices=("consumer", "business")), "created_on": Field("date"),
    },
    "products": {
        "product_id": key(), "product_name": Field(), "category": Field(),
        "list_price_cents": money(1),
    },
    "product_costs": {
        "cost_id": key(), "product_id": key("products"),
        "valid_from": Field("date"), "valid_to": Field("date"), "unit_cost_cents": money(),
    },
    "promotions": {
        "promotion_id": key(), "promotion_name": Field(),
        "valid_from": Field("date"), "valid_to": Field("date"), "discount_bps": money(),
    },
    "orders": {
        "order_id": key(), "customer_id": key("customers"), "region_id": key("regions"),
        "channel_id": key("channels"), "ordered_on": Field("date"),
        "status": Field(choices=("completed", "cancelled")),
        "currency": Field(choices=("EUR",)), "tax_cents": money(), "shipping_cents": money(),
    },
    "order_items": {
        "order_item_id": key(), "order_id": key("orders"), "product_id": key("products"),
        "cost_id": key("product_costs"), "promotion_id": key("promotions", nullable=True),
        "quantity": money(1), "unit_price_cents": money(1), "unit_discount_cents": money(),
    },
    "payments": {
        "payment_id": key(), "order_id": key("orders"), "paid_on": Field("date"),
        "amount_cents": money(1),
    },
    "returns": {
        "return_id": key(), "order_item_id": key("order_items"),
        "returned_on": Field("date"), "refunded_on": Field("date"), "quantity": money(1),
        "refund_cents": money(), "refund_tax_cents": money(),
        "restocked": Field("int", choices=("0", "1")),
    },
}


@dataclass(frozen=True)
class Config:
    seed: int = 42
    as_of_date: str = "2026-03-15"
    currency: str = "EUR"
    tax_bps: int = 1900
    baseline_orders: int = 120
    comparison_orders: int = 180

    def __post_init__(self) -> None:
        for name in ("seed", "tax_bps", "baseline_orders", "comparison_orders"):
            if type(getattr(self, name)) is not int:
                raise ValueError(f"{name} must be an integer")
        if self.currency != "EUR" or not 0 <= self.tax_bps <= 10000:
            raise ValueError("E1 supports EUR and tax_bps from 0 to 10000")
        if min(self.baseline_orders, self.comparison_orders) < 1:
            raise ValueError("Order counts must be positive")
        if date.fromisoformat(self.as_of_date) < date(2026, 3, 15):
            raise ValueError("E1 as_of_date must cover all scenario events (2026-03-15 or later)")


def read_config(path: Path) -> Config:
    with path.open("rb") as handle:
        return Config(**tomllib.load(handle))


def rate_amount(cents: int, basis_points: int) -> int:
    """Round nonnegative EUR cents half up, at the per-unit grain."""
    return (cents * basis_points + 5000) // 10000
