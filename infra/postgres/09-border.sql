-- What may cross the border to the copy in the US, as infra/regions/border.toml says. Only for the database in the EU.
-- Running this twice does no harm.
SET client_min_messages = warning;
INSERT INTO finance.heartbeat (beat) VALUES (now()) ON CONFLICT DO NOTHING;

DROP PUBLICATION IF EXISTS us_copy;
CREATE PUBLICATION us_copy FOR TABLE
    finance.figures WHERE (company = 'halvenwick'),
    finance.batches,
    finance.deliveries,
    finance.heartbeat;

-- Two logins with one job each. scripts/second_site.sh gives them their passwords; without one, nobody can use them.
SELECT 'CREATE ROLE us_replicator' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'us_replicator') \gexec
SELECT 'CREATE ROLE pacemaker' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'pacemaker') \gexec
-- The first one fetches the copy. Our row rules would show it nothing at all, so it stands above them ...
ALTER ROLE us_replicator LOGIN REPLICATION BYPASSRLS CONNECTION LIMIT 10;
GRANT USAGE ON SCHEMA finance TO us_replicator, pacemaker;
-- ... and that's why it may only read these four tables. The phone book isn't one of them.
GRANT SELECT ON finance.figures, finance.batches, finance.deliveries, finance.heartbeat TO us_replicator;
-- The second one keeps the pulse going.
ALTER ROLE pacemaker LOGIN CONNECTION LIMIT 2;
GRANT SELECT, UPDATE ON finance.heartbeat TO pacemaker;
