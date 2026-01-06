# Knowledge Graph Experiments

**Empirical Evaluation: Are Knowledge Graphs the Perfect Data Store for LLM Applications?**

This project compares three data retrieval approaches for LLM-based question answering:
1. **Knowledge Graph (Neo4j)** - Graph-based relational reasoning
2. **Structured SQL Database (PostgreSQL)** - Traditional relational queries
3. **Vector Store (FAISS)** - Semantic similarity search

---

## Overview

We evaluate retrieval effectiveness across these three systems using:
- **Same dataset**: SEC 10-K filings from 20 public companies (2021-2023)
- **Same questions**: Structured and unstructured queries with ground truth
- **Same LLM**: Claude Sonnet 4.5 for query generation and answer synthesis
- **Same context budget**: 8000 tokens maximum
- **Controlled conditions**: Consistent prompting and evaluation metrics

### Key Metrics
- **Accuracy**: Exact match, tolerance-based, and factual correctness
- **Latency**: End-to-end retrieval and generation time

---

## Project Structure

```
knowledge-graph-experiments/
├── src/
│   ├── extraction/         # Canonical data extraction pipeline
│   ├── knowledge_graph/    # Neo4j KG system
│   ├── sql_database/       # PostgreSQL system
│   ├── vector_store/       # FAISS vector system
│   ├── evaluation/         # Evaluation and metrics
│   └── utils/              # Shared utilities
├── data/
│   ├── raw/                # Original SEC filings
│   ├── canonical/          # Extracted canonical entities (JSON)
│   ├── questions/          # Test question sets
│   └── vector_store/       # FAISS indexes
├── config/                 # Configuration files
├── tests/                  # Unit and integration tests
├── notebooks/              # Analysis notebooks
├── results/                # Experiment results
└── docs/                   # Documentation
```

---

## Setup

### Prerequisites
- Python 3.13+
- Docker and Docker Compose
- OpenAI API key
- Anthropic API key

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/niranjannav/knowledge-graph-experiments.git
   cd knowledge-graph-experiments
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv kg-env
   # Windows
   kg-env\Scripts\activate
   # macOS/Linux
   source kg-env/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cp .env.template .env
   # Edit .env and add your API keys
   ```

5. **Start database services:**
   ```bash
   docker-compose up -d
   ```

   This starts:
   - Neo4j at http://localhost:7474 (Bolt: 7687)
   - PostgreSQL at localhost:5432

---

## Usage

### Phase 1: Data Acquisition

Download SEC 10-K filings for the 20 companies:

```bash
python -m src.extraction.sec_downloader
```

### Phase 2: Canonical Extraction

Extract canonical entities from raw filings:

```bash
python -m src.extraction.pipeline
```

### Phase 3: System Population

Load data into all three systems:

```bash
# Knowledge Graph
python -m src.knowledge_graph.graph_loader

# SQL Database
python -m src.sql_database.db_loader

# Vector Store
python -m src.vector_store.index_builder
```

### Phase 4: Run Experiments

Execute the full experiment pipeline:

```bash
python -m src.evaluation.experiment_runner
```

Results are saved to `results/` directory.

---

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html --cov-report=term

# Run specific test module
pytest tests/unit/test_extractors.py
```

---

## Companies Included

**20 Companies across 5 sectors:**

- **FAANG**: Apple (AAPL), Amazon (AMZN), Meta (META), Netflix (NFLX), Alphabet (GOOGL)
- **Major Tech**: Microsoft (MSFT), Tesla (TSLA), Nvidia (NVDA), Intel (INTC), Adobe (ADBE)
- **Retail**: Walmart (WMT), Target (TGT), Costco (COST), Home Depot (HD)
- **Finance**: JPMorgan Chase (JPM), Bank of America (BAC)
- **Consumer Goods**: Johnson & Johnson (JNJ), Procter & Gamble (PG), Coca-Cola (KO), PepsiCo (PEP)

**Data Coverage**: 3 fiscal years (2021, 2022, 2023) per company = 60 10-K filings

---

## Architecture

### Canonical Extraction Pipeline

All three systems are populated from the **same canonical entities** to ensure data parity:

1. **Company**: company_id, name, CIK
2. **Filing**: filing_id, filing_type, filing_date
3. **FinancialMetric**: metric_name, value, unit, period
4. **Executive**: name, role
5. **NarrativeSection**: section_name, text

### Knowledge Graph Schema

**Nodes**: Company, Filing, Period, FinancialMetric, MetricValue, Executive, NarrativeSection

**Relationships**:
- (Company)-[:FILED]->(Filing)
- (Filing)-[:COVERS]->(Period)
- (Filing)-[:REPORTS]->(FinancialMetric)
- (FinancialMetric)-[:HAS_VALUE]->(MetricValue)
- (Company)-[:HAS_EXECUTIVE]->(Executive)
- (Filing)-[:CONTAINS]->(NarrativeSection)

### SQL Schema

Relational tables mirroring KG structure with foreign key constraints:
- companies, filings, periods, financials, executives, narrative_sections

### Vector Store

- Text chunks: 300-500 tokens with 50-token overlap
- Embeddings: OpenAI text-embedding-3-small (1536 dimensions)
- Index: FAISS for efficient similarity search

---

## Evaluation Methodology

### Question Types

1. **Structured Questions** (30 questions)
   - Numeric retrieval: "What was Apple's total revenue in FY2022?"
   - Entity retrieval: "Who was the CEO of Amazon in 2023?"

2. **Unstructured Questions** (30 questions)
   - Narrative search: "Which companies mention supply chain disruptions?"
   - Risk analysis: "What regulatory risks does Apple cite?"

### Metrics

- **Accuracy**: Exact match, tolerance-based (numeric), binary correctness (narrative)
- **Latency**: Query generation, execution, context serialization, LLM inference

---

## Development

### Running Notebooks

```bash
jupyter notebook notebooks/
```

### Database Management

**Neo4j Browser**: http://localhost:7474
- Username: neo4j
- Password: password123

**PostgreSQL**:
```bash
psql -h localhost -U kguser -d kg_experiments
# Password: password123
```

### Stopping Services

```bash
docker-compose down
# To remove volumes (clean slate)
docker-compose down -v
```

---

## Project Status

This is an experimental research project to evaluate data store architectures for LLM-based retrieval systems.

**Current Phase**: Foundation setup complete ✓

**Next Steps**:
- [ ] Implement SEC data downloader
- [ ] Build canonical extraction pipeline
- [ ] Populate Knowledge Graph
- [ ] Populate SQL Database
- [ ] Build Vector Store index
- [ ] Design question sets
- [ ] Run experiments
- [ ] Analyze results

---

## Documentation

- [Architecture Details](docs/ARCHITECTURE.md)
- [Testing Strategy](docs/TESTING.md)
- [API Documentation](docs/API.md)
- [Results](docs/RESULTS.md) (available after experiment execution)

---

## License

MIT License - See LICENSE file for details

---

## Citation

If you use this work, please cite:

```
Knowledge Graph Experiments: Empirical Evaluation of Data Stores for LLM Applications
Niranjan Navaneethan, 2025
https://github.com/niranjannav/knowledge-graph-experiments
```

---

## Contact

For questions or feedback, please open an issue on GitHub.
