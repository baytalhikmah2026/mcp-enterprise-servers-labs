-- A second group: it may delete people from the phone book, and touch nothing else. Running this twice does no harm.
SELECT 'CREATE ROLE finance_eraser NOLOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'finance_eraser') \gexec
GRANT USAGE ON SCHEMA finance TO finance_eraser;
GRANT SELECT, DELETE, MAINTAIN ON finance.contacts TO finance_eraser; -- MAINTAIN allows VACUUM

DROP POLICY IF EXISTS may_erase ON finance.contacts;
CREATE POLICY may_erase ON finance.contacts FOR ALL TO finance_eraser USING (true);
