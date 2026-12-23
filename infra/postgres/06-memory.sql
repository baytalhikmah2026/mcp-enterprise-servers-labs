-- What the assistant remembers. Every row belongs to one person, and only they can see it. Running this twice does no harm.
SET client_min_messages = warning;
CREATE SCHEMA IF NOT EXISTS memory;
CREATE TABLE IF NOT EXISTS memory.items (
    owner      text NOT NULL,               -- who it belongs to: from the token, never from an argument
    topic      text NOT NULL,
    text       text NOT NULL CHECK (length(text) <= 2000),
    source     text NOT NULL,               -- the program that saved it
    run_id     text,                        -- the question that it came from
    updated_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    PRIMARY KEY (owner, topic)
);
COMMENT ON TABLE memory.items IS 'Short notes of the AI assistant, each with an end date';

-- A group of its own. It can read and write memories, and it sees nothing of the finance tables.
SELECT 'CREATE ROLE memory_writer NOLOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'memory_writer') \gexec
GRANT USAGE ON SCHEMA memory TO memory_writer;
GRANT SELECT, INSERT, UPDATE, DELETE ON memory.items TO memory_writer;

-- The memory server says who is asking: it sets app.owner at the start of every transaction.
ALTER TABLE memory.items ENABLE ROW LEVEL SECURITY;
ALTER TABLE memory.items FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS own_memories ON memory.items;
CREATE POLICY own_memories ON memory.items FOR ALL TO memory_writer
    USING (owner = current_setting('app.owner', true))
    WITH CHECK (owner = current_setting('app.owner', true));

-- What has expired is thrown away, whoever it belonged to. The group can't see those rows, only call this one function.
CREATE OR REPLACE FUNCTION memory.tidy_up() RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = ''
    AS 'DELETE FROM memory.items WHERE expires_at < now()';
REVOKE ALL ON FUNCTION memory.tidy_up() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION memory.tidy_up() TO memory_writer;

-- The eraser from Lab 48 finds and deletes a person's number in all memories.
GRANT USAGE ON SCHEMA memory TO finance_eraser;
GRANT SELECT, DELETE, MAINTAIN ON memory.items TO finance_eraser;
DROP POLICY IF EXISTS may_erase ON memory.items;
CREATE POLICY may_erase ON memory.items FOR ALL TO finance_eraser USING (true);
