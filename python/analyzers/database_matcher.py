"""AEGIS Wrapper — DatabaseMatcher"""
from ._loader import load_uap_class

try:
    DatabaseMatcher = load_uap_class("database_matcher.py", "DatabaseMatcher")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load DatabaseMatcher: {e}")

    class DatabaseMatcher:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "DatabaseMatcher"}
