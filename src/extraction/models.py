"""
Pydantic models for canonical entities extracted from SEC filings.

These models ensure data consistency across all three systems:
- Knowledge Graph (Neo4j)
- SQL Database (PostgreSQL)
- Vector Store (FAISS)
"""

from typing import Optional, List, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class FilingType(str, Enum):
    """Supported SEC filing types."""
    TEN_K = "10-K"
    TEN_Q = "10-Q"
    EIGHT_K = "8-K"


class Quarter(str, Enum):
    """Fiscal quarters."""
    Q1 = "Q1"
    Q2 = "Q2"
    Q3 = "Q3"
    Q4 = "Q4"
    FY = "FY"  # Full year


class Company(BaseModel):
    """Company entity with unique identifier."""
    company_id: str = Field(..., description="Unique company identifier (UUID or CIK)")
    name: str = Field(..., description="Company legal name")
    ticker: str = Field(..., description="Stock ticker symbol")
    cik: str = Field(..., description="SEC Central Index Key")

    @field_validator('cik')
    @classmethod
    def validate_cik(cls, v: str) -> str:
        """Ensure CIK is 10 digits with leading zeros."""
        return v.zfill(10)

    class Config:
        json_schema_extra = {
            "example": {
                "company_id": "0000320193",
                "name": "Apple Inc.",
                "ticker": "AAPL",
                "cik": "0000320193"
            }
        }


class Filing(BaseModel):
    """SEC filing metadata."""
    filing_id: str = Field(..., description="Unique filing identifier (UUID)")
    company_id: str = Field(..., description="Reference to company")
    filing_type: FilingType = Field(..., description="Type of SEC filing")
    filing_date: date = Field(..., description="Date of filing")
    fiscal_year: int = Field(..., description="Fiscal year covered")
    fiscal_period: Optional[Quarter] = Field(None, description="Fiscal period (Q1-Q4 or FY)")
    accession_number: Optional[str] = Field(None, description="SEC accession number")
    source_url: Optional[str] = Field(None, description="URL to source filing")

    class Config:
        json_schema_extra = {
            "example": {
                "filing_id": "550e8400-e29b-41d4-a716-446655440000",
                "company_id": "0000320193",
                "filing_type": "10-K",
                "filing_date": "2023-10-27",
                "fiscal_year": 2023,
                "fiscal_period": "FY",
                "accession_number": "0000320193-23-000106"
            }
        }


class Period(BaseModel):
    """Time period for financial data."""
    period_id: str = Field(..., description="Unique period identifier")
    year: int = Field(..., description="Fiscal year")
    quarter: Optional[Quarter] = Field(None, description="Fiscal quarter")
    start_date: Optional[date] = Field(None, description="Period start date")
    end_date: Optional[date] = Field(None, description="Period end date")

    class Config:
        json_schema_extra = {
            "example": {
                "period_id": "2023-FY",
                "year": 2023,
                "quarter": "FY",
                "start_date": "2022-09-25",
                "end_date": "2023-09-30"
            }
        }


class FinancialMetric(BaseModel):
    """Financial metric with value and metadata."""
    metric_id: str = Field(..., description="Unique metric identifier (UUID)")
    filing_id: str = Field(..., description="Reference to filing")
    period_id: str = Field(..., description="Reference to period")
    metric_name: str = Field(..., description="Standardized metric name")
    value: float = Field(..., description="Metric value")
    unit: str = Field(default="USD", description="Unit of measurement")
    scale: Optional[str] = Field(None, description="Scale factor (e.g., 'millions', 'billions')")
    context: Optional[str] = Field(None, description="Additional context or notes")

    class Config:
        json_schema_extra = {
            "example": {
                "metric_id": "650e8400-e29b-41d4-a716-446655440001",
                "filing_id": "550e8400-e29b-41d4-a716-446655440000",
                "period_id": "2023-FY",
                "metric_name": "Revenue",
                "value": 383285000000,
                "unit": "USD",
                "scale": "actual"
            }
        }


class Executive(BaseModel):
    """Company executive information."""
    executive_id: str = Field(..., description="Unique executive identifier (UUID)")
    company_id: str = Field(..., description="Reference to company")
    filing_id: str = Field(..., description="Reference to filing where mentioned")
    name: str = Field(..., description="Executive full name")
    role: str = Field(..., description="Executive role/title")
    start_date: Optional[date] = Field(None, description="Role start date")

    class Config:
        json_schema_extra = {
            "example": {
                "executive_id": "750e8400-e29b-41d4-a716-446655440002",
                "company_id": "0000320193",
                "filing_id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Tim Cook",
                "role": "Chief Executive Officer"
            }
        }


class NarrativeSection(BaseModel):
    """Narrative text section from filing."""
    section_id: str = Field(..., description="Unique section identifier (UUID)")
    filing_id: str = Field(..., description="Reference to filing")
    section_name: str = Field(..., description="Section name/type")
    section_number: Optional[str] = Field(None, description="Item number (e.g., 'Item 1', 'Item 1A')")
    text: str = Field(..., description="Section text content")
    word_count: Optional[int] = Field(None, description="Word count")

    @field_validator('word_count', mode='before')
    @classmethod
    def calculate_word_count(cls, v: Optional[int], info) -> int:
        """Calculate word count if not provided."""
        if v is None and 'text' in info.data:
            return len(info.data['text'].split())
        return v or 0

    class Config:
        json_schema_extra = {
            "example": {
                "section_id": "850e8400-e29b-41d4-a716-446655440003",
                "filing_id": "550e8400-e29b-41d4-a716-446655440000",
                "section_name": "Business",
                "section_number": "Item 1",
                "text": "Apple Inc. designs, manufactures, and markets smartphones...",
                "word_count": 5000
            }
        }


class CanonicalData(BaseModel):
    """Container for all canonical extracted data."""
    companies: List[Company] = Field(default_factory=list)
    filings: List[Filing] = Field(default_factory=list)
    periods: List[Period] = Field(default_factory=list)
    financials: List[FinancialMetric] = Field(default_factory=list)
    executives: List[Executive] = Field(default_factory=list)
    narratives: List[NarrativeSection] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Extraction metadata")

    def to_json_files(self, output_dir: str) -> None:
        """Export to separate JSON files."""
        import json
        from pathlib import Path

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Export each entity type
        (output_path / "companies.json").write_text(
            json.dumps([c.model_dump() for c in self.companies], indent=2, default=str)
        )
        (output_path / "filings.json").write_text(
            json.dumps([f.model_dump() for f in self.filings], indent=2, default=str)
        )
        (output_path / "periods.json").write_text(
            json.dumps([p.model_dump() for p in self.periods], indent=2, default=str)
        )
        (output_path / "financials.json").write_text(
            json.dumps([f.model_dump() for f in self.financials], indent=2, default=str)
        )
        (output_path / "executives.json").write_text(
            json.dumps([e.model_dump() for e in self.executives], indent=2, default=str)
        )
        (output_path / "narratives.json").write_text(
            json.dumps([n.model_dump() for n in self.narratives], indent=2, default=str)
        )
        (output_path / "metadata.json").write_text(
            json.dumps(self.metadata, indent=2, default=str)
        )

    @classmethod
    def from_json_files(cls, input_dir: str) -> 'CanonicalData':
        """Load from separate JSON files."""
        import json
        from pathlib import Path

        input_path = Path(input_dir)

        def load_json(filename: str) -> List[Dict]:
            file_path = input_path / filename
            if file_path.exists():
                return json.loads(file_path.read_text())
            return []

        return cls(
            companies=[Company(**c) for c in load_json("companies.json")],
            filings=[Filing(**f) for f in load_json("filings.json")],
            periods=[Period(**p) for p in load_json("periods.json")],
            financials=[FinancialMetric(**f) for f in load_json("financials.json")],
            executives=[Executive(**e) for e in load_json("executives.json")],
            narratives=[NarrativeSection(**n) for n in load_json("narratives.json")],
            metadata=load_json("metadata.json") or {}
        )

    class Config:
        json_schema_extra = {
            "description": "Complete set of canonical entities extracted from SEC filings"
        }
