"""
Simplified extractors for SEC filings.

This module provides extractors for all entity types from 10-K filings.
"""

import re
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from datetime import date, datetime
from bs4 import BeautifulSoup

from src.extraction.models import (
    Company, Filing, Period, FinancialMetric, Executive, NarrativeSection,
    FilingType, Quarter
)
from src.utils.logger import get_default_logger

logger = get_default_logger(__name__)


class FilingParser:
    """Base parser for SEC filings."""

    def __init__(self, filing_path: Path):
        """
        Initialize parser with filing file.

        Args:
            filing_path: Path to SEC filing file
        """
        self.filing_path = filing_path
        self.content = self._load_content()
        self.soup = BeautifulSoup(self.content, 'html.parser')

    def _load_content(self) -> str:
        """Load filing content."""
        try:
            return self.filing_path.read_text(encoding='utf-8', errors='ignore')
        except Exception as e:
            logger.error(f"Error loading {self.filing_path}: {e}")
            return ""


class CompanyExtractor:
    """Extract company information from SEC filing."""

    @staticmethod
    def extract(filing_path: Path, cik: str, name: str, ticker: str) -> Company:
        """
        Extract company entity.

        Args:
            filing_path: Path to filing
            cik: Company CIK (string or int)
            name: Company name
            ticker: Stock ticker

        Returns:
            Company object
        """
        # Ensure CIK is a string and pad to 10 digits
        cik_str = str(cik).zfill(10)

        return Company(
            company_id=cik_str,
            name=name,
            ticker=ticker,
            cik=cik_str
        )


class FilingExtractor:
    """Extract filing metadata."""

    @staticmethod
    def extract(
        filing_path: Path,
        company_id: str,
        accession_number: str
    ) -> Optional[Filing]:
        """
        Extract filing metadata.

        Args:
            filing_path: Path to filing
            company_id: Company identifier
            accession_number: SEC accession number

        Returns:
            Filing object or None
        """
        try:
            parser = FilingParser(filing_path)

            # Extract filing date from header
            filing_date_match = re.search(r'FILED AS OF DATE:\s*(\d{8})', parser.content)
            if filing_date_match:
                date_str = filing_date_match.group(1)
                filing_date = datetime.strptime(date_str, '%Y%m%d').date()
            else:
                # Fallback: use file modification date
                filing_date = date.fromtimestamp(filing_path.stat().st_mtime)

            # Extract fiscal year
            fiscal_year_match = re.search(r'FISCAL YEAR END:\s*(\d{4})', parser.content)
            fiscal_year = int(fiscal_year_match.group(1)) if fiscal_year_match else filing_date.year

            filing_id = str(uuid.uuid4())

            return Filing(
                filing_id=filing_id,
                company_id=company_id,
                filing_type=FilingType.TEN_K,
                filing_date=filing_date,
                fiscal_year=fiscal_year,
                fiscal_period=Quarter.FY,
                accession_number=accession_number,
                source_url=f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={company_id}&type=10-K&dateb=&owner=exclude&count=100"
            )

        except Exception as e:
            logger.error(f"Error extracting filing metadata from {filing_path}: {e}")
            return None


class PeriodExtractor:
    """Extract time periods."""

    @staticmethod
    def extract_from_filing(filing: Filing) -> Period:
        """
        Create period from filing.

        Args:
            filing: Filing object

        Returns:
            Period object
        """
        return Period(
            period_id=f"{filing.fiscal_year}-FY",
            year=filing.fiscal_year,
            quarter=Quarter.FY,
            end_date=filing.filing_date
        )


