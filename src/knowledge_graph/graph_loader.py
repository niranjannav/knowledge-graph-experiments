"""
Neo4j Knowledge Graph Loader.

Loads canonical data into Neo4j graph database.
"""

from typing import List, Dict, Any
from pathlib import Path
from neo4j import GraphDatabase
from tqdm import tqdm

from src.extraction.models import CanonicalData
from src.utils.config_loader import Config, load_config, get_canonical_data_dir
from src.utils.logger import get_default_logger

logger = get_default_logger(__name__)


class Neo4jLoader:
    """Loads canonical data into Neo4j."""

    def __init__(self, config: Config):
        """
        Initialize Neo4j loader.

        Args:
            config: Configuration object
        """
        self.config = config
        self.driver = GraphDatabase.driver(
            config.neo4j_uri,
            auth=(config.neo4j_user, config.neo4j_password)
        )
        logger.info(f"Connected to Neo4j at {config.neo4j_uri}")

    def close(self):
        """Close Neo4j connection."""
        self.driver.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def clear_database(self):
        """Clear all data from the database (use with caution!)."""
        logger.warning("Clearing Neo4j database...")
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        logger.info("Database cleared")

    def create_schema(self):
        """Create constraints and indexes."""
        logger.info("Creating schema (constraints and indexes)...")

        schema_file = Path(__file__).parent / "schema.cypher"
        if not schema_file.exists():
            logger.warning(f"Schema file not found: {schema_file}")
            return

        schema_commands = schema_file.read_text().split(';')

        with self.driver.session() as session:
            for command in tqdm(schema_commands, desc="Creating schema"):
                command = command.strip()
                if command and not command.startswith('//'):
                    try:
                        session.run(command)
                    except Exception as e:
                        logger.debug(f"Schema command error (may already exist): {e}")

        logger.info("Schema created")

    def load_companies(self, companies: List[Dict[str, Any]]):
        """Load companies into Neo4j."""
        logger.info(f"Loading {len(companies)} companies...")

        with self.driver.session() as session:
            for company in tqdm(companies, desc="Loading companies"):
                session.run(
                    """
                    MERGE (c:Company {company_id: $company_id})
                    SET c.name = $name,
                        c.ticker = $ticker,
                        c.cik = $cik
                    """,
                    **company
                )

    def load_filings(self, filings: List[Dict[str, Any]]):
        """Load filings and create relationships to companies."""
        logger.info(f"Loading {len(filings)} filings...")

        with self.driver.session() as session:
            for filing in tqdm(filings, desc="Loading filings"):
                # Convert date to string
                filing_copy = filing.copy()
                if 'filing_date' in filing_copy:
                    filing_copy['filing_date'] = str(filing_copy['filing_date'])

                session.run(
                    """
                    MATCH (c:Company {company_id: $company_id})
                    CREATE (f:Filing {
                        filing_id: $filing_id,
                        filing_type: $filing_type,
                        filing_date: $filing_date,
                        fiscal_year: $fiscal_year,
                        fiscal_period: $fiscal_period,
                        accession_number: $accession_number,
                        source_url: $source_url
                    })
                    CREATE (c)-[:FILED]->(f)
                    """,
                    **filing_copy
                )

    def load_periods(self, periods: List[Dict[str, Any]]):
        """Load periods."""
        logger.info(f"Loading {len(periods)} periods...")

        with self.driver.session() as session:
            for period in tqdm(periods, desc="Loading periods"):
                period_copy = period.copy()
                # Convert dates to strings
                if 'start_date' in period_copy and period_copy['start_date']:
                    period_copy['start_date'] = str(period_copy['start_date'])
                if 'end_date' in period_copy and period_copy['end_date']:
                    period_copy['end_date'] = str(period_copy['end_date'])

                session.run(
                    """
                    MERGE (p:Period {period_id: $period_id})
                    SET p.year = $year,
                        p.quarter = $quarter,
                        p.start_date = $start_date,
                        p.end_date = $end_date
                    """,
                    **period_copy
                )

    def load_financials(self, financials: List[Dict[str, Any]]):
        """Load financial metrics and create relationships."""
        logger.info(f"Loading {len(financials)} financial metrics...")

        with self.driver.session() as session:
            for financial in tqdm(financials, desc="Loading financials"):
                session.run(
                    """
                    MATCH (f:Filing {filing_id: $filing_id})
                    MATCH (p:Period {period_id: $period_id})
                    CREATE (fm:FinancialMetric {
                        metric_id: $metric_id,
                        metric_name: $metric_name,
                        value: $value,
                        unit: $unit,
                        scale: $scale,
                        context: $context
                    })
                    CREATE (f)-[:REPORTS]->(fm)
                    CREATE (fm)-[:FOR_PERIOD]->(p)
                    """,
                    **financial
                )

        # Also create COVERS relationship between Filing and Period
        logger.info("Creating Filing->Period relationships...")
        with self.driver.session() as session:
            session.run(
                """
                MATCH (f:Filing)-[:REPORTS]->(fm:FinancialMetric)-[:FOR_PERIOD]->(p:Period)
                WITH f, p
                MERGE (f)-[:COVERS]->(p)
                """
            )

    def load_executives(self, executives: List[Dict[str, Any]]):
        """Load executives and create relationships."""
        logger.info(f"Loading {len(executives)} executives...")

        with self.driver.session() as session:
            for executive in tqdm(executives, desc="Loading executives"):
                exec_copy = executive.copy()
                if 'start_date' in exec_copy and exec_copy['start_date']:
                    exec_copy['start_date'] = str(exec_copy['start_date'])

                session.run(
                    """
                    MATCH (c:Company {company_id: $company_id})
                    MATCH (f:Filing {filing_id: $filing_id})
                    CREATE (e:Executive {
                        executive_id: $executive_id,
                        name: $name,
                        role: $role,
                        start_date: $start_date
                    })
                    CREATE (c)-[:HAS_EXECUTIVE]->(e)
                    CREATE (e)-[:MENTIONED_IN]->(f)
                    """,
                    **exec_copy
                )

    def load_narratives(self, narratives: List[Dict[str, Any]]):
        """Load narrative sections and create relationships."""
        logger.info(f"Loading {len(narratives)} narrative sections...")

        with self.driver.session() as session:
            for narrative in tqdm(narratives, desc="Loading narratives"):
                session.run(
                    """
                    MATCH (f:Filing {filing_id: $filing_id})
                    CREATE (ns:NarrativeSection {
                        section_id: $section_id,
                        section_name: $section_name,
                        section_number: $section_number,
                        text: $text,
                        word_count: $word_count
                    })
                    CREATE (f)-[:CONTAINS]->(ns)
                    """,
                    **narrative
                )

    def load_all(self, canonical_data: CanonicalData):
        """
        Load all canonical data into Neo4j.

        Args:
            canonical_data: CanonicalData object
        """
        logger.info("Loading all canonical data into Neo4j...")

        # Create schema
        self.create_schema()

        # Load entities in order (respecting dependencies)
        self.load_companies([c.model_dump() for c in canonical_data.companies])
        self.load_periods([p.model_dump() for p in canonical_data.periods])
        self.load_filings([f.model_dump() for f in canonical_data.filings])
        self.load_financials([f.model_dump() for f in canonical_data.financials])
        self.load_executives([e.model_dump() for e in canonical_data.executives])
        self.load_narratives([n.model_dump() for n in canonical_data.narratives])

        logger.info("All data loaded into Neo4j successfully!")

    def get_stats(self) -> Dict[str, int]:
        """
        Get database statistics.

        Returns:
            Dictionary with node and relationship counts
        """
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (n)
                RETURN labels(n) as label, count(*) as count
                ORDER BY count DESC
                """
            )
            stats = {record["label"][0]: record["count"] for record in result}

            # Get relationship count
            rel_result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
            stats["relationships"] = rel_result.single()["count"]

            return stats


def main():
    """Main function to load data into Neo4j."""
    # Load configuration
    config = load_config()

    # Load canonical data
    canonical_dir = get_canonical_data_dir()
    logger.info(f"Loading canonical data from {canonical_dir}")
    canonical_data = CanonicalData.from_json_files(str(canonical_dir))

    # Create loader and load data
    with Neo4jLoader(config) as loader:
        # Optional: clear existing data
        # loader.clear_database()

        # Load all data
        loader.load_all(canonical_data)

        # Print statistics
        stats = loader.get_stats()
        logger.info("Database statistics:")
        for label, count in stats.items():
            logger.info(f"  {label}: {count}")


if __name__ == "__main__":
    main()
