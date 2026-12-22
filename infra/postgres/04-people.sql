-- The people at the customers. Synthetic data: nobody here exists. Running this twice does no harm.
-- person_id is a random number. Everywhere else we write the number, and only this table knows the name.
CREATE TABLE IF NOT EXISTS finance.contacts (
    person_id text PRIMARY KEY,
    customer  text NOT NULL,
    name      text NOT NULL,
    email     text NOT NULL,
    phone     text NOT NULL,
    side      text NOT NULL
);
COMMENT ON TABLE finance.contacts IS 'Whom to call at a customer. Personal data';
GRANT SELECT ON finance.contacts TO finance_reader;

INSERT INTO finance.contacts (person_id, customer, name, email, phone, side) VALUES
    ('P-3f9a', 'Norrvik Care Homes', 'Femke Oosterdijk', 'femke.oosterdijk@example.com', '+47 555 01 423', 'halvenwick'),
    ('P-7c21', 'Bellmere Clinics', 'Aoife Brannigan', 'aoife.brannigan@example.com', '+353 1 555 0142', 'halvenwick'),
    ('P-b40e', 'Rueda Hospital Group', 'Joaquim Serrat', 'joaquim.serrat@example.com', '+34 555 010 188', 'halvenwick'),
    ('P-5d18', 'O''Hara Infusion Center', 'Dolores Whitcombe', 'dolores.whitcombe@example.com', '+1 555 010 0177', 'halvenwick')
ON CONFLICT (person_id) DO NOTHING;

ALTER TABLE finance.contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE finance.contacts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS own_side ON finance.contacts;
CREATE POLICY own_side ON finance.contacts FOR SELECT TO finance_reader
    USING (current_setting('app.side', true) IN ('advisor', side));
