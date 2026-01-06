"""
PostgreSQL Database Loader.

Loads canonical data into PostgreSQL database.
"""

from pathlib import Path
from typing import List, Dict, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from tqdm import tqdm
import uuid

from src.extraction.models import CanonicalData
from src.sql_database.models import Base, Company, Period, Filing, Financial, Executive, NarrativeSection
from src.utils.config_loader import Config, load_config, get_canonical_data_dir, get_postgres_connection_string
from src.utils.logger import get_default_logger

logger = get_default_logger(__name__)


class PostgreSQLLoader:
    """Loads canonical data into PostgreSQL."""

    def __init__(self, config: Config):
        """
        Initialize PostgreSQL loader.

        Args:
            config: Configuration object
        """
        self.config = config
        self.connection_string = get_postgres_connection_string(config)
        self.engine = create_engine(self.connection_string)
        self.Session = sessionmaker(bind=self.engine)
        logger.info(f"Connected to PostgreSQL at {config.postgres_host}:{config.postgres_port}/{config.postgres_db}")

    def create_schema(self):
        """Create tables and indexes from schema file."""
        logger.info("Creating database schema...")

        schema_file = Path(__file__).parent / "schema.sql"
        if not schema_file.exists():
            logger.error(f"Schema file not found: {schema_file}")
            return

        schema_sql = schema_file.read_text()

        with self.engine.begin() as connection:
            # Execute schema creation
            for statement in schema_sql.split(';'):
                statement = statement.strip()
                if statement and not statement.startswith('--'):
                    try:
                        connection.execute(text(statement))
                    except Exception as e:
                        logger.debug(f"Schema statement error (may be expected): {e}")

        logger.info("Schema created successfully")

    def clear_database(self):
        """Clear all data from tables (use with caution!)."""
        logger.warning("Clearing PostgreSQL database...")

        with self.engine.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS narrative_sections CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS executives CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS financials CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS filings CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS periods CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS companies CASCADE"))

        logger.info("Database cleared")

    def load_companies(self, companies: List[Dict[str, Any]]):
        """Load companies."""
        logger.info(f"Loading {len(companies)} companies...")

        session = self.Session()
        try:
            for company_data in tqdm(companies, desc="Loading companies"):
                company = Company(**company_data)
                session.merge(company)  # Use merge to handle duplicates

            session.commit()
            logger.info("Companies loaded successfully")
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading companies: {e}")
            raise
        finally:
            session.close()

    def load_periods(self, periods: List[Dict[str, Any]]):
        """Load periods."""
        logger.info(f"Loading {len(periods)} periods...")

        session = self.Session()
        try:
            for period_data in tqdm(periods, desc="Loading periods"):
                period = Period(**period_data)
                session.merge(period)

            session.commit()
            logger.info("Periods loaded successfully")
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading periods: {e}")
            raise
        finally:
            session.close()

    def load_filings(self, filings: List[Dict[str, Any]]):
        """Load filings."""
        logger.info(f"Loading {len(filings)} filings...")

        session = self.Session()
        try:
            for filing_data in tqdm(filings, desc="Loading filings"):
                # Convert filing_id string to UUID if necessary
                if 'filing_id' in filing_data and isinstance(filing_data['filing_id'], str):
                    filing_data['filing_id'] = uuid.UUID(filing_data['filing_id'])

                filing = Filing(**filing_data)
                session.merge(filing)

            session.commit()
            logger.info("Filings loaded successfully")
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading filings: {e}")
            raise
        finally:
            session.close()

    def load_financials(self, financials: List[Dict[str, Any]]):
        """Load financial metrics."""
        logger.info(f"Loading {len(financials)} financial metrics...")

        session = self.Session()
        try:
            for financial_data in tqdm(financials, desc="Loading financials"):
                # Convert UUIDs
                if 'metric_id' in financial_data and isinstance(financial_data['metric_id'], str):
                    financial_data['metric_id'] = uuid.UUID(financial_data['metric_id'])
                if 'filing_id' in financial_data and isinstance(financial_data['filing_id'], str):
                    financial_data['filing_id'] = uuid.UUID(financial_data['filing_id'])

                financial = Financial(**financial_data)
                session.merge(financial)

            session.commit()
            logger.info("Financial metrics loaded successfully")
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading financials: {e}")
            raise
        finally:
            session.close()

    def load_executives(self, executives: List[Dict[str, Any]]):
        """Load executives."""
        logger.info(f"Loading {len(executives)} executives...")

        session = self.Session()
        try:
            for exec_data in tqdm(executives, desc="Loading executives"):
                # Convert UUIDs
                if 'executive_id' in exec_data and isinstance(exec_data['executive_id'], str):
                    exec_data['executive_id'] = uuid.UUID(exec_data['executive_id'])
                if 'filing_id' in exec_data and isinstance(exec_data['filing_id'], str):
                    exec_data['filing_id'] = uuid.UUID(exec_data['filing_id'])

                executive = Executive(**exec_data)
                session.merge(executive)

            session.commit()
            logger.info("Executives loaded successfully")
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading executives: {e}")
            raise
        finally:
            session.close()

    def load_narratives(self, narratives: List[Dict[str, Any]]):
        """Load narrative sections."""
        logger.info(f"Loading {len(narratives)} narrative sections...")

        session = self.Session()
        try:
            for narrative_data in tqdm(narratives, desc="Loading narratives"):
                # Convert UUIDs
                if 'section_id' in narrative_data and isinstance(narrative_data['section_id'], str):
                    narrative_data['section_id'] = uuid.UUID(narrative_data['section_id'])
                if 'filing_id' in narrative_data and isinstance(narrative_data['filing_id'], str):
                    narrative_data['filing_id'] = uuid.UUID(narrative_data['filing_id'])

                narrative = NarrativeSection(**narrative_data)
                session.merge(narrative)

            session.commit()
            logger.info("Narrative sections loaded successfully")
        except Exception as e:
            session.rollback()
            logger.error(f"Error loading narratives: {e}")
            raise
        finally:
            session.close()

    def load_all(self, canonical_data: CanonicalData):
        """
        Load all canonical data into PostgreSQL.

        Args:
            canonical_data: CanonicalData object
        """
        logger.info("Loading all canonical data into PostgreSQL...")

        # Create schema
        self.create_schema()

        # Load entities in order (respecting foreign key dependencies)
        self.load_companies([c.model_dump() for c in canonical_data.companies])
        self.load_periods([p.model_dump() for p in canonical_data.periods])
        self.load_filings([f.model_dump() for f in canonical_data.filings])
        self.load_financials([f.model_dump() for f in canonical_data.financials])
        self.load_executives([e.model_dump() for e in canonical_data.executives])
        self.load_narratives([n.model_dump() for n in canonical_data.narratives])

        logger.info("All data loaded into PostgreSQL successfully!")

    def get_stats(self) -> Dict[str, int]:
        """
        Get database statistics.

        Returns:
            Dictionary with table row counts
        """
        stats = {}
        session = self.Session()

        try:
            stats['companies'] = session.query(Company).count()
            stats['periods'] = session.query(Period).count()
            stats['filings'] = session.query(Filing).count()
            stats['financials'] = session.query(Financial).count()
            stats['executives'] = session.query(Executive).count()
            stats['narratives'] = session.query(NarrativeSection).count()
        finally:
            session.close()

        return stats


def main():
    """Main function to load data into PostgreSQL."""
    # Load configuration
    config = load_config()

    # Load canonical data
    canonical_dir = get_canonical_data_dir()
    logger.info(f"Loading canonical data from {canonical_dir}")
    canonical_data = CanonicalData.from_json_files(str(canonical_dir))

    # Create loader and load data
    loader = PostgreSQLLoader(config)

    # Optional: clear existing data
    # loader.clear_database()

    # Load all data
    loader.load_all(canonical_data)

    # Print statistics
    stats = loader.get_stats()
    logger.info("Database statistics:")
    for table, count in stats.items():
        logger.info(f"  {table}: {count}")


if __name__ == "__main__":
    main()
