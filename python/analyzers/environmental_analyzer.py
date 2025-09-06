"""AEGIS Wrapper — EnvironmentalAnalyzer"""
from ._loader import load_uap_class

try:
    EnvironmentalAnalyzer = load_uap_class("environmental_analyzer.py", "EnvironmentalAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load EnvironmentalAnalyzer: {e}")

    class EnvironmentalAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "EnvironmentalAnalyzer"}
