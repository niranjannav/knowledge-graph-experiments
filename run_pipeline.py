"""
Master script to run the complete knowledge graph experiment pipeline.

This script orchestrates:
1. SEC data download
2. Entity extraction
3. Knowledge Graph population (Neo4j)
4. SQL Database population (PostgreSQL)
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.utils.config_loader import load_config, get_canonical_data_dir
from src.utils.logger import get_default_logger
from src.extraction.sec_downloader import SECDownloader
from src.extraction.pipeline import ExtractionPipeline
from src.extraction.models import CanonicalData
from src.knowledge_graph.graph_loader import Neo4jLoader
from src.sql_database.db_loader import PostgreSQLLoader

logger = get_default_logger(__name__)


def main():
    """Run the complete pipeline."""
    logger.info("="*80)
    logger.info("KNOWLEDGE GRAPH EXPERIMENT PIPELINE")
    logger.info("="*80)

    # Load configuration
    logger.info("\n[1/5] Loading configuration...")
    try:
        config = load_config()
        logger.info(f"  ✓ Loaded configuration for {len(config.companies)} companies")
        logger.info(f"  ✓ Fiscal years: {config.fiscal_years}")
    except Exception as e:
        logger.error(f"  ✗ Failed to load configuration: {e}")
        logger.error("  Please ensure .env file exists with required API keys")
        return

    # Step 1: Download SEC filings
    logger.info("\n[2/5] Downloading SEC filings...")
    try:
        downloader = SECDownloader(config)
        downloader.download_all_companies(filing_type="10-K")
        logger.info(f"  ✓ Downloaded {len(downloader.metadata)} filings")
    except Exception as e:
        logger.error(f"  ✗ Failed to download SEC filings: {e}")
        logger.info("  You can skip this step if filings are already downloaded")

    # Step 2: Extract canonical entities
    logger.info("\n[3/5] Extracting canonical entities...")
    try:
        pipeline = ExtractionPipeline(config)
        canonical_data = pipeline.run()
        pipeline.save()
        logger.info("  ✓ Extracted and saved canonical entities:")
        logger.info(f"    - Companies: {len(canonical_data.companies)}")
        logger.info(f"    - Filings: {len(canonical_data.filings)}")
        logger.info(f"    - Periods: {len(canonical_data.periods)}")
        logger.info(f"    - Financials: {len(canonical_data.financials)}")
        logger.info(f"    - Executives: {len(canonical_data.executives)}")
        logger.info(f"    - Narratives: {len(canonical_data.narratives)}")
    except Exception as e:
        logger.error(f"  ✗ Failed to extract entities: {e}")
        logger.info("  Attempting to load existing canonical data...")
        try:
            canonical_data = CanonicalData.from_json_files(str(get_canonical_data_dir()))
            logger.info("  ✓ Loaded existing canonical data")
        except Exception as e2:
            logger.error(f"  ✗ Failed to load canonical data: {e2}")
            return

    # Step 3: Populate Knowledge Graph (Neo4j)
    logger.info("\n[4/5] Populating Knowledge Graph (Neo4j)...")
    try:
        with Neo4jLoader(config) as neo4j_loader:
            neo4j_loader.load_all(canonical_data)
            stats = neo4j_loader.get_stats()
            logger.info("  ✓ Knowledge Graph populated successfully:")
            for label, count in stats.items():
                logger.info(f"    - {label}: {count}")
    except Exception as e:
        logger.error(f"  ✗ Failed to populate Neo4j: {e}")
        logger.info("  Please ensure Neo4j is running (docker-compose up -d)")

    # Step 4: Populate SQL Database (PostgreSQL)
    logger.info("\n[5/5] Populating SQL Database (PostgreSQL)...")
    try:
        pg_loader = PostgreSQLLoader(config)
        pg_loader.load_all(canonical_data)
        stats = pg_loader.get_stats()
        logger.info("  ✓ SQL Database populated successfully:")
        for table, count in stats.items():
            logger.info(f"    - {table}: {count}")
    except Exception as e:
        logger.error(f"  ✗ Failed to populate PostgreSQL: {e}")
        logger.info("  Please ensure PostgreSQL is running (docker-compose up -d)")

    # Summary
    logger.info("\n" + "="*80)
    logger.info("PIPELINE COMPLETE!")
    logger.info("="*80)
    logger.info("\nNext steps:")
    logger.info("  1. Verify Neo4j data: http://localhost:7474")
    logger.info("  2. Query PostgreSQL: psql -h localhost -U kguser -d kg_experiments")
    logger.info("  3. Build vector store and retrieval systems")
    logger.info("  4. Run experiments and evaluate results")


if __name__ == "__main__":
    main()
