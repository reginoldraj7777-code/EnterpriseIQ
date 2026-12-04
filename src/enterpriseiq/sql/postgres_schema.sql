-- E2 raw schema. Explicit PostgreSQL DATE/BIGINT types; no SQLite emulation.
CREATE TABLE IF NOT EXISTS ingestion_runs (
 load_id UUID PRIMARY KEY, loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
 source_hashes JSONB NOT NULL, config JSONB NOT NULL, row_counts JSONB NOT NULL,
 synthetic BOOLEAN NOT NULL CHECK(synthetic)
);
CREATE TABLE IF NOT EXISTS regions (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),region_id TEXT PRIMARY KEY NOT NULL, region_name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS channels (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),channel_id TEXT PRIMARY KEY NOT NULL, channel_name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS customers (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),
 customer_id TEXT PRIMARY KEY NOT NULL, region_id TEXT NOT NULL REFERENCES regions,
 segment TEXT NOT NULL CHECK(segment IN ('consumer','business')), created_on DATE NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),
 product_id TEXT PRIMARY KEY NOT NULL, product_name TEXT NOT NULL, category TEXT NOT NULL,
 list_price_cents BIGINT NOT NULL CHECK(list_price_cents > 0)
);
CREATE TABLE IF NOT EXISTS product_costs (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),
 cost_id TEXT PRIMARY KEY NOT NULL, product_id TEXT NOT NULL REFERENCES products,
 valid_from DATE NOT NULL, valid_to DATE NOT NULL, unit_cost_cents BIGINT NOT NULL CHECK(unit_cost_cents >= 0),
 CHECK(valid_from <= valid_to)
);
CREATE TABLE IF NOT EXISTS promotions (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),
 promotion_id TEXT PRIMARY KEY NOT NULL, promotion_name TEXT NOT NULL,
 valid_from DATE NOT NULL, valid_to DATE NOT NULL, discount_bps BIGINT NOT NULL CHECK(discount_bps BETWEEN 0 AND 10000),
 CHECK(valid_from <= valid_to)
);
CREATE TABLE IF NOT EXISTS orders (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),
 order_id TEXT PRIMARY KEY NOT NULL, customer_id TEXT NOT NULL REFERENCES customers,
 region_id TEXT NOT NULL REFERENCES regions, channel_id TEXT NOT NULL REFERENCES channels,
 ordered_on DATE NOT NULL, status TEXT NOT NULL CHECK(status IN ('completed','cancelled')),
 currency TEXT NOT NULL CHECK(currency = 'EUR'), tax_cents BIGINT NOT NULL CHECK(tax_cents >= 0),
 shipping_cents BIGINT NOT NULL CHECK(shipping_cents >= 0)
);
CREATE TABLE IF NOT EXISTS order_items (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),
 order_item_id TEXT PRIMARY KEY NOT NULL, order_id TEXT NOT NULL REFERENCES orders,
 product_id TEXT NOT NULL REFERENCES products, cost_id TEXT NOT NULL REFERENCES product_costs,
 promotion_id TEXT REFERENCES promotions, quantity BIGINT NOT NULL CHECK(quantity > 0),
 unit_price_cents BIGINT NOT NULL CHECK(unit_price_cents > 0),
 unit_discount_cents BIGINT NOT NULL CHECK(unit_discount_cents BETWEEN 0 AND unit_price_cents)
);
CREATE TABLE IF NOT EXISTS payments (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),
 payment_id TEXT PRIMARY KEY NOT NULL, order_id TEXT NOT NULL REFERENCES orders,
 paid_on DATE NOT NULL, amount_cents BIGINT NOT NULL CHECK(amount_cents > 0)
);
CREATE TABLE IF NOT EXISTS returns (
 _load_id UUID NOT NULL REFERENCES ingestion_runs(load_id), _source_row BIGINT NOT NULL CHECK(_source_row >= 2),
 return_id TEXT PRIMARY KEY NOT NULL, order_item_id TEXT NOT NULL REFERENCES order_items,
 returned_on DATE NOT NULL, refunded_on DATE NOT NULL, quantity BIGINT NOT NULL CHECK(quantity > 0),
 refund_cents BIGINT NOT NULL CHECK(refund_cents >= 0), refund_tax_cents BIGINT NOT NULL CHECK(refund_tax_cents >= 0),
 restocked BIGINT NOT NULL CHECK(restocked IN (0,1)), CHECK(returned_on <= refunded_on)
);
CREATE INDEX IF NOT EXISTS ix_items_order ON order_items(order_id);
CREATE INDEX IF NOT EXISTS ix_payments_order ON payments(order_id);
CREATE INDEX IF NOT EXISTS ix_returns_item ON returns(order_item_id);
