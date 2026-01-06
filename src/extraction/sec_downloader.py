"""
SEC EDGAR Downloader.

Downloads 10-K filings from SEC EDGAR for specified companies and fiscal years.
"""

import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd
from sec_edgar_downloader import Downloader
from tqdm import tqdm

from src.utils.config_loader import Config, CompanyConfig, get_raw_data_dir
from src.utils.logger import get_default_logger

logger = get_default_logger(__name__)


class SECDownloader:
    """Downloads SEC filings for companies."""

    def __init__(self, config: Config, user_agent: str = "Knowledge Graph Experiment"):
        """
        Initialize SEC downloader.

        Args:
            config: Configuration object
            user_agent: User agent string for SEC requests
        """
        self.config = config
        self.raw_data_dir = get_raw_data_dir()
        self.downloader = Downloader(
            company_name=user_agent,
            email_address="research@example.com",  # SEC requires this
            download_folder=str(self.raw_data_dir)
        )
        self.metadata: List[Dict[str, Any]] = []

    def download_company_filings(
        self,
        company: CompanyConfig,
        filing_type: str = "10-K",
        limit: int = 10
    ) -> List[Path]:
        """
        Download filings for a single company.

        Args:
            company: Company configuration
            filing_type: Type of filing (default: 10-K)
            limit: Maximum number of filings to download

        Returns:
            List of downloaded file paths
        """
        logger.info(f"Downloading {filing_type} filings for {company.name} (CIK: {company.cik})")

        try:
            # Download filings
            self.downloader.get(
                filing_type,
                company.cik,
                amount=limit,
                after=f"{min(self.config.fiscal_years)}-01-01" if self.config.fiscal_years else None,
                before=f"{max(self.config.fiscal_years) + 1}-12-31" if self.config.fiscal_years else None
            )

            # Find downloaded files
            company_dir = self.raw_data_dir / "sec-edgar-filings" / company.cik / filing_type
            downloaded_files = []

            if company_dir.exists():
                for filing_dir in company_dir.iterdir():
                    if filing_dir.is_dir():
                        # Look for the main filing document
                        for file in filing_dir.glob("*.txt"):
                            downloaded_files.append(file)
                            self._add_metadata(company, filing_type, file)
                            break

            logger.info(f"Downloaded {len(downloaded_files)} {filing_type} filings for {company.name}")
            return downloaded_files

        except Exception as e:
            logger.error(f"Error downloading filings for {company.name}: {e}")
            return []

    def _add_metadata(self, company: CompanyConfig, filing_type: str, file_path: Path) -> None:
        """
        Add filing metadata to tracking list.

        Args:
            company: Company configuration
            filing_type: Filing type
            file_path: Path to downloaded file
        """
        # Extract accession number from directory structure
        accession_number = file_path.parent.name

        self.metadata.append({
            "company_id": company.cik,
            "company_name": company.name,
            "ticker": company.ticker,
            "filing_type": filing_type,
            "accession_number": accession_number,
            "file_path": str(file_path),
            "download_date": datetime.now().isoformat()
        })

    def download_all_companies(self, filing_type: str = "10-K") -> None:
        """
        Download filings for all configured companies.

        Args:
            filing_type: Type of filing (default: 10-K)
        """
        logger.info(f"Starting download for {len(self.config.companies)} companies")

        for company in tqdm(self.config.companies, desc="Downloading filings"):
            # Calculate limit based on fiscal years
            limit = len(self.config.fiscal_years) + 2 if self.config.fiscal_years else 5
            self.download_company_filings(company, filing_type, limit=limit)

        # Save metadata
        self.save_metadata()
        logger.info(f"Download complete. Total filings: {len(self.metadata)}")

    def save_metadata(self) -> None:
        """Save download metadata to CSV."""
        if not self.metadata:
            logger.warning("No metadata to save")
            return

        metadata_file = self.raw_data_dir / "filing_metadata.csv"
        df = pd.DataFrame(self.metadata)
        df.to_csv(metadata_file, index=False)
        logger.info(f"Saved metadata to {metadata_file}")

    def load_metadata(self) -> pd.DataFrame:
        """
        Load previously saved metadata.

        Returns:
            DataFrame with filing metadata
        """
        metadata_file = self.raw_data_dir / "filing_metadata.csv"
        if metadata_file.exists():
            return pd.DataFrame(pd.read_csv(metadata_file))
        return pd.DataFrame()

    def get_filing_path(self, company_cik: str, accession_number: str) -> Path:
        """
        Get path to a specific filing.

        Args:
            company_cik: Company CIK
            accession_number: Filing accession number

        Returns:
            Path to filing file
        """
        base_path = self.raw_data_dir / "sec-edgar-filings" / company_cik / "10-K" / accession_number
        # Look for the main document
        for file in base_path.glob("*.txt"):
            return file
        raise FileNotFoundError(f"Filing not found: {company_cik}/{accession_number}")


def main():
    """Main function to run SEC downloader."""
    from src.utils.config_loader import load_config

    # Load configuration
    config = load_config()

    if not config.companies:
        logger.error("No companies configured. Check config/companies.yaml")
        return

    logger.info(f"Configured for {len(config.companies)} companies")
    logger.info(f"Fiscal years: {config.fiscal_years}")

    # Create downloader
    downloader = SECDownloader(config)

    # Download filings
    for filing_type in config.filing_types:
        logger.info(f"Downloading {filing_type} filings...")
        downloader.download_all_companies(filing_type=filing_type)

    logger.info("Download complete!")


if __name__ == "__main__":
    main()
