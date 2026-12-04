PRAGMA foreign_keys = ON;
CREATE TABLE regions (region_id TEXT PRIMARY KEY NOT NULL, region_name TEXT NOT NULL);
CREATE TABLE channels (channel_id TEXT PRIMARY KEY NOT NULL, channel_name TEXT NOT NULL);
CREATE TABLE customers (
 customer_id TEXT PRIMARY KEY NOT NULL, region_id TEXT NOT NULL REFERENCES regions,
 segment TEXT NOT NULL CHECK(segment IN ('consumer','business')), created_on TEXT NOT NULL
);
CREATE TABLE products (
 product_id TEXT PRIMARY KEY NOT NULL, product_name TEXT NOT NULL, category TEXT NOT NULL,
 list_price_cents INTEGER NOT NULL CHECK(list_price_cents > 0)
);
CREATE TABLE product_costs (
 cost_id TEXT PRIMARY KEY NOT NULL, product_id TEXT NOT NULL REFERENCES products,
 valid_from TEXT NOT NULL, valid_to TEXT NOT NULL, unit_cost_cents INTEGER NOT NULL CHECK(unit_cost_cents >= 0),
 CHECK(valid_from <= valid_to)
);
CREATE TABLE promotions (
 promotion_id TEXT PRIMARY KEY NOT NULL, promotion_name TEXT NOT NULL,
 valid_from TEXT NOT NULL, valid_to TEXT NOT NULL, discount_bps INTEGER NOT NULL CHECK(discount_bps BETWEEN 0 AND 10000),
 CHECK(valid_from <= valid_to)
);
CREATE TABLE orders (
 order_id TEXT PRIMARY KEY NOT NULL, customer_id TEXT NOT NULL REFERENCES customers,
 region_id TEXT NOT NULL REFERENCES regions, channel_id TEXT NOT NULL REFERENCES channels,
 ordered_on TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('completed','cancelled')),
 currency TEXT NOT NULL CHECK(currency = 'EUR'), tax_cents INTEGER NOT NULL CHECK(tax_cents >= 0),
 shipping_cents INTEGER NOT NULL CHECK(shipping_cents >= 0)
);
CREATE TABLE order_items (
 order_item_id TEXT PRIMARY KEY NOT NULL, order_id TEXT NOT NULL REFERENCES orders,
 product_id TEXT NOT NULL REFERENCES products, cost_id TEXT NOT NULL REFERENCES product_costs,
 promotion_id TEXT REFERENCES promotions, quantity INTEGER NOT NULL CHECK(quantity > 0),
 unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents > 0),
 unit_discount_cents INTEGER NOT NULL CHECK(unit_discount_cents BETWEEN 0 AND unit_price_cents)
);
CREATE TABLE payments (
 payment_id TEXT PRIMARY KEY NOT NULL, order_id TEXT NOT NULL REFERENCES orders,
 paid_on TEXT NOT NULL, amount_cents INTEGER NOT NULL CHECK(amount_cents > 0)
);
CREATE TABLE returns (
 return_id TEXT PRIMARY KEY NOT NULL, order_item_id TEXT NOT NULL REFERENCES order_items,
 returned_on TEXT NOT NULL, refunded_on TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity > 0),
 refund_cents INTEGER NOT NULL CHECK(refund_cents >= 0), refund_tax_cents INTEGER NOT NULL CHECK(refund_tax_cents >= 0),
 restocked INTEGER NOT NULL CHECK(restocked IN (0,1)), CHECK(returned_on <= refunded_on)
);
CREATE INDEX ix_items_order ON order_items(order_id);
CREATE INDEX ix_payments_order ON payments(order_id);
CREATE INDEX ix_returns_item ON returns(order_item_id);