class FinancialExtractor:
    """Extract financial metrics from XBRL-formatted SEC filings."""

    # XBRL tags mapping to friendly metric names
    # Format: metric_name -> list of XBRL tag patterns
    XBRL_METRIC_TAGS = {
        "Revenue": [
            r'us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax',
            r'us-gaap:Revenues',
            r'us-gaap:SalesRevenueNet',
            r'us-gaap:RevenueFromContractWithCustomerIncludingAssessedTax',
        ],
        "Net Income": [
            r'us-gaap:NetIncomeLoss',
            r'us-gaap:ProfitLoss',
            r'us-gaap:NetIncomeLossAvailableToCommonStockholdersBasic',
        ],
        "Total Assets": [
            r'us-gaap:Assets',
        ],
        "Total Liabilities": [
            r'us-gaap:Liabilities',
            r'us-gaap:LiabilitiesAndStockholdersEquity',
        ],
        "Operating Cash Flow": [
            r'us-gaap:NetCashProvidedByUsedInOperatingActivities',
        ],
        "Total Equity": [
            r'us-gaap:StockholdersEquity',
            r'us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest',
        ],
        "Gross Profit": [
            r'us-gaap:GrossProfit',
        ],
        "Operating Income": [
            r'us-gaap:OperatingIncomeLoss',
        ],
        "Earnings Per Share": [
            r'us-gaap:EarningsPerShareBasic',
        ],
    }

    @staticmethod
    def extract(
        filing_path: Path,
        filing_id: str,
        period_id: str
    ) -> List[FinancialMetric]:
        """
        Extract financial metrics from XBRL-formatted SEC filing.

        Args:
            filing_path: Path to filing
            filing_id: Filing identifier
            period_id: Period identifier

        Returns:
            List of FinancialMetric objects
        """
        metrics = []
        parser = FilingParser(filing_path)
        content = parser.content

        # Track which metrics we've already found to avoid duplicates
        found_metrics = set()

        for metric_name, xbrl_tags in FinancialExtractor.XBRL_METRIC_TAGS.items():
            if metric_name in found_metrics:
                continue

            for tag in xbrl_tags:
                # Pattern to match XBRL inline format: name="us-gaap:Tag" ... scale="X" ...>VALUE<
                # The scale attribute indicates: 6 = millions, 9 = billions, 3 = thousands
                # Example: us-gaap:NetIncomeLoss" format="ixt:num-dot-decimal" scale="6" id="f-102">93,736<
                pattern = rf'{tag}"[^>]*?scale="(\d+)"[^>]*>([0-9,.-]+)<'

                matches = re.findall(pattern, content, re.IGNORECASE)

                # If no scale attribute, try pattern without scale
                if not matches:
                    pattern_no_scale = rf'{tag}"[^>]*>([0-9,.-]+)<'
                    matches_no_scale = re.findall(pattern_no_scale, content, re.IGNORECASE)
                    # Convert to same format with empty scale
                    matches = [('', m) for m in matches_no_scale]

                if matches:
                    # Take the first valid match (usually the most recent/relevant value)
                    for scale_str, value_str in matches:
                        try:
                            # Clean up value string
                            value_str = value_str.replace(',', '').strip()
                            if not value_str or value_str == '-':
                                continue

                            value = float(value_str)

                            # Apply scale multiplier
                            # scale="6" means millions, scale="9" means billions
                            if scale_str:
                                scale_factor = int(scale_str)
                                value = value * (10 ** scale_factor)
                                scale = f"10^{scale_factor}"
                            else:
                                scale = "actual"

                            # Skip negative values for certain metrics or very small values
                            if value <= 0 and metric_name in ["Revenue", "Total Assets"]:
                                continue

                            metrics.append(FinancialMetric(
                                metric_id=str(uuid.uuid4()),
                                filing_id=filing_id,
                                period_id=period_id,
                                metric_name=metric_name,
                                value=value,
                                unit="USD",
                                scale=scale
                            ))
                            found_metrics.add(metric_name)
                            break  # Found valid value for this metric

                        except (ValueError, TypeError) as e:
                            logger.debug(f"Error parsing {metric_name} value '{value_str}': {e}")
                            continue

                    if metric_name in found_metrics:
                        break  # Move to next metric

        # Fallback: try plain text patterns if XBRL didn't work
        if not metrics:
            metrics = FinancialExtractor._extract_from_text(content, filing_id, period_id)

        return metrics

    @staticmethod
    def _extract_from_text(
        content: str,
        filing_id: str,
        period_id: str
    ) -> List[FinancialMetric]:
        """Fallback extraction from plain text patterns."""
        metrics = []

        # Plain text patterns as fallback
        text_patterns = {
            "Revenue": [
                r'(?:Total\s+)?(?:net\s+)?(?:revenues?|sales)[:\s]+\$?\s*([\d,]+(?:\.\d+)?)\s*(?:million|billion)?',
            ],
            "Net Income": [
                r'Net\s+(?:income|earnings)[:\s]+\$?\s*([\d,]+(?:\.\d+)?)\s*(?:million|billion)?',
            ],
        }

        for metric_name, patterns in text_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    try:
                        value_str = match.group(1).replace(',', '')
                        value = float(value_str)

                        # Check if "billion" or "million" follows
                        context = content[match.end():match.end()+20].lower()
                        if 'billion' in context:
                            value *= 1e9
                            scale = "billions"
                        elif 'million' in context:
                            value *= 1e6
                            scale = "millions"
                        else:
                            scale = "actual"

                        metrics.append(FinancialMetric(
                            metric_id=str(uuid.uuid4()),
                            filing_id=filing_id,
                            period_id=period_id,
                            metric_name=metric_name,
                            value=value,
                            unit="USD",
                            scale=scale
                        ))
                        break
                    except Exception as e:
                        logger.debug(f"Error parsing text pattern for {metric_name}: {e}")
                        continue

        return metrics


