# Quick Start Guide

## Prerequisites

✅ Python 3.13+ installed
✅ Docker and Docker Compose installed
✅ OpenAI API key
✅ Anthropic API key

---

## Step 1: Configure Environment

Create a `.env` file from the template:

```bash
cp .env.template .env
```

Edit `.env` and add your API keys:

```
ANTHROPIC_API_KEY=your_actual_key_here
OPENAI_API_KEY=your_actual_key_here
```

---

## Step 2: Start Databases

Start Neo4j and PostgreSQL using Docker Compose:

```bash
docker-compose up -d
```

Verify they're running:

```bash
docker ps
```

You should see:
- `kg_neo4j` running on ports 7474 (HTTP) and 7687 (Bolt)
- `kg_postgres` running on port 5432

---

## Step 3: Run the Complete Pipeline

The master script will:
1. Download 10-K filings from SEC EDGAR for all 20 companies (2021-2025)
2. Extract canonical entities (companies, filings, financials, executives, narratives)
3. Populate Neo4j Knowledge Graph
4. Populate PostgreSQL database

```bash
python run_pipeline.py
```

**Expected runtime:** 30-60 minutes depending on network speed

---

## Step 4: Verify Data

### Neo4j (Knowledge Graph)

1. Open Neo4j Browser: http://localhost:7474
2. Login credentials:
   - Username: `neo4j`
   - Password: `password123`

3. Run sample queries:

```cypher
// Count nodes by label
MATCH (n)
RETURN labels(n) as label, count(*) as count
ORDER BY count DESC;

// Find Apple's filings
MATCH (c:Company {ticker: 'AAPL'})-[:FILED]->(f:Filing)
RETURN f.filing_date, f.fiscal_year
ORDER BY f.filing_date DESC;

// Get financial metrics for Apple in 2023
MATCH (c:Company {ticker: 'AAPL'})-[:FILED]->(f:Filing)-[:REPORTS]->(fm:FinancialMetric)
WHERE f.fiscal_year = 2023
RETURN fm.metric_name, fm.value, fm.unit;
```

### PostgreSQL (SQL Database)

Connect to the database:

```bash
psql -h localhost -U kguser -d kg_experiments
# Password: password123
```

Run sample queries:

```sql
-- Count rows in each table
SELECT 'companies' as table_name, COUNT(*) as count FROM companies
UNION ALL
SELECT 'filings', COUNT(*) FROM filings
UNION ALL
SELECT 'financials', COUNT(*) FROM financials
UNION ALL
SELECT 'executives', COUNT(*) FROM executives
UNION ALL
SELECT 'narrative_sections', COUNT(*) FROM narrative_sections;

-- Get Apple's filings
SELECT * FROM filings
WHERE company_id = (SELECT company_id FROM companies WHERE ticker = 'AAPL')
ORDER BY filing_date DESC;

-- Get financial metrics for Apple in 2023
SELECT fm.* FROM financial_metrics_view fm
WHERE fm.ticker = 'AAPL' AND fm.fiscal_year = 2023;

-- Find companies mentioning "supply chain"
SELECT DISTINCT c.name, c.ticker
FROM companies c
JOIN filings f ON c.company_id = f.company_id
JOIN narrative_sections ns ON f.filing_id = ns.filing_id
WHERE ns.text ILIKE '%supply chain%';
```

---

## File Structure

After running the pipeline, your data will be organized as:

```
knowledge-graph-experiments/
├── data/
│   ├── raw/
│   │   ├── sec-edgar-filings/     # Downloaded SEC filings
│   │   └── filing_metadata.csv    # Download metadata
│   └── canonical/
│       ├── companies.json          # Extracted companies
│       ├── filings.json            # Extracted filings
│       ├── periods.json            # Fiscal periods
│       ├── financials.json         # Financial metrics
│       ├── executives.json         # Executives
│       ├── narratives.json         # Narrative sections
│       └── metadata.json           # Extraction metadata
├── logs/
│   └── kg_experiment_YYYYMMDD.log  # Pipeline logs
└── results/                         # (future: experiment results)
```

---

## Data Statistics (Expected)

For 20 companies with 5 fiscal years each (2021-2025):

| Entity Type | Approximate Count |
|-------------|-------------------|
| Companies   | 20                |
| Filings     | 60-100 (3-5 per company) |
| Periods     | 5 (2021-2025 FY)  |
| Financials  | 300-500           |
| Executives  | 200-400           |
| Narratives  | 200-400 sections  |

---

## Troubleshooting

### Issue: "No module named 'src'"

**Solution:** Run from project root:
```bash
cd knowledge-graph-experiments
python run_pipeline.py
```

### Issue: "Connection refused" for Neo4j or PostgreSQL

**Solution:** Ensure Docker containers are running:
```bash
docker-compose ps
docker-compose up -d  # Start if not running
```

### Issue: SEC download fails

**Solution:** The SEC EDGAR system has rate limits. The downloader includes built-in rate limiting, but if you hit issues:
1. Check your internet connection
2. Try downloading fewer companies at a time
3. Wait a few minutes and retry

### Issue: "No canonical data found"

**Solution:** Ensure extraction completed successfully:
1. Check `logs/kg_experiment_*.log` for errors
2. Verify files exist in `data/canonical/`
3. Re-run extraction: `python -m src.extraction.pipeline`

### Issue: Out of memory during loading

**Solution:** For large datasets:
1. Increase Docker memory allocation (Docker Desktop settings)
2. Load data in batches (modify loaders to process subset of filings)

---

## Individual Pipeline Steps

If you need to run steps separately:

### 1. Download SEC Filings Only

```bash
python -m src.extraction.sec_downloader
```

### 2. Extract Entities Only

```bash
python -m src.extraction.pipeline
```

### 3. Load Neo4j Only

```bash
python -m src.knowledge_graph.graph_loader
```

### 4. Load PostgreSQL Only

```bash
python -m src.sql_database.db_loader
```

---

## Next Steps

After successfully running the pipeline:

1. ✅ Extraction and database population complete
2. ⏭️ Build vector store (FAISS) for semantic search
3. ⏭️ Implement query generation systems (Cypher/SQL)
4. ⏭️ Create question sets with ground truth
5. ⏭️ Run retrieval experiments
6. ⏭️ Evaluate and compare all three systems

---

## Stopping the System

When you're done:

```bash
# Stop containers (keeps data)
docker-compose stop

# Stop and remove containers (keeps data volumes)
docker-compose down

# Stop and remove everything including data
docker-compose down -v  # WARNING: This deletes all data!
```

---

## Getting Help

- Check logs: `logs/kg_experiment_*.log`
- Review README.md for full documentation
- GitHub Issues: https://github.com/niranjannav/knowledge-graph-experiments/issues
