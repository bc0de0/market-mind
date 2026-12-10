-- Reference schema and seed data for the "Market-mind" table.
-- PostgreSQL version of the SQLite script (SERIAL replaces AUTOINCREMENT).

CREATE TABLE IF NOT EXISTS "Market-mind" (
    id            SERIAL PRIMARY KEY,
    Name          TEXT,
    Ticker        TEXT,
    Traded_at     TEXT,
    Last_traded   TEXT,
    Trading_vol   INTEGER,
    Issue_date    TEXT,
    Current_price REAL,
    Last_closing  REAL,
    Price         REAL
);

INSERT INTO "Market-mind"
(Name, Ticker, Traded_at, Last_traded, Trading_vol,
 Issue_date, Current_price, Last_closing, Price)
VALUES
('Reliance Industries', 'RELIANCE', 'NSE', '2026-12-09 10:30:00', 1500000, '1977-11-08', 1250.50, 1245.00, 1250.50),
('Tata Consultancy Services', 'TCS', 'NSE', '2026-12-09 10:35:00', 850000, '2004-08-25', 3450.75, 3420.50, 3450.75),
('Infosys', 'INFY', 'NSE', '2026-12-09 10:40:00', 1200000, '1993-06-14', 1850.25, 1835.00, 1850.25),
('HDFC Bank', 'HDFCBANK', 'NSE', '2026-12-09 10:45:00', 2100000, '1995-05-19', 1650.80, 1640.25, 1650.80),
('ICICI Bank', 'ICICIBANK', 'NSE', '2026-12-09 10:50:00', 1750000, '1997-09-17', 1120.60, 1115.40, 1120.60),
('Wipro', 'WIPRO', 'NSE', '2026-12-09 10:55:00', 950000, '1946-12-29', 550.35, 545.20, 550.35),
('Bharti Airtel', 'BHARTIARTL', 'NSE', '2026-12-09 11:00:00', 1350000, '2002-02-18', 1450.90, 1440.75, 1450.90),
('State Bank of India', 'SBIN', 'NSE', '2026-12-09 11:05:00', 2500000, '1955-07-01', 820.45, 815.30, 820.45),
('ITC Limited', 'ITC', 'NSE', '2026-12-09 11:10:00', 1800000, '1910-08-24', 475.60, 470.25, 475.60),
('Larsen & Toubro', 'LT', 'NSE', '2026-12-09 11:15:00', 720000, '1950-02-07', 3650.25, 3625.80, 3650.25);

SELECT * FROM "Market-mind";
