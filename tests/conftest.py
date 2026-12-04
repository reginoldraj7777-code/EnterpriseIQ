import json
from pathlib import Path

import pytest

from enterpriseiq.contracts import Config
from enterpriseiq.sources import generate

FIXTURES = Path(__file__).parent / "fixtures"
CORRUPTIONS = json.loads((FIXTURES / "corruptions.json").read_text())


@pytest.fixture
def source(tmp_path):
    folder = tmp_path / "source"
    tables = generate(folder, Config())
    return folder, tables


@pytest.fixture
def financial_tables():
    """Hand-calculated 2-unit sale, one returned unit, split captures and cancellation."""
    return {
        "regions": [{"region_id": "R1", "region_name": "Synthetic region"}],
        "channels": [{"channel_id": "CH1", "channel_name": "Web"}],
        "customers": [{"customer_id": "C1", "region_id": "R1", "segment": "consumer", "created_on": "2025-01-01"}],
        "products": [{"product_id": "P1", "product_name": "Synthetic item", "category": "Test", "list_price_cents": 10000}],
        "product_costs": [{"cost_id": "PC1", "product_id": "P1", "valid_from": "2026-01-01", "valid_to": "2026-02-28", "unit_cost_cents": 6000}],
        "promotions": [{"promotion_id": "PR1", "promotion_name": "5%", "valid_from": "2026-01-01", "valid_to": "2026-02-28", "discount_bps": 500}],
        "orders": [
            {"order_id": "O1", "customer_id": "C1", "region_id": "R1", "channel_id": "CH1", "ordered_on": "2026-01-31", "status": "completed", "currency": "EUR", "tax_cents": 3610, "shipping_cents": 490},
            {"order_id": "O2", "customer_id": "C1", "region_id": "R1", "channel_id": "CH1", "ordered_on": "2026-02-01", "status": "cancelled", "currency": "EUR", "tax_cents": 0, "shipping_cents": 0},
        ],
        "order_items": [
            {"order_item_id": "L1", "order_id": "O1", "product_id": "P1", "cost_id": "PC1", "promotion_id": "PR1", "quantity": 2, "unit_price_cents": 10000, "unit_discount_cents": 500},
            {"order_item_id": "L2", "order_id": "O2", "product_id": "P1", "cost_id": "PC1", "promotion_id": None, "quantity": 8, "unit_price_cents": 10000, "unit_discount_cents": 0},
        ],
        "payments": [
            {"payment_id": "PAY1", "order_id": "O1", "paid_on": "2026-02-01", "amount_cents": 10000},
            {"payment_id": "PAY2", "order_id": "O1", "paid_on": "2026-02-01", "amount_cents": 13100},
        ],
        "returns": [{"return_id": "RT1", "order_item_id": "L1", "returned_on": "2026-02-05", "refunded_on": "2026-02-06", "quantity": 1, "refund_cents": 9500, "refund_tax_cents": 1805, "restocked": 1}],
    }
