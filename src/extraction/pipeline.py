"""
Extraction pipeline orchestrator.

Coordinates extraction of all entities from SEC filings and saves canonical data.
"""

from pathlib import Path
from typing import Dict, List
from datetime import datetime
from tqdm import tqdm
import pandas as pd

from src.extraction.models import CanonicalData
from src.extraction.extractors import extract_all_from_filing
from src.utils.config_loader import Config, load_config, get_canonical_data_dir, get_raw_data_dir
from src.utils.logger import get_default_logger

logger = get_default_logger(__name__)


class ExtractionPipeline:
    """Orchestrates extraction from SEC filings."""

    def __init__(self, config: Config):
        """
        Initialize extraction pipeline.

        Args:
            config: Configuration object
        """
        self.config = config
        self.canonical_data = CanonicalData(
            metadata={
                "extraction_date": datetime.now().isoformat(),
                "fiscal_years": config.fiscal_years,
                "num_companies": len(config.companies)
            }
        )
        self.raw_data_dir = get_raw_data_dir()

    def load_filing_metadata(self) -> pd.DataFrame:
        """
        Load filing metadata from SEC downloader.

        Returns:
            DataFrame with filing metadata
        """
        metadata_file = self.raw_data_dir / "filing_metadata.csv"
        if not metadata_file.exists():
            logger.error(f"Metadata file not found: {metadata_file}")
            logger.error("Please run SEC downloader first")
            return pd.DataFrame()

        return pd.read_csv(metadata_file)

    def extract_from_metadata(self, metadata_df: pd.DataFrame) -> None:
        """
        Extract entities from all filings in metadata.

        Args:
            metadata_df: DataFrame with filing metadata
        """
        logger.info(f"Processing {len(metadata_df)} filings")

        # Track unique entities
        companies_seen = set()
        periods_seen = set()

        for _, row in tqdm(metadata_df.iterrows(), total=len(metadata_df), desc="Extracting filings"):
            try:
                filing_path = Path(row['file_path'])
                if not filing_path.exists():
                    logger.warning(f"Filing file not found: {filing_path}")
                    continue

                # Extract all entities
                company, filing, period, financials, executives, narratives = extract_all_from_filing(
                    filing_path=filing_path,
                    company_cik=row['company_id'],
                    company_name=row['company_name'],
                    company_ticker=row['ticker'],
                    accession_number=row['accession_number']
                )

                # Add company (once per company)
                if company.company_id not in companies_seen:
                    self.canonical_data.companies.append(company)
                    companies_seen.add(company.company_id)

                # Add filing
                if filing:
                    self.canonical_data.filings.append(filing)

                    # Add period (once per period)
                    if period and period.period_id not in periods_seen:
                        self.canonical_data.periods.append(period)
                        periods_seen.add(period.period_id)

                    # Add financials
                    self.canonical_data.financials.extend(financials)

                    # Add executives
                    self.canonical_data.executives.extend(executives)

                    # Add narratives
                    self.canonical_data.narratives.extend(narratives)

            except Exception as e:
                logger.error(f"Error processing {row.get('file_path', 'unknown')}: {e}")
                continue

    def run(self) -> CanonicalData:
        """
        Run the complete extraction pipeline.

        Returns:
            CanonicalData object with all extracted entities
        """
        logger.info("Starting extraction pipeline")

        # Load metadata
        metadata_df = self.load_filing_metadata()
        if metadata_df.empty:
            logger.error("No filings to process")
            return self.canonical_data

        # Extract from all filings
        self.extract_from_metadata(metadata_df)

        # Update metadata
        self.canonical_data.metadata.update({
            "num_filings": len(self.canonical_data.filings),
            "num_companies": len(self.canonical_data.companies),
            "num_periods": len(self.canonical_data.periods),
            "num_financials": len(self.canonical_data.financials),
            "num_executives": len(self.canonical_data.executives),
            "num_narratives": len(self.canonical_data.narratives)
        })

        logger.info("Extraction complete:")
        logger.info(f"  Companies: {len(self.canonical_data.companies)}")
        logger.info(f"  Filings: {len(self.canonical_data.filings)}")
        logger.info(f"  Periods: {len(self.canonical_data.periods)}")
        logger.info(f"  Financials: {len(self.canonical_data.financials)}")
        logger.info(f"  Executives: {len(self.canonical_data.executives)}")
        logger.info(f"  Narratives: {len(self.canonical_data.narratives)}")

        return self.canonical_data

    def save(self, output_dir: str = None) -> None:
        """
        Save canonical data to JSON files.

        Args:
            output_dir: Output directory (default: data/canonical)
        """
        if output_dir is None:
            output_dir = str(get_canonical_data_dir())

        logger.info(f"Saving canonical data to {output_dir}")
        self.canonical_data.to_json_files(output_dir)
        logger.info("Canonical data saved successfully")


def main():
    """Main function to run extraction pipeline."""
    # Load configuration
    config = load_config()

    # Create pipeline
    pipeline = ExtractionPipeline(config)

    # Run extraction
    canonical_data = pipeline.run()

    # Save results
    pipeline.save()

    logger.info("Pipeline complete!")


if __name__ == "__main__":
    main()
