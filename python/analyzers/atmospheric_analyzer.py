"""AEGIS Wrapper — AtmosphericAnalyzer"""
from ._loader import load_uap_class

try:
    AtmosphericAnalyzer = load_uap_class("atmospheric_analyzer.py", "AtmosphericAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load AtmosphericAnalyzer: {e}")

    class AtmosphericAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "AtmosphericAnalyzer"}
