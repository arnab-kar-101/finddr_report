"""
Financial statement models for FINDDR.

This module defines Pydantic models for financial statements including
income statements, balance sheets, cash flow statements, and financial ratios.
"""

from decimal import Decimal
from typing import Optional
from pydantic import validator

from finddr.models.base import FinancialMetric


class IncomeStatement(FinancialMetric):
    """
    Comprehensive income statement model with calculated properties.

    Example:
        >>> income = IncomeStatement(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     revenue=Decimal("10000"),
        ...     cost_of_goods_sold=Decimal("6000"),
        ...     operating_expenses=Decimal("2000"),
        ...     income_tax_expense=Decimal("500")
        ... )
        >>> print(income.gross_margin)
        0.4
    """
    revenue: Decimal
    cost_of_goods_sold: Optional[Decimal] = None
    gross_profit: Optional[Decimal] = None
    operating_expenses: Optional[Decimal] = None
    operating_income: Optional[Decimal] = None
    income_before_taxes: Optional[Decimal] = None
    income_tax_expense: Optional[Decimal] = None
    net_income: Optional[Decimal] = None
    interest_expense: Optional[Decimal] = None

    @property
    def gross_margin(self) -> Optional[Decimal]:
        """Calculate gross margin as gross profit / revenue."""
        if self.revenue == 0:
            return None
        if self.gross_profit is not None:
            return self.gross_profit / self.revenue
        elif self.cost_of_goods_sold is not None:
            gross_profit = self.revenue - self.cost_of_goods_sold
            return gross_profit / self.revenue
        return None

    @property
    def operating_margin(self) -> Optional[Decimal]:
        """Calculate operating margin as operating income / revenue."""
        if self.revenue == 0:
            return None
        if self.operating_income is not None:
            return self.operating_income / self.revenue
        return None

    @property
    def net_profit_margin(self) -> Optional[Decimal]:
        """Calculate net profit margin as net income / revenue."""
        if self.revenue == 0:
            return None
        if self.net_income is not None:
            return self.net_income / self.revenue
        return None

    @property
    def effective_tax_rate(self) -> Optional[Decimal]:
        """Calculate effective tax rate as income tax expense / income before taxes."""
        if self.income_before_taxes is not None and self.income_before_taxes != 0:
            return self.income_tax_expense / self.income_before_taxes if self.income_tax_expense else None
        return None

    @validator('gross_profit', always=True)
    def calculate_gross_profit(cls, v: Optional[Decimal], values: dict) -> Optional[Decimal]:
        """Calculate gross profit if not provided."""
        if v is not None:
            return v
        if 'revenue' in values and 'cost_of_goods_sold' in values:
            if values['revenue'] is not None and values['cost_of_goods_sold'] is not None:
                return values['revenue'] - values['cost_of_goods_sold']
        return None

    @validator('operating_income', always=True)
    def calculate_operating_income(cls, v: Optional[Decimal], values: dict) -> Optional[Decimal]:
        """Calculate operating income if not provided."""
        if v is not None:
            return v
        if 'gross_profit' in values and 'operating_expenses' in values:
            if values['gross_profit'] is not None and values['operating_expenses'] is not None:
                return values['gross_profit'] - values['operating_expenses']
        return None

    @validator('net_income', always=True)
    def calculate_net_income(cls, v: Optional[Decimal], values: dict) -> Optional[Decimal]:
        """Calculate net income if not provided."""
        if v is not None:
            return v
        if 'income_before_taxes' in values and 'income_tax_expense' in values:
            if values['income_before_taxes'] is not None and values['income_tax_expense'] is not None:
                return values['income_before_taxes'] - values['income_tax_expense']
        return None


class BalanceSheet(FinancialMetric):
    """
    Balance sheet model with validation and calculated fields.

    Example:
        >>> balance = BalanceSheet(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     total_assets=Decimal("5000"),
        ...     total_current_assets=Decimal("3000"),
        ...     total_liabilities=Decimal("2000"),
        ...     shareholders_equity=Decimal("3000")
        ... )
        >>> print(balance.working_capital)
        3000
    """
    total_assets: Optional[Decimal] = None
    total_current_assets: Optional[Decimal] = None
    cash_and_equivalents: Optional[Decimal] = None
    accounts_receivable: Optional[Decimal] = None
    inventories: Optional[Decimal] = None
    prepaid_expenses: Optional[Decimal] = None
    total_non_current_assets: Optional[Decimal] = None
    total_liabilities: Optional[Decimal] = None
    total_current_liabilities: Optional[Decimal] = None
    total_non_current_liabilities: Optional[Decimal] = None
    shareholders_equity: Optional[Decimal] = None
    total_liabilities_and_equity: Optional[Decimal] = None

    @property
    def working_capital(self) -> Optional[Decimal]:
        """Calculate working capital as current assets - current liabilities."""
        if self.total_current_assets is not None and self.total_current_liabilities is not None:
            return self.total_current_assets - self.total_current_liabilities
        return None

    @property
    def debt_to_equity_ratio(self) -> Optional[Decimal]:
        """Calculate debt-to-equity ratio as total liabilities / shareholders equity."""
        if self.shareholders_equity is not None and self.shareholders_equity != 0:
            if self.total_liabilities is not None:
                return self.total_liabilities / self.shareholders_equity
        return None

    @property
    def current_ratio(self) -> Optional[Decimal]:
        """Calculate current ratio as current assets / current liabilities."""
        if self.total_current_liabilities is not None and self.total_current_liabilities != 0:
            if self.total_current_assets is not None:
                return self.total_current_assets / self.total_current_liabilities
        return None

    @property
    def quick_ratio(self) -> Optional[Decimal]:
        """Calculate quick ratio as (current assets - inventories) / current liabilities."""
        if self.total_current_liabilities is not None and self.total_current_liabilities != 0:
            if self.total_current_assets is not None and self.inventories is not None:
                numerator = self.total_current_assets - self.inventories
                return numerator / self.total_current_liabilities
        return None

    @validator('total_liabilities_and_equity', always=True)
    def calculate_total_liabilities_and_equity(cls, v: Optional[Decimal], values: dict) -> Optional[Decimal]:
        """Calculate total liabilities and equity if not provided."""
        if v is not None:
            return v
        if 'total_liabilities' in values and 'shareholders_equity' in values:
            if values['total_liabilities'] is not None and values['shareholders_equity'] is not None:
                return values['total_liabilities'] + values['shareholders_equity']
        return None


class CashFlowStatement(FinancialMetric):
    """
    Cash flow statement with derived metrics.

    Example:
        >>> cashflow = CashFlowStatement(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     operating_cash_flow=Decimal("1000"),
        ...     investing_cash_flow=Decimal("-500"),
        ...     financing_cash_flow=Decimal("-300")
        ... )
        >>> print(cashflow.total_cash_flow)
        200
    """
    operating_cash_flow: Optional[Decimal] = None
    investing_cash_flow: Optional[Decimal] = None
    financing_cash_flow: Optional[Decimal] = None
    free_cash_flow: Optional[Decimal] = None
    depreciation_amortization: Optional[Decimal] = None
    net_income: Optional[Decimal] = None

    @property
    def total_cash_flow(self) -> Optional[Decimal]:
        """Calculate total cash flow as sum of all cash flows."""
        result = Decimal("0")
        has_value = False

        if self.operating_cash_flow is not None:
            result += self.operating_cash_flow
            has_value = True

        if self.investing_cash_flow is not None:
            result += self.investing_cash_flow
            has_value = True

        if self.financing_cash_flow is not None:
            result += self.financing_cash_flow
            has_value = True

        return result if has_value else None

    @validator('free_cash_flow', always=True)
    def calculate_free_cash_flow(cls, v: Optional[Decimal], values: dict) -> Optional[Decimal]:
        """Calculate free cash flow if not provided."""
        if v is not None:
            return v
        if 'operating_cash_flow' in values and 'depreciation_amortization' in values:
            if values['operating_cash_flow'] is not None and values['depreciation_amortization'] is not None:
                # Free cash flow = Operating cash flow - Capital expenditures
                # For simplicity, we'll assume depreciation/amortization represents capex
                return values['operating_cash_flow'] - values['depreciation_amortization']
        return None


