"""
Question Answering module for FINDDR.

Contains specialized QA modules for different report sections.
"""

from finddr.qa.base import SectionQA, ReportQuestionAnswering
from finddr.qa.company_overview import CompanyOverviewQA
from finddr.qa.financial_performance import FinancialPerformanceQA
from finddr.qa.business_analysis import BusinessAnalysisQA
from finddr.qa.risk_factors import RiskFactorsQA
from finddr.qa.corporate_governance import CorporateGovernanceQA
from finddr.qa.future_outlook import FutureOutlookQA

__all__ = [
    # Base classes
    "SectionQA",
    "ReportQuestionAnswering",
    # Specialized QA modules
    "CompanyOverviewQA",
    "FinancialPerformanceQA",
    "BusinessAnalysisQA",
    "RiskFactorsQA",
    "CorporateGovernanceQA",
    "FutureOutlookQA",
]
