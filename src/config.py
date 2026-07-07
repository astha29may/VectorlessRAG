"""
Configuration Module (Task O-2).

Loads and manages all configurable thresholds.
All configuration is externalized in config/thresholds.yaml (no hardcodes in code).
"""

import json
import os
import logging
from typing import Dict, Any, Optional
from pathlib import Path


class Config:
    """
    Configuration holder for the vectorless RAG system.
    
    Loads defaults, then overrides from YAML and environment variables.
    """
    
    # Default values (all configurable in YAML)
    DEFAULTS = {
        "tree": {
            "max_depth": 3,
            "max_nodes_per_document": 100,
        },
        "search": {
            "max_candidates": 20,
            "scoring": {
                "heading_weight": 0.4,
                "tag_weight": 0.3,
                "lm_weight": 0.3,
            },
        },
        "evidence": {
            "max_chars": 2000,
            "snippet_max_chars": 500,
        },
        "question_analysis": {
            "min_length": 5,
            "max_keywords": 5,
        },
        "acceptance": {
            "retrieval_grounding_threshold": 0.70,
            "evidence_coverage_target": 1.00,
            "p95_latency_target_ms": 12000,
        },
        "lm": {
            "timeout_seconds": 5.0,
            "temperature": 0.0,
            "max_tokens": 500,
        },
        "logging": {
            "level": "INFO",
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "file": "logs/vectorless_rag.log",
        },
    }
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration.
        
        Args:
            config_path: Optional path to config YAML file.
                        Defaults to 'config/thresholds.yaml'
        """
        self.logger = logging.getLogger(__name__)
        self.config_path = config_path or self._default_config_path()
        self.config = self._load_config()
    
    def _default_config_path(self) -> str:
        """Get default config path."""
        return os.path.join(os.path.dirname(__file__), "..", "config", "thresholds.yaml")
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration from file, then override with env vars.
        
        Returns:
            Merged configuration dict
        """
        # Start with defaults
        config = self._deep_copy(self.DEFAULTS)
        
        # Load from YAML if file exists
        if os.path.exists(self.config_path):
            try:
                import yaml
                with open(self.config_path, 'r') as f:
                    yaml_config = yaml.safe_load(f) or {}
                    config = self._deep_merge(config, yaml_config)
                self.logger.info(f"Loaded config from {self.config_path}")
            except ImportError:
                self.logger.warning("PyYAML not available; using defaults and env vars only")
            except Exception as e:
                self.logger.warning(f"Failed to load config from {self.config_path}: {e}")
        
        # Override with environment variables
        config = self._apply_env_overrides(config)
        
        return config
    
    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Override config with environment variables.
        
        Env var format: VECTORLESS_RAG_SECTION_KEY=value
        Example: VECTORLESS_RAG_TREE_MAX_DEPTH=5
        
        Args:
            config: Configuration dict to override
            
        Returns:
            Updated configuration
        """
        for key, value in os.environ.items():
            if key.startswith("VECTORLESS_RAG_"):
                parts = key[15:].lower().split("_")  # Remove prefix, split
                if len(parts) >= 2:
                    section = parts[0]
                    key_name = "_".join(parts[1:])
                    
                    if section in config and isinstance(config[section], dict):
                        # Try to parse as number or boolean
                        try:
                            if value.lower() == "true":
                                config[section][key_name] = True
                            elif value.lower() == "false":
                                config[section][key_name] = False
                            else:
                                # Try int, then float, else string
                                try:
                                    config[section][key_name] = int(value)
                                except ValueError:
                                    try:
                                        config[section][key_name] = float(value)
                                    except ValueError:
                                        config[section][key_name] = value
                        except Exception:
                            pass
        
        return config
    
    def get(self, section: str, key: str, default: Any = None) -> Any:
        """
        Get a config value.
        
        Args:
            section: Config section (e.g., 'tree', 'search')
            key: Key within section
            default: Default value if not found
            
        Returns:
            Config value or default
        """
        return self.config.get(section, {}).get(key, default)
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get an entire config section.
        
        Args:
            section: Section name
            
        Returns:
            Dict with section config
        """
        return self.config.get(section, {})
    
    def get_with_fallback(self, keys_chain: list, default=None) -> Any:
        """
        Try multiple (section, key) tuples in order; return first non-None value or default.
        
        Prevents verbose chaining of multiple get() calls in code.
        
        Args:
            keys_chain: List of (section: str, key: str) tuples to try in order
            default: Fallback value if all keys are None
        
        Returns:
            First non-None value or default
            
        Example:
            config.get_with_fallback([
                ("answer_generation", "temperature"),
                ("lm", "temperature")
            ], 0.0)
        """
        for section, key in keys_chain:
            value = self.get(section, key)
            if value is not None:
                return value
        return default
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Get config as dict (for logging/debugging).
        
        Returns:
            Full configuration dict
        """
        return self._deep_copy(self.config)
    
    def validate(self) -> bool:
        """
        Validate configuration values.
        
        Returns:
            True if valid, False otherwise
            
        Raises:
            ValueError if validation fails
        """
        # Validate weights sum to 1.0
        search_config = self.get_section("search")
        weights = search_config.get("scoring", {})
        weight_sum = (
            weights.get("heading_weight", 0) +
            weights.get("tag_weight", 0) +
            weights.get("lm_weight", 0)
        )
        
        if not (0.99 <= weight_sum <= 1.01):
            raise ValueError(f"Search weights must sum to 1.0; got {weight_sum}")
        
        # Validate acceptance thresholds
        acceptance = self.get_section("acceptance")
        grounding = acceptance.get("retrieval_grounding_threshold", 0.7)
        if not (0.0 <= grounding <= 1.0):
            raise ValueError(f"Grounding threshold must be in [0.0, 1.0]; got {grounding}")
        
        return True
    
    @staticmethod
    def _deep_copy(d: Dict[str, Any]) -> Dict[str, Any]:
        """Deep copy a dict."""
        result = {}
        for key, value in d.items():
            if isinstance(value, dict):
                result[key] = Config._deep_copy(value)
            else:
                result[key] = value
        return result
    
    @staticmethod
    def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deep merge override dict into base dict.
        
        Args:
            base: Base configuration
            override: Override configuration
            
        Returns:
            Merged configuration
        """
        result = Config._deep_copy(base)
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = Config._deep_merge(result[key], value)
            else:
                result[key] = value
        return result


# Global config instance
_config_instance: Optional[Config] = None


def load_config(config_path: Optional[str] = None) -> Config:
    """
    Load (or reload) global configuration.
    
    Args:
        config_path: Optional path to config YAML file
        
    Returns:
        Config instance
    """
    global _config_instance
    _config_instance = Config(config_path)
    return _config_instance


def get_config() -> Config:
    """
    Get the global configuration instance.
    
    Returns:
        Config instance (initializes if not already loaded)
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance

