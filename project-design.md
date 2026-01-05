# Technical Design Specification  
## Experiment: Are Knowledge Graphs the Perfect Data Store for LLM Applications?

---

## 1. Objective

The objective of this experiment is to **empirically evaluate retrieval effectiveness** for LLM-based question answering across three data representations using the **same underlying real-world dataset**:

1. Knowledge Graph (KG)
2. Structured Relational Database (SQL)
3. Vector Store (Unstructured Text)

The experiment evaluates:

- **Answer accuracy**
- **End-to-end latency**

under **controlled conditions**:

- Same dataset
- Same questions
- Same LLM (Claude Sonnet 4.5)
- Same context budget
- Same answer-generation prompt
- Retrieval-specific context construction only

---

## 2. Dataset

### 2.1 Primary Data Source

Public company filings from **:contentReference[oaicite:0]{index=0}**, including:

- Form 10-K
- Structured financial statements (XBRL)
- Narrative sections:
  - Business Overview
  - Management Discussion and Analysis (MD&A)
  - Risk Factors

### 2.2 Data Scope (Initial Execution)

- Companies: 10–20 large-cap US public companies
- Time window: Last 3 fiscal years
- Filings: One 10-K per company per year

---

## 3. Canonical Data Extraction Layer

All downstream systems must be derived from a **single canonical extraction pipeline** to ensure data parity.

### 3.1 Canonical Entities

- Company
- Filing
- ReportingPeriod
- FinancialMetric
- Executive
- NarrativeSection

Each entity must include:

- Stable unique identifiers
- Source filing reference
- Timestamp or reporting period

---

## 4. High-Level System Architecture

User Question
↓
Retrieval System (KG | SQL | Vector)
↓
Context Construction
↓
LLM Answer Generation
↓
Answer + Latency Metrics


---

## 5. Knowledge Graph System

### 5.1 Graph Schema

#### Node Types

- Company { company_id, name, cik }
- Filing { filing_id, filing_type, filing_date }
- FinancialMetric { metric_name }
- MetricValue { value, unit }
- Period { year, quarter }
- Executive { name, role }
- NarrativeSection { section_name, text }

#### Relationships

- (Company)-[:FILED]->(Filing)
- (Filing)-[:COVERS]->(Period)
- (Filing)-[:REPORTS]->(FinancialMetric)
- (FinancialMetric)-[:HAS_VALUE]->(MetricValue)
- (Company)-[:HAS_EXECUTIVE]->(Executive)
- (Filing)-[:MENTIONS]->(NarrativeSection)

### 5.2 Storage

- Graph database: Neo4j or equivalent property graph
- Indexes:
  - company_id
  - metric_name
  - filing_date

### 5.3 Retrieval Flow

1. Input: Natural language question
2. LLM is provided:
   - Graph schema
   - Node types and relationship definitions
3. LLM generates a Cypher query
4. Query handling:
   - Automatic syntax validation
   - Manual logic review (controlled error handling)
5. Query execution
6. Retrieved subgraph serialized into text:
   - Entity summaries
   - Relationship paths
7. Serialized context passed to the LLM for answer generation

---

## 6. Structured Relational Database System

### 6.1 Schema Definition

#### Tables

- companies(company_id, name, cik)
- filings(filing_id, company_id, filing_type, filing_date)
- periods(period_id, year, quarter)
- financials(filing_id, metric_name, value, unit, period_id)
- executives(company_id, name, role)
- narrative_sections(filing_id, section_name, text)

Primary and foreign keys must mirror the KG relationships exactly.

### 6.2 Storage

- Database: PostgreSQL (preferred)
- Indexes:
  - company_id
  - filing_date
  - metric_name

### 6.3 Retrieval Flow

1. Input: Natural language question
2. LLM is provided:
   - Table schemas
   - Column descriptions
   - Primary and foreign key relationships
3. LLM generates SQL query
4. Query handling:
   - Automatic validation
   - Manual logic review
5. Query execution
6. Result rows serialized into textual context
7. Serialized context passed to the LLM for answer generation

---

## 7. Vector Store System

### 7.1 Text Processing

- Narrative sections extracted from filings
- Chunking parameters:
  - Chunk size: 300–500 tokens
  - Overlap: 50 tokens
- Each chunk enriched with metadata:
  - company_id
  - filing_id
  - section_name
  - filing_date

### 7.2 Embeddings

- Single embedding model used across all experiments
- Embeddings generated once and stored immutably

### 7.3 Storage

- Vector database: FAISS, Milvus, or equivalent
- Index supports k-nearest neighbor search

### 7.4 Retrieval Flow

1. Input: Natural language question
2. Question embedded
3. Top-k similar chunks retrieved
4. Retrieved chunks concatenated until context budget is met
5. Context passed to the LLM for answer generation

---

## 8. Context Construction Constraints

- Identical maximum token budget across all systems
- Context includes:
  - Retrieved evidence only
  - No system-specific instructions embedded in answer prompt
- Serialization formats:
  - KG: Entity–relationship descriptions
  - SQL: Tabular summaries
  - Vector: Raw text chunks

---

## 9. LLM Configuration

- Model: Claude Sonnet 4.5
- Same prompt template across all systems
- Temperature and decoding parameters fixed
- No retrieval-specific prompt tuning

---

## 10. Question Design

### 10.1 Structured Questions

Examples:
- What was Company X’s total revenue in FY2022?
- Who was the CEO of Company Y in 2021?
- How many 10-K filings did Company Z submit between 2021 and 2023?

Ground truth is deterministic.

### 10.2 Unstructured Questions

Examples:
- Which companies mention supply chain disruptions as a risk?
- What regulatory risks are cited in Company X’s most recent filing?

Ground truth is factual and directly verifiable from filings.

---

## 11. Evaluation Metrics

### 11.1 Accuracy

- Numeric answers: Exact match or tolerance-based match
- Entity-based answers: Exact match
- Narrative factual answers: Binary correct/incorrect

### 11.2 Latency

- End-to-end latency measured from:
  - Question submission
  - Final answer generation
- Includes:
  - Retrieval
  - Query execution
  - LLM inference

---

## 12. Comparison Framework

| Comparison | Purpose |
|----------|--------|
| KG vs SQL | Structured and relational reasoning |
| KG vs Vector | Narrative and relationship-grounded retrieval |
| SQL vs Vector | Precision vs semantic recall |

---

## 13. Execution Plan

1. Build canonical extraction pipeline
2. Populate KG, SQL DB, and vector store
3. Define question set and ground truth
4. Implement retrieval pipelines
5. Run experiments and log metrics
6. Analyze accuracy–latency tradeoffs

---

## 14. Expected Outcomes

- SQL excels at direct numeric retrieval
- KG performs best on multi-hop relational queries
- Vector store retrieves broad narrative context with lower precision
- KG provides higher explainability at higher latency cost

---

## 15. Non-Goals

- This experiment does not claim a universal best data store
- It does not optimize hybrid retrieval strategies
- It does not evaluate cost efficiency

---

## 16. Future Extensions

- Hybrid KG + vector retrieval
- Automated query validation
- Scaling experiments
- Cost-normalized comparisons