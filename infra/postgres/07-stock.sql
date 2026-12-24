-- Halvenwick's warehouse: what is there, what has moved, and who has reserved something. Running this twice does no harm.
SET client_min_messages = warning;
CREATE SCHEMA IF NOT EXISTS stock;
CREATE TABLE IF NOT EXISTS stock.items (
    item      text PRIMARY KEY,
    about     text NOT NULL,
    on_hand   integer NOT NULL CHECK (on_hand >= 0),
    reserved  integer NOT NULL DEFAULT 0 CHECK (reserved BETWEEN 0 AND on_hand), -- nobody can promise more than there is
    lead_days integer NOT NULL                                                   -- how long new ones take to arrive
);
CREATE TABLE IF NOT EXISTS stock.sold (
    item    text NOT NULL REFERENCES stock.items,
    sold_on date NOT NULL,
    pieces  integer NOT NULL CHECK (pieces > 0),
    PRIMARY KEY (item, sold_on)
);
CREATE TABLE IF NOT EXISTS stock.orders (
    order_key text PRIMARY KEY,               -- chosen by the caller; the same key is the same order, for ever
    item      text NOT NULL REFERENCES stock.items,
    clinic    text NOT NULL,
    pieces    integer NOT NULL CHECK (pieces > 0),
    ordered_by text NOT NULL,                 -- from the token, never from an argument
    ordered_at timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE stock.orders IS 'Reservations. A row in here has already been taken off the free stock';

INSERT INTO stock.items (item, about, on_hand, lead_days) VALUES
    ('infusion-pump', 'Infusion pump, ready to ship', 100, 21),
    ('pressure-valve', 'Pressure valve, checked twice since August', 900, 30),
    ('tubing-set', 'Sterile tubing for one treatment', 5200, 7)
ON CONFLICT DO NOTHING;
INSERT INTO stock.sold (item, sold_on, pieces)
    SELECT item, day::date, pieces
    FROM generate_series('2026-08-01'::date, '2026-08-30', '1 day') AS day,
         (VALUES ('infusion-pump', 6), ('pressure-valve', 12), ('tubing-set', 260)) AS usual (item, pieces)
ON CONFLICT DO NOTHING;

-- A group of its own. It may reserve and note orders. It can't change what's on the shelf, and it can't delete anything.
SELECT 'CREATE ROLE stock_keeper NOLOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'stock_keeper') \gexec
GRANT USAGE ON SCHEMA stock TO stock_keeper;
GRANT SELECT ON stock.items, stock.sold, stock.orders TO stock_keeper;
GRANT INSERT ON stock.orders TO stock_keeper;
GRANT UPDATE (reserved) ON stock.items TO stock_keeper;
