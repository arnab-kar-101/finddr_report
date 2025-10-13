"""
Base classes for financial data models.

This module defines the foundational classes used across all financial data models,
including enumerations for currencies and base classes for financial metrics.
"""

from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, validator


class Currency(str, Enum):
    """Enumeration of supported currencies."""
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
    CAD = "CAD"
    AUD = "AUD"


class FinancialMetric(BaseModel):
    """
    Base class for all financial metrics with common fields.

    Example:
        >>> metric = FinancialMetric(
        ...     value=Decimal("1234.56"),
        ...     currency=Currency.USD,
        ...     fiscal_year=2023
        ... )
        >>> print(metric.value)
        1234.56
    """
    value: Decimal
    currency: Currency
    multiplier: str = "Millions"
    fiscal_year: int
    source: Optional[str] = None
    confidence: Optional[float] = None

    @validator('value')
    def round_to_two_decimals(cls, v: Decimal) -> Decimal:
        """Round value to two decimal places."""
        return v.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


class YearlyData(BaseModel):
    """
    Generic container for multi-year data.

    Example:
        >>> yearly_data = YearlyData(
        ...     data=[{"fiscal_year": 2022, "value": Decimal("1000")}]
        ... )
        >>> print(yearly_data.data[0]["fiscal_year"])
        2022
    """
    data: List[Dict[str, Any]]
