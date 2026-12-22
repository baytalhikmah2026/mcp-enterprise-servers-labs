-- Every row belongs to a side, and a caller only sees the rows of their own side. Running this twice does no harm.
-- The finance server says who is asking: it sets app.side at the start of every transaction.
ALTER TABLE finance.figures ENABLE ROW LEVEL SECURITY;
ALTER TABLE finance.batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE finance.deliveries ENABLE ROW LEVEL SECURITY;

-- Without this line, the owner of a table would still see everything.
ALTER TABLE finance.figures FORCE ROW LEVEL SECURITY;
ALTER TABLE finance.batches FORCE ROW LEVEL SECURITY;
ALTER TABLE finance.deliveries FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS own_side ON finance.figures;
DROP POLICY IF EXISTS own_side ON finance.batches;
DROP POLICY IF EXISTS own_side ON finance.deliveries;

-- Advisors see both sides. Everybody else sees the rows that carry their own side, and nobody without a side sees any.
CREATE POLICY own_side ON finance.figures FOR SELECT TO finance_reader
    USING (current_setting('app.side', true) IN ('advisor', side));
CREATE POLICY own_side ON finance.batches FOR SELECT TO finance_reader
    USING (current_setting('app.side', true) IN ('advisor', side));
CREATE POLICY own_side ON finance.deliveries FOR SELECT TO finance_reader
    USING (current_setting('app.side', true) IN ('advisor', side));