class ExecutiveExtractor:
    """Extract executive information."""

    EXECUTIVE_ROLES = ["CEO", "CFO", "COO", "CTO", "Chief Executive Officer",
                       "Chief Financial Officer", "Chief Operating Officer",
                       "Chief Technology Officer", "President"]

    @staticmethod
    def extract(
        filing_path: Path,
        company_id: str,
        filing_id: str
    ) -> List[Executive]:
        """
        Extract executives (simplified).

        Args:
            filing_path: Path to filing
            company_id: Company identifier
            filing_id: Filing identifier

        Returns:
            List of Executive objects
        """
        executives = []
        parser = FilingParser(filing_path)

        # Look for executive mentions in text
        for role in ExecutiveExtractor.EXECUTIVE_ROLES:
            pattern = r'([A-Z][a-z]+\s+[A-Z][a-z]+),?\s+(?:is\s+)?(?:our\s+)?' + re.escape(role)
            matches = re.findall(pattern, parser.content)

            for name in set(matches):  # Remove duplicates
                executives.append(Executive(
                    executive_id=str(uuid.uuid4()),
                    company_id=company_id,
                    filing_id=filing_id,
                    name=name.strip(),
                    role=role
                ))

        return executives[:10]  # Limit to top 10


class NarrativeExtractor:
    """Extract narrative sections."""

    SECTIONS = {
        "Item 1": "Business",
        "Item 1A": "Risk Factors",
        "Item 7": "Management Discussion and Analysis",
        "Item 8": "Financial Statements"
    }

    @staticmethod
    def extract(
        filing_path: Path,
        filing_id: str
    ) -> List[NarrativeSection]:
        """
        Extract narrative sections.

        Args:
            filing_path: Path to filing
            filing_id: Filing identifier

        Returns:
            List of NarrativeSection objects
        """
        narratives = []
        parser = FilingParser(filing_path)

        for item_number, section_name in NarrativeExtractor.SECTIONS.items():
            # Pattern to find section
            pattern = rf'{re.escape(item_number)}\.?\s+{re.escape(section_name)}\s+(.*?)(?=Item\s+\d+[A-Z]?\.|\Z)'

            match = re.search(pattern, parser.content, re.DOTALL | re.IGNORECASE)
            if match:
                text = match.group(1).strip()

                # Clean up text
                text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
                text = text[:50000]  # Limit length

                if len(text) > 100:  # Only include if substantial
                    narratives.append(NarrativeSection(
                        section_id=str(uuid.uuid4()),
                        filing_id=filing_id,
                        section_name=section_name,
                        section_number=item_number,
                        text=text
                    ))

        return narratives


def extract_all_from_filing(
    filing_path: Path,
    company_cik: str,
    company_name: str,
    company_ticker: str,
    accession_number: str
) -> Tuple[Company, Optional[Filing], Period, List[FinancialMetric], List[Executive], List[NarrativeSection]]:
    """
    Extract all entities from a single filing.

    Args:
        filing_path: Path to filing
        company_cik: Company CIK
        company_name: Company name
        company_ticker: Company ticker
        accession_number: SEC accession number

    Returns:
        Tuple of (company, filing, period, financials, executives, narratives)
    """
    logger.info(f"Extracting from {filing_path.name}")

    # Extract company
    company = CompanyExtractor.extract(filing_path, company_cik, company_name, company_ticker)

    # Extract filing
    filing = FilingExtractor.extract(filing_path, company.company_id, accession_number)
    if not filing:
        return company, None, None, [], [], []

    # Extract period
    period = PeriodExtractor.extract_from_filing(filing)

    # Extract financials
    financials = FinancialExtractor.extract(filing_path, filing.filing_id, period.period_id)

    # Extract executives
    executives = ExecutiveExtractor.extract(filing_path, company.company_id, filing.filing_id)

    # Extract narratives
    narratives = NarrativeExtractor.extract(filing_path, filing.filing_id)

    logger.info(f"Extracted: {len(financials)} financials, {len(executives)} executives, {len(narratives)} narratives")

    return company, filing, period, financials, executives, narratives
