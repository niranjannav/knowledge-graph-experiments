"""
SQLAlchemy ORM models for PostgreSQL database.

These models mirror the canonical entity structure.
"""

from sqlalchemy import Column, String, Integer, Date, Numeric, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Company(Base):
    """Company table."""
    __tablename__ = 'companies'

    company_id = Column(String(20), primary_key=True)
    name = Column(String(255), nullable=False)
    ticker = Column(String(10), nullable=False, unique=True)
    cik = Column(String(20), nullable=False, unique=True)

    # Relationships
    filings = relationship("Filing", back_populates="company", cascade="all, delete-orphan")
    executives = relationship("Executive", back_populates="company", cascade="all, delete-orphan")


class Period(Base):
    """Period table."""
    __tablename__ = 'periods'

    period_id = Column(String(50), primary_key=True)
    year = Column(Integer, nullable=False)
    quarter = Column(String(10))
    start_date = Column(Date)
    end_date = Column(Date)

    # Relationships
    financials = relationship("Financial", back_populates="period")


class Filing(Base):
    """Filing table."""
    __tablename__ = 'filings'

    filing_id = Column(UUID(as_uuid=True), primary_key=True)
    company_id = Column(String(20), ForeignKey('companies.company_id', ondelete='CASCADE'), nullable=False)
    filing_type = Column(String(10), nullable=False)
    filing_date = Column(Date, nullable=False)
    fiscal_year = Column(Integer, nullable=False)
    fiscal_period = Column(String(10))
    accession_number = Column(String(50))
    source_url = Column(Text)

    # Relationships
    company = relationship("Company", back_populates="filings")
    financials = relationship("Financial", back_populates="filing", cascade="all, delete-orphan")
    executives = relationship("Executive", back_populates="filing", cascade="all, delete-orphan")
    narratives = relationship("NarrativeSection", back_populates="filing", cascade="all, delete-orphan")


class Financial(Base):
    """Financial metrics table."""
    __tablename__ = 'financials'

    metric_id = Column(UUID(as_uuid=True), primary_key=True)
    filing_id = Column(UUID(as_uuid=True), ForeignKey('filings.filing_id', ondelete='CASCADE'), nullable=False)
    period_id = Column(String(50), ForeignKey('periods.period_id', ondelete='CASCADE'), nullable=False)
    metric_name = Column(String(100), nullable=False)
    value = Column(Numeric(20, 2), nullable=False)
    unit = Column(String(20), nullable=False, default='USD')
    scale = Column(String(50))
    context = Column(Text)

    # Relationships
    filing = relationship("Filing", back_populates="financials")
    period = relationship("Period", back_populates="financials")


class Executive(Base):
    """Executive table."""
    __tablename__ = 'executives'

    executive_id = Column(UUID(as_uuid=True), primary_key=True)
    company_id = Column(String(20), ForeignKey('companies.company_id', ondelete='CASCADE'), nullable=False)
    filing_id = Column(UUID(as_uuid=True), ForeignKey('filings.filing_id', ondelete='CASCADE'), nullable=False)
    name = Column(String(255), nullable=False)
    role = Column(String(255), nullable=False)
    start_date = Column(Date)

    # Relationships
    company = relationship("Company", back_populates="executives")
    filing = relationship("Filing", back_populates="executives")


class NarrativeSection(Base):
    """Narrative section table."""
    __tablename__ = 'narrative_sections'

    section_id = Column(UUID(as_uuid=True), primary_key=True)
    filing_id = Column(UUID(as_uuid=True), ForeignKey('filings.filing_id', ondelete='CASCADE'), nullable=False)
    section_name = Column(String(255), nullable=False)
    section_number = Column(String(50))
    text = Column(Text, nullable=False)
    word_count = Column(Integer)

    # Relationships
    filing = relationship("Filing", back_populates="narratives")
