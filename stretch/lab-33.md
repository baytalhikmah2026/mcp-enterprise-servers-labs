# Lab 33 stretch: rows that both sides may see

A row with `side = 'shared'` belongs to both companies. Advisors see it already. The two sides need one more way in,
and callers without a side must still see nothing.

A second policy does it, in a new file `infra/postgres/04-shared-rows.sql`:

```sql
DROP POLICY IF EXISTS shared_rows ON finance.figures;
CREATE POLICY shared_rows ON finance.figures FOR SELECT TO finance_reader
    USING (side = 'shared' AND current_setting('app.side', true) IN ('quillon', 'halvenwick'));

INSERT INTO finance.figures (company, period, item, amount, currency, side)
VALUES ('halvenwick', '2026-Q3', 'recall costs', 6.4, 'USD', 'shared')
ON CONFLICT DO NOTHING;
```

```bash
docker exec -i c5-postgres psql -U postgres -d larkspur < infra/postgres/04-shared-rows.sql
```

Two policies on one table are joined with **or**: a row is visible if *any* of them says yes. So a new policy can only
open doors, never close one. For a rule that must always hold, write `CREATE POLICY … AS RESTRICTIVE`. Those are
joined with **and**.

To see it, count the rows for each side:

```sql
BEGIN;
SET LOCAL ROLE finance_reader;
SELECT set_config('app.side', 'quillon', true);
SELECT company, item, amount FROM finance.figures WHERE side = 'shared';
ROLLBACK;
```

With `'quillon'` or `'halvenwick'` you get one row. With an empty side, none.
