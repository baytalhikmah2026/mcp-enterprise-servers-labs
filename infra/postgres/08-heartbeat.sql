-- A pulse: one row that changes every ten seconds. In the copy, it shows how old the copy is. Running this twice does no harm.
CREATE TABLE IF NOT EXISTS finance.heartbeat (
    one  boolean PRIMARY KEY DEFAULT true CHECK (one), -- so there can only be one row
    beat timestamptz NOT NULL
);
COMMENT ON TABLE finance.heartbeat IS 'The pulse of the database in the EU';
GRANT SELECT ON finance.heartbeat TO finance_reader;
