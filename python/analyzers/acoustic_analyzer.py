"""AEGIS Wrapper — AcousticAnalyzer"""
from ._loader import load_uap_class

try:
    AcousticAnalyzer = load_uap_class("acoustic_analyzer.py", "AcousticAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load AcousticAnalyzer: {e}")

    class AcousticAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "AcousticAnalyzer"}
