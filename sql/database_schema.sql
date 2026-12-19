-- ============================================================================
-- database_schema.sql
-- Universal Normalized 3NF Relational Schema for Retail Sales Analytics (SQLite)
-- Works with EuroMart Stores as well as any user-provided retail dataset.
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS locations;
DROP TABLE IF EXISTS customers;

-- 1. Customers Table (accepts any customer segment name)
CREATE TABLE customers (
    customer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT NOT NULL,
    segment       TEXT NOT NULL,
    UNIQUE (customer_name, segment)
);

-- 2. Locations Table (accepts any region/country/state/city hierarchy)
CREATE TABLE locations (
    location_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    country       TEXT NOT NULL,
    state         TEXT NOT NULL,
    city          TEXT NOT NULL,
    region        TEXT NOT NULL,
    UNIQUE (country, state, city, region)
);

-- 3. Products Table (accepts any category/subcategory hierarchy)
CREATE TABLE products (
    product_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name  TEXT NOT NULL,
    category      TEXT NOT NULL,
    sub_category  TEXT NOT NULL,
    UNIQUE (product_name, category, sub_category)
);

-- 4. Orders Table (distinct customer orders)
CREATE TABLE orders (
    order_id      TEXT PRIMARY KEY,
    order_date    TEXT NOT NULL, -- ISO YYYY-MM-DD for SQLite strftime() functions
    ship_mode     TEXT NOT NULL,
    customer_id   INTEGER NOT NULL,
    location_id   INTEGER NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

-- 5. Order Items Fact Table (Profit, Discount, and Feedback may be NULL if absent in source data)
CREATE TABLE order_items (
    item_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id          TEXT NOT NULL,
    product_id        INTEGER NOT NULL,
    sales             REAL NOT NULL CHECK (sales > 0),
    profit            REAL,
    quantity          INTEGER NOT NULL CHECK (quantity > 0),
    discount          REAL CHECK (discount IS NULL OR (discount >= 0 AND discount <= 1)),
    feedback          INTEGER CHECK (feedback IS NULL OR feedback IN (0, 1)),
    unit_price        REAL NOT NULL,
    profit_margin_pct REAL,
    FOREIGN KEY (order_id)   REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- Analytical Indexes
CREATE INDEX idx_orders_date      ON orders(order_date);
CREATE INDEX idx_orders_location  ON orders(location_id);
CREATE INDEX idx_orders_customer  ON orders(customer_id);
CREATE INDEX idx_items_order      ON order_items(order_id);
CREATE INDEX idx_items_product    ON order_items(product_id);
CREATE INDEX idx_products_cat     ON products(category, sub_category);
CREATE INDEX idx_locations_region ON locations(region, country);
