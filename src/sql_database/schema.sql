-- PostgreSQL Schema for Knowledge Graph Experiment
-- This schema mirrors the Knowledge Graph structure in relational format

-- ============================================================
-- DROP EXISTING TABLES (in reverse dependency order)
-- ============================================================

DROP TABLE IF EXISTS narrative_sections CASCADE;
DROP TABLE IF EXISTS executives CASCADE;
DROP TABLE IF EXISTS financials CASCADE;
DROP TABLE IF EXISTS filings CASCADE;
DROP TABLE IF EXISTS periods CASCADE;
DROP TABLE IF EXISTS companies CASCADE;

-- ============================================================
-- TABLE DEFINITIONS
-- ============================================================

-- Companies table
CREATE TABLE companies (
    company_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    ticker VARCHAR(10) NOT NULL,
    cik VARCHAR(20) NOT NULL,
    UNIQUE (ticker),
    UNIQUE (cik)
);

CREATE INDEX idx_companies_name ON companies(name);
CREATE INDEX idx_companies_ticker ON companies(ticker);

-- Periods table
CREATE TABLE periods (
    period_id VARCHAR(50) PRIMARY KEY,
    year INTEGER NOT NULL,
    quarter VARCHAR(10),
    start_date DATE,
    end_date DATE
);

CREATE INDEX idx_periods_year ON periods(year);
CREATE INDEX idx_periods_quarter ON periods(quarter);

-- Filings table
CREATE TABLE filings (
    filing_id UUID PRIMARY KEY,
    company_id VARCHAR(20) NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    filing_type VARCHAR(10) NOT NULL,
    filing_date DATE NOT NULL,
    fiscal_year INTEGER NOT NULL,
    fiscal_period VARCHAR(10),
    accession_number VARCHAR(50),
    source_url TEXT
);

CREATE INDEX idx_filings_company ON filings(company_id);
CREATE INDEX idx_filings_date ON filings(filing_date);
CREATE INDEX idx_filings_fiscal_year ON filings(fiscal_year);
CREATE INDEX idx_filings_type ON filings(filing_type);

-- Financials table (financial metrics)
CREATE TABLE financials (
    metric_id UUID PRIMARY KEY,
    filing_id UUID NOT NULL REFERENCES filings(filing_id) ON DELETE CASCADE,
    period_id VARCHAR(50) NOT NULL REFERENCES periods(period_id) ON DELETE CASCADE,
    metric_name VARCHAR(100) NOT NULL,
    value NUMERIC(20, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL DEFAULT 'USD',
    scale VARCHAR(50),
    context TEXT
);

CREATE INDEX idx_financials_filing ON financials(filing_id);
CREATE INDEX idx_financials_period ON financials(period_id);
CREATE INDEX idx_financials_metric_name ON financials(metric_name);
CREATE INDEX idx_financials_value ON financials(value);

-- Executives table
CREATE TABLE executives (
    executive_id UUID PRIMARY KEY,
    company_id VARCHAR(20) NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    filing_id UUID NOT NULL REFERENCES filings(filing_id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    role VARCHAR(255) NOT NULL,
    start_date DATE
);

CREATE INDEX idx_executives_company ON executives(company_id);
CREATE INDEX idx_executives_filing ON executives(filing_id);
CREATE INDEX idx_executives_name ON executives(name);
CREATE INDEX idx_executives_role ON executives(role);

-- Narrative sections table
CREATE TABLE narrative_sections (
    section_id UUID PRIMARY KEY,
    filing_id UUID NOT NULL REFERENCES filings(filing_id) ON DELETE CASCADE,
    section_name VARCHAR(255) NOT NULL,
    section_number VARCHAR(50),
    text TEXT NOT NULL,
    word_count INTEGER
);

CREATE INDEX idx_narratives_filing ON narrative_sections(filing_id);
CREATE INDEX idx_narratives_section_name ON narrative_sections(section_name);
CREATE INDEX idx_narratives_section_number ON narrative_sections(section_number);

-- Create full-text search index on narrative text (PostgreSQL specific)
CREATE INDEX idx_narratives_text_search ON narrative_sections
USING gin(to_tsvector('english', text));

-- ============================================================
-- USEFUL VIEWS
-- ============================================================

-- View: Company with filing counts
CREATE OR REPLACE VIEW company_filing_summary AS
SELECT
    c.company_id,
    c.name,
    c.ticker,
    COUNT(DISTINCT f.filing_id) as total_filings,
    MIN(f.filing_date) as first_filing_date,
    MAX(f.filing_date) as latest_filing_date
FROM companies c
LEFT JOIN filings f ON c.company_id = f.company_id
GROUP BY c.company_id, c.name, c.ticker;

-- View: Financial metrics with company context
CREATE OR REPLACE VIEW financial_metrics_view AS
SELECT
    c.name as company_name,
    c.ticker,
    f.filing_date,
    f.fiscal_year,
    p.period_id,
    p.year as period_year,
    p.quarter,
    fm.metric_name,
    fm.value,
    fm.unit,
    fm.scale
FROM financials fm
JOIN filings f ON fm.filing_id = f.filing_id
JOIN companies c ON f.company_id = c.company_id
JOIN periods p ON fm.period_id = p.period_id
ORDER BY c.ticker, f.fiscal_year, fm.metric_name;

-- View: Executive summary by company
CREATE OR REPLACE VIEW executives_by_company AS
SELECT
    c.name as company_name,
    c.ticker,
    e.name as executive_name,
    e.role,
    f.filing_date,
    f.fiscal_year
FROM executives e
JOIN companies c ON e.company_id = c.company_id
JOIN filings f ON e.filing_id = f.filing_id
ORDER BY c.ticker, e.role, f.filing_date DESC;

-- ============================================================
-- SAMPLE QUERIES
-- ============================================================

-- Find all filings for a company
-- SELECT * FROM filings
-- WHERE company_id = (SELECT company_id FROM companies WHERE ticker = 'AAPL')
-- ORDER BY filing_date DESC;

-- Get financial metrics for a specific company and year
-- SELECT fm.* FROM financial_metrics_view fm
-- WHERE fm.ticker = 'AAPL' AND fm.fiscal_year = 2023;

-- Find companies mentioning specific topics in narratives
-- SELECT DISTINCT c.name, c.ticker
-- FROM companies c
-- JOIN filings f ON c.company_id = f.company_id
-- JOIN narrative_sections ns ON f.filing_id = ns.filing_id
-- WHERE ns.text ILIKE '%supply chain%';

-- Get revenue trends for a company
-- SELECT
--     c.ticker,
--     f.fiscal_year,
--     fm.value as revenue
-- FROM financials fm
-- JOIN filings f ON fm.filing_id = f.filing_id
-- JOIN companies c ON f.company_id = c.company_id
-- WHERE c.ticker = 'AAPL'
--   AND fm.metric_name = 'Revenue'
-- ORDER BY f.fiscal_year;

-- Find executives across multiple companies
-- SELECT company_name, executive_name, role, fiscal_year
-- FROM executives_by_company
-- WHERE role LIKE '%CEO%'
-- ORDER BY company_name, fiscal_year DESC;

-- Full-text search in narratives
-- SELECT c.name, c.ticker, ns.section_name, ns.section_number
-- FROM narrative_sections ns
-- JOIN filings f ON ns.filing_id = f.filing_id
-- JOIN companies c ON f.company_id = c.company_id
-- WHERE to_tsvector('english', ns.text) @@ to_tsquery('english', 'supply & chain');
