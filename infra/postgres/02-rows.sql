-- Rows for the finance database. Synthetic data for a training course: everything here is made up.
INSERT INTO finance.figures (company, period, item, amount, currency, side) VALUES
    ('quillon', '2025-Q4', 'revenue', 158.3, 'EUR', 'quillon'), ('quillon', '2026-Q1', 'revenue', 165.0, 'EUR', 'quillon'),
    ('quillon', '2026-Q2', 'revenue', 171.9, 'EUR', 'quillon'), ('quillon', '2026-Q3', 'revenue', 182.4, 'EUR', 'quillon'),
    ('quillon', '2025-Q4', 'research spending', 84.7, 'EUR', 'quillon'), ('quillon', '2026-Q1', 'research spending', 88.2, 'EUR', 'quillon'),
    ('quillon', '2026-Q2', 'research spending', 91.3, 'EUR', 'quillon'), ('quillon', '2026-Q3', 'research spending', 96.1, 'EUR', 'quillon'),
    ('quillon', '2025-Q4', 'operating profit', 14.9, 'EUR', 'quillon'), ('quillon', '2026-Q1', 'operating profit', 16.4, 'EUR', 'quillon'),
    ('quillon', '2026-Q2', 'operating profit', 18.2, 'EUR', 'quillon'), ('quillon', '2026-Q3', 'operating profit', 21.7, 'EUR', 'quillon'),
    ('quillon', '2025-Q4', 'cash', 486.2, 'EUR', 'quillon'), ('quillon', '2026-Q1', 'cash', 461.8, 'EUR', 'quillon'),
    ('quillon', '2026-Q2', 'cash', 437.5, 'EUR', 'quillon'), ('quillon', '2026-Q3', 'cash', 412.0, 'EUR', 'quillon'),
    ('halvenwick', '2025-Q4', 'revenue', 247.1, 'USD', 'halvenwick'), ('halvenwick', '2026-Q1', 'revenue', 250.6, 'USD', 'halvenwick'),
    ('halvenwick', '2026-Q2', 'revenue', 252.3, 'USD', 'halvenwick'), ('halvenwick', '2026-Q3', 'revenue', 248.9, 'USD', 'halvenwick'),
    ('halvenwick', '2025-Q4', 'research spending', 29.5, 'USD', 'halvenwick'), ('halvenwick', '2026-Q1', 'research spending', 30.1, 'USD', 'halvenwick'),
    ('halvenwick', '2026-Q2', 'research spending', 30.8, 'USD', 'halvenwick'), ('halvenwick', '2026-Q3', 'research spending', 31.4, 'USD', 'halvenwick'),
    ('halvenwick', '2025-Q4', 'operating profit', 34.8, 'USD', 'halvenwick'), ('halvenwick', '2026-Q1', 'operating profit', 33.9, 'USD', 'halvenwick'),
    ('halvenwick', '2026-Q2', 'operating profit', 33.1, 'USD', 'halvenwick'), ('halvenwick', '2026-Q3', 'operating profit', 29.6, 'USD', 'halvenwick'),
    ('halvenwick', '2025-Q4', 'cash', 138.4, 'USD', 'halvenwick'), ('halvenwick', '2026-Q1', 'cash', 143.7, 'USD', 'halvenwick'),
    ('halvenwick', '2026-Q2', 'cash', 149.0, 'USD', 'halvenwick'), ('halvenwick', '2026-Q3', 'cash', 155.2, 'USD', 'halvenwick');

INSERT INTO finance.batches (batch, part, supplier, plant, status, side) VALUES
    ('HV-0398', 'pressure valve', 'Corvane Valves', 'North', 'used up', 'halvenwick'),
    ('HV-0417', 'pressure valve', 'Corvane Valves', 'North', 'recalled', 'halvenwick'),
    ('HV-0422', 'pressure valve', 'Corvane Valves', 'North', 'in use', 'halvenwick');

INSERT INTO finance.deliveries (batch, customer, country, pumps, delivered_on, side) VALUES
    ('HV-0398', 'Bellmere Clinics', 'Ireland', 110, '2026-05-19', 'halvenwick'),
    ('HV-0398', 'O''Hara Infusion Center', 'United States', 45, '2026-06-02', 'halvenwick'),
    ('HV-0417', 'Bellmere Clinics', 'Ireland', 96, '2026-07-14', 'halvenwick'),
    ('HV-0417', 'Norrvik Care Homes', 'Norway', 140, '2026-07-21', 'halvenwick'),
    ('HV-0417', 'Rueda Hospital Group', 'Spain', 62, '2026-07-28', 'halvenwick'),
    ('HV-0422', 'O''Hara Infusion Center', 'United States', 38, '2026-08-27', 'halvenwick');
