"""AEGIS Wrapper — MultispectralAnalyzer"""
from ._loader import load_uap_class

try:
    MultispectralAnalyzer = load_uap_class("multispectral_analyzer.py", "MultispectralAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load MultispectralAnalyzer: {e}")

    class MultispectralAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "MultispectralAnalyzer"}
