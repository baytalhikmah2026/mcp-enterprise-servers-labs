-- The finance database of Project Larkspur. Runs once, when the volume is still empty.
-- Synthetic data for a training course. All companies, people and numbers are made up.
CREATE SCHEMA finance;

CREATE TABLE finance.figures (
    company  text NOT NULL,
    period   text NOT NULL,
    item     text NOT NULL,
    amount   numeric(10, 1) NOT NULL,
    currency text NOT NULL,
    side     text NOT NULL,
    PRIMARY KEY (company, period, item)
);
CREATE TABLE finance.batches (
    batch    text PRIMARY KEY,
    part     text NOT NULL,
    supplier text NOT NULL,
    plant    text NOT NULL,
    status   text NOT NULL,
    side     text NOT NULL
);
CREATE TABLE finance.deliveries (
    batch        text NOT NULL REFERENCES finance.batches,
    customer     text NOT NULL,
    country      text NOT NULL,
    pumps        integer NOT NULL,
    delivered_on date NOT NULL,
    side         text NOT NULL,
    PRIMARY KEY (batch, customer)
);

-- Comments travel with the tables. The AI reads them, too.
COMMENT ON TABLE finance.figures IS 'Headline figures per quarter';
COMMENT ON COLUMN finance.figures.period IS 'quarter, for example 2026-Q3';
COMMENT ON COLUMN finance.figures.amount IS 'in millions of the currency';
COMMENT ON TABLE finance.batches IS 'Batches of parts that went into infusion pumps';
COMMENT ON COLUMN finance.batches.status IS 'in use, used up, or recalled';
COMMENT ON TABLE finance.deliveries IS 'Which customer received pumps built with which batch';
COMMENT ON COLUMN finance.deliveries.side IS 'whose secret this row is: quillon, halvenwick or shared';

-- The group that may read, and nothing else. It can't sign in by itself.
CREATE ROLE finance_reader NOLOGIN;
GRANT USAGE ON SCHEMA finance TO finance_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA finance TO finance_reader;

-- The finance server's own login. Its password comes from the container's environment.
\getenv finance_password FINANCE_PASSWORD
CREATE ROLE finance_app LOGIN PASSWORD :'finance_password' IN ROLE finance_reader;
