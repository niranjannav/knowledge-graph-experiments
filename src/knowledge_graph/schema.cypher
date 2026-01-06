// Neo4j Schema for Knowledge Graph Experiment
// This schema defines nodes, relationships, and constraints

// ============================================================
// CONSTRAINTS AND INDEXES
// ============================================================

// Company constraints
CREATE CONSTRAINT company_id_unique IF NOT EXISTS
FOR (c:Company) REQUIRE c.company_id IS UNIQUE;

CREATE INDEX company_name_index IF NOT EXISTS
FOR (c:Company) ON (c.name);

CREATE INDEX company_ticker_index IF NOT EXISTS
FOR (c:Company) ON (c.ticker);

// Filing constraints
CREATE CONSTRAINT filing_id_unique IF NOT EXISTS
FOR (f:Filing) REQUIRE f.filing_id IS UNIQUE;

CREATE INDEX filing_date_index IF NOT EXISTS
FOR (f:Filing) ON (f.filing_date);

CREATE INDEX filing_type_index IF NOT EXISTS
FOR (f:Filing) ON (f.filing_type);

// Period constraints
CREATE CONSTRAINT period_id_unique IF NOT EXISTS
FOR (p:Period) REQUIRE p.period_id IS UNIQUE;

CREATE INDEX period_year_index IF NOT EXISTS
FOR (p:Period) ON (p.year);

// FinancialMetric constraints
CREATE CONSTRAINT metric_id_unique IF NOT EXISTS
FOR (fm:FinancialMetric) REQUIRE fm.metric_id IS UNIQUE;

CREATE INDEX metric_name_index IF NOT EXISTS
FOR (fm:FinancialMetric) ON (fm.metric_name);

// MetricValue constraints
CREATE INDEX metric_value_index IF NOT EXISTS
FOR (mv:MetricValue) ON (mv.value);

// Executive constraints
CREATE CONSTRAINT executive_id_unique IF NOT EXISTS
FOR (e:Executive) REQUIRE e.executive_id IS UNIQUE;

CREATE INDEX executive_name_index IF NOT EXISTS
FOR (e:Executive) ON (e.name);

CREATE INDEX executive_role_index IF NOT EXISTS
FOR (e:Executive) ON (e.role);

// NarrativeSection constraints
CREATE CONSTRAINT section_id_unique IF NOT EXISTS
FOR (ns:NarrativeSection) REQUIRE ns.section_id IS UNIQUE;

CREATE INDEX section_name_index IF NOT EXISTS
FOR (ns:NarrativeSection) ON (ns.section_name);

// ============================================================
// NODE LABELS
// ============================================================

// Company - Represents a public company
// Properties: company_id, name, ticker, cik

// Filing - Represents an SEC filing
// Properties: filing_id, filing_type, filing_date, fiscal_year, fiscal_period, accession_number, source_url

// Period - Represents a fiscal period
// Properties: period_id, year, quarter, start_date, end_date

// FinancialMetric - Represents a financial metric
// Properties: metric_id, metric_name, value, unit, scale, context

// Executive - Represents a company executive
// Properties: executive_id, name, role, start_date

// NarrativeSection - Represents a narrative section from a filing
// Properties: section_id, section_name, section_number, text, word_count

// ============================================================
// RELATIONSHIP TYPES
// ============================================================

// (Company)-[:FILED]->(Filing)
// A company filed a specific filing

// (Filing)-[:COVERS]->(Period)
// A filing covers a specific time period

// (Filing)-[:REPORTS]->(FinancialMetric)
// A filing reports a specific financial metric

// (FinancialMetric)-[:FOR_PERIOD]->(Period)
// A metric is associated with a period

// (Company)-[:HAS_EXECUTIVE]->(Executive)
// A company has an executive

// (Executive)-[:MENTIONED_IN]->(Filing)
// An executive is mentioned in a filing

// (Filing)-[:CONTAINS]->(NarrativeSection)
// A filing contains a narrative section

// ============================================================
// SAMPLE QUERIES
// ============================================================

// Find all filings for a company
// MATCH (c:Company {ticker: 'AAPL'})-[:FILED]->(f:Filing)
// RETURN f ORDER BY f.filing_date DESC;

// Get financial metrics for a specific filing
// MATCH (f:Filing {filing_id: 'xxx'})-[:REPORTS]->(fm:FinancialMetric)
// RETURN fm.metric_name, fm.value, fm.unit;

// Find executives of a company
// MATCH (c:Company {ticker: 'AAPL'})-[:HAS_EXECUTIVE]->(e:Executive)
// RETURN e.name, e.role;

// Get all filings for a fiscal year
// MATCH (c:Company)-[:FILED]->(f:Filing)-[:COVERS]->(p:Period {year: 2023})
// RETURN c.name, f.filing_date, p.year;

// Multi-hop: Find all metrics reported by a company in a specific year
// MATCH (c:Company {ticker: 'AAPL'})-[:FILED]->(f:Filing)-[:COVERS]->(p:Period {year: 2023})
// MATCH (f)-[:REPORTS]->(fm:FinancialMetric)
// RETURN fm.metric_name, fm.value;

// Find companies mentioning specific topics in narratives
// MATCH (f:Filing)-[:CONTAINS]->(ns:NarrativeSection)
// WHERE ns.text CONTAINS 'supply chain'
// MATCH (c:Company)-[:FILED]->(f)
// RETURN DISTINCT c.name, c.ticker;