class FinancialRatios(FinancialMetric):
    """
    Financial ratios calculated from core statements.

    Example:
        >>> income = IncomeStatement(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     revenue=Decimal("10000"),
        ...     gross_profit=Decimal("4000"),
        ...     operating_income=Decimal("2000"),
        ...     net_income=Decimal("1000")
        ... )
        >>> balance = BalanceSheet(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     total_assets=Decimal("5000"),
        ...     total_current_assets=Decimal("3000"),
        ...     total_liabilities=Decimal("2000"),
        ...     shareholders_equity=Decimal("3000")
        ... )
        >>> ratios = FinancialRatios.from_statements(income, balance)
        >>> print(ratios.gross_margin)
        0.4
    """
    gross_margin: Optional[Decimal] = None
    operating_margin: Optional[Decimal] = None
    net_profit_margin: Optional[Decimal] = None
    current_ratio: Optional[Decimal] = None
    quick_ratio: Optional[Decimal] = None
    debt_to_equity: Optional[Decimal] = None
    return_on_equity: Optional[Decimal] = None
    return_on_assets: Optional[Decimal] = None
    interest_coverage: Optional[Decimal] = None
    asset_turnover: Optional[Decimal] = None
    effective_tax_rate: Optional[Decimal] = None

    @classmethod
    def from_statements(cls, income: IncomeStatement, balance: BalanceSheet) -> 'FinancialRatios':
        """
        Create financial ratios from income and balance statements.

        Args:
            income: Income statement data
            balance: Balance sheet data

        Returns:
            FinancialRatios instance with calculated values
        """
        # Calculate basic ratios from income statement
        gross_margin = income.gross_margin
        operating_margin = income.operating_margin
        net_profit_margin = income.net_profit_margin
        effective_tax_rate = income.effective_tax_rate

        # Calculate ratios from balance sheet
        current_ratio = balance.current_ratio
        quick_ratio = balance.quick_ratio
        debt_to_equity = balance.debt_to_equity_ratio

        # Calculate ROE and ROA
        roe = None
        roa = None
        if balance.shareholders_equity is not None and balance.shareholders_equity != 0:
            if income.net_income is not None:
                roe = income.net_income / balance.shareholders_equity

        if balance.total_assets is not None and balance.total_assets != 0:
            if income.net_income is not None:
                roa = income.net_income / balance.total_assets

        # Asset turnover
        asset_turnover = None
        if balance.total_assets is not None and balance.total_assets != 0 and income.revenue is not None:
            asset_turnover = income.revenue / balance.total_assets

        # Interest coverage
        interest_coverage = None
        if income.operating_income is not None and income.interest_expense is not None:
            if income.interest_expense != 0:
                interest_coverage = income.operating_income / income.interest_expense

        return cls(
            fiscal_year=income.fiscal_year,
            currency=income.currency,
            gross_margin=gross_margin,
            operating_margin=operating_margin,
            net_profit_margin=net_profit_margin,
            current_ratio=current_ratio,
            quick_ratio=quick_ratio,
            debt_to_equity=debt_to_equity,
            return_on_equity=roe,
            return_on_assets=roa,
            interest_coverage=interest_coverage,
            asset_turnover=asset_turnover,
            effective_tax_rate=effective_tax_rate
        )


class OperatingPerformance(FinancialMetric):
    """
    Segment and operational performance metrics.

    Example:
        >>> perf = OperatingPerformance(
        ...     fiscal_year=2023,
        ...     currency=Currency.USD,
        ...     revenue_growth_rate=Decimal("0.1"),
        ...     profit_margin_improvement=Decimal("0.02")
        ... )
        >>> print(perf.revenue_growth_rate)
        0.1
    """
    revenue_growth_rate: Optional[Decimal] = None
    profit_margin_improvement: Optional[Decimal] = None
    market_share_change: Optional[Decimal] = None
    customer_retention_rate: Optional[Decimal] = None
    employee_productivity: Optional[Decimal] = None
    operational_efficiency: Optional[Decimal] = None
