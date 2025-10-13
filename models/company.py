"""
Company-specific data models for FINDDR.

This module defines Pydantic models for company information including
overview, risk factors, corporate governance, future outlook, and
comprehensive financial data structures.
"""

from decimal import Decimal
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, validator

from finddr.models.financial import (
    IncomeStatement,
    BalanceSheet,
    CashFlowStatement,
    FinancialRatios,
    OperatingPerformance
)


class CompanyOverview(BaseModel):
    """
    Company information and business description.

    Example:
        >>> overview = CompanyOverview(
        ...     company_name="Acme Corp",
        ...     industry="Technology",
        ...     business_description="Provider of cloud solutions"
        ... )
        >>> print(overview.company_name)
        Acme Corp
    """
    company_name: str
    industry: str
    business_description: str
    headquarters_location: Optional[str] = None
    founded_year: Optional[int] = None
    key_products_services: Optional[List[str]] = None
    target_markets: Optional[List[str]] = None


class RiskFactors(BaseModel):
    """
    Risk assessment and mitigation strategies.

    Example:
        >>> risk = RiskFactors(
        ...     primary_risks=["Market volatility", "Regulatory changes"],
        ...     mitigation_strategies=["Diversification", "Compliance program"]
        ... )
        >>> print(risk.primary_risks[0])
        Market volatility
    """
    primary_risks: List[str]
    mitigation_strategies: List[str]
    risk_assessment_score: Optional[Decimal] = None
    regulatory_compliance_status: Optional[str] = None


class CorporateGovernance(BaseModel):
    """
    Executive information and board structure.

    Example:
        >>> governance = CorporateGovernance(
        ...     ceo_name="John Doe",
        ...     board_members=["Alice Smith", "Bob Johnson"],
        ...     audit_committee=["Carol Brown"]
        ... )
        >>> print(governance.ceo_name)
        John Doe
    """
    ceo_name: str
    board_members: List[str]
    audit_committee: List[str]
    compensation_committee: List[str]
    executive_officers: Optional[List[str]] = None
    board_structure: Optional[str] = None


class FutureOutlook(BaseModel):
    """
    Strategic plans and growth projections.

    Example:
        >>> outlook = FutureOutlook(
        ...     strategic_initiatives=["Expansion", "Innovation"],
        ...     projected_revenue_growth=Decimal("0.15"),
        ...     investment_plans=["New product line", "Technology upgrade"]
        ... )
        >>> print(outlook.projected_revenue_growth)
        0.15
    """
    strategic_initiatives: List[str]
    projected_revenue_growth: Optional[Decimal] = None
    investment_plans: List[str]
    market_expansion_plans: Optional[List[str]] = None
    innovation_projects: Optional[List[str]] = None


class CompanyFinancials(BaseModel):
    """
    Complete financial picture combining all components.

    Example:
        >>> income = IncomeStatement(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     revenue=Decimal("10000")
        ... )
        >>> balance = BalanceSheet(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     total_assets=Decimal("5000")
        ... )
        >>> cashflow = CashFlowStatement(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     operating_cash_flow=Decimal("1000")
        ... )
        >>> company_financials = CompanyFinancials(
        ...     company_name="Acme Corp",
        ...     fiscal_year=2023,
        ...     income_statement=income,
        ...     balance_sheet=balance,
        ...     cash_flow_statement=cashflow
        ... )
        >>> print(company_financials.income_statement.revenue)
        10000
    """
    company_name: str
    fiscal_year: int
    income_statement: IncomeStatement
    balance_sheet: BalanceSheet
    cash_flow_statement: CashFlowStatement
    financial_ratios: Optional[FinancialRatios] = None
    operating_performance: Optional[OperatingPerformance] = None
    company_overview: Optional[CompanyOverview] = None
    risk_factors: Optional[RiskFactors] = None
    corporate_governance: Optional[CorporateGovernance] = None
    future_outlook: Optional[FutureOutlook] = None

    @validator('financial_ratios', always=True)
    def calculate_ratios(cls, v: Optional[FinancialRatios], values: dict) -> Optional[FinancialRatios]:
        """Automatically calculate financial ratios from income and balance sheets."""
        if v is not None:
            return v
        if 'income_statement' in values and 'balance_sheet' in values:
            income = values['income_statement']
            balance = values['balance_sheet']
            if isinstance(income, IncomeStatement) and isinstance(balance, BalanceSheet):
                return FinancialRatios.from_statements(income, balance)
        return None

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the entire financial data structure to a dictionary.

        Returns:
            Dictionary representation of the financial data
        """
        # TODO: Integrate with actual RAG backend for enhanced data processing
        result = self.dict()
        # Additional processing could be done here for report generation
        return result


class FinancialStatementValidator:
    """
    Validation utilities for financial consistency.

    Example:
        >>> validator = FinancialStatementValidator()
        >>> # Validation logic would go here
        >>> pass
    """

    @staticmethod
    def validate_balance_sheet_integrity(balance_sheet: BalanceSheet) -> bool:
        """
        Validate that balance sheet balances (assets = liabilities + equity).

        Args:
            balance_sheet: Balance sheet to validate

        Returns:
            True if balanced, False otherwise
        """
        # TODO: Integrate with actual validation backend for comprehensive checks
        if balance_sheet.total_assets is not None and balance_sheet.total_liabilities_and_equity is not None:
            # Allow for small rounding differences
            diff = abs(balance_sheet.total_assets - balance_sheet.total_liabilities_and_equity)
            return diff < Decimal("0.01")
        return True

    @staticmethod
    def validate_income_statement_integrity(income_statement: IncomeStatement) -> bool:
        """
        Validate income statement relationships.

        Args:
            income_statement: Income statement to validate

        Returns:
            True if consistent, False otherwise
        """
        # TODO: Integrate with actual validation backend for comprehensive checks
        # Check that gross profit <= revenue
        if (income_statement.revenue is not None and
            income_statement.gross_profit is not None and
            income_statement.revenue != 0):
            if income_statement.gross_profit > income_statement.revenue:
                return False
        return True
