"""
Validation utilities for FINDDR.

This module provides validation functions for financial data and reports.
"""

from decimal import Decimal
from typing import Any, List, Dict

from finddr.models.financial import BalanceSheet, IncomeStatement


def validate_balance_sheet_integrity(balance_sheet: BalanceSheet) -> bool:
    """
    Validate that balance sheet balances (assets = liabilities + equity).

    Args:
        balance_sheet: Balance sheet to validate

    Returns:
        True if balanced, False otherwise
    """
    if balance_sheet.total_assets is not None and balance_sheet.total_liabilities_and_equity is not None:
        # Allow for small rounding differences
        diff = abs(balance_sheet.total_assets - balance_sheet.total_liabilities_and_equity)
        return diff < Decimal("0.01")
    return True


def validate_income_statement_integrity(income_statement: IncomeStatement) -> bool:
    """
    Validate income statement relationships.

    Args:
        income_statement: Income statement to validate

    Returns:
        True if consistent, False otherwise
    """
    # Check that gross profit <= revenue
    if (income_statement.revenue is not None and
        income_statement.gross_profit is not None and
        income_statement.revenue != 0):
        if income_statement.gross_profit > income_statement.revenue:
            return False
    return True


def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> List[str]:
    """
    Validate that required fields are present in data.

    Args:
        data: Dictionary to validate
        required_fields: List of required field names

    Returns:
        List of missing field names
    """
    missing_fields = []
    for field in required_fields:
        if field not in data or data[field] is None:
            missing_fields.append(field)
    return missing_fields


def validate_numeric_range(value: Decimal, min_value: Decimal, max_value: Decimal) -> bool:
    """
    Validate that a numeric value is within a specified range.

    Args:
        value: Value to validate
        min_value: Minimum allowed value
        max_value: Maximum allowed value

    Returns:
        True if value is within range, False otherwise
    """
    return min_value <= value <= max_value
