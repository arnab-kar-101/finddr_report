"""
Core module for FINDDR.

Contains the main report generator and configuration management.
"""

from finddr.core.generator import ResearchReportGenerator
from finddr.core.config import Config

__all__ = [
    "ResearchReportGenerator",
    "Config",
]
