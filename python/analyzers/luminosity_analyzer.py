"""AEGIS Wrapper — LuminosityAnalyzer"""
from ._loader import load_uap_class

try:
    LuminosityAnalyzer = load_uap_class("luminosity_analyzer.py", "LuminosityAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load LuminosityAnalyzer: {e}")

    class LuminosityAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "LuminosityAnalyzer"}
