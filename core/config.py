"""
Configuration management for FINDDR.

This module provides configuration loading and management utilities
for the FINDDR report generation system.
"""

from typing import Dict, Any, Optional
from pathlib import Path
import yaml
import json


class Config:
    """
    Configuration manager for FINDDR system.

    Handles loading and accessing configuration from various sources.
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager.

        Args:
            config_path: Optional path to configuration file
        """
        self.config_data: Dict[str, Any] = {}

        if config_path:
            self.load_from_file(config_path)

    def load_from_file(self, config_path: str) -> None:
        """
        Load configuration from file.

        Args:
            config_path: Path to configuration file (YAML or JSON)
        """
        file_path = Path(config_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(file_path, 'r') as f:
            if file_path.suffix in ['.yaml', '.yml']:
                self.config_data = yaml.safe_load(f)
            elif file_path.suffix == '.json':
                self.config_data = json.load(f)
            else:
                raise ValueError(f"Unsupported configuration file format: {file_path.suffix}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key.

        Args:
            key: Configuration key (supports dot notation for nested keys)
            default: Default value if key not found

        Returns:
            Configuration value or default

        Example:
            >>> config = Config()
            >>> value = config.get('rag.vector.embedding_model', 'default-model')
        """
        keys = key.split('.')
        value = self.config_data

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any) -> None:
        """
        Set configuration value.

        Args:
            key: Configuration key (supports dot notation for nested keys)
            value: Value to set
        """
        keys = key.split('.')
        config = self.config_data

        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

    def to_dict(self) -> Dict[str, Any]:
        """
        Get configuration as dictionary.

        Returns:
            Configuration dictionary
        """
        return self.config_data
