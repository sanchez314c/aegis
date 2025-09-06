"""AEGIS Wrapper — ReconstructionAnalyzer"""
from ._loader import load_uap_class

try:
    ReconstructionAnalyzer = load_uap_class("reconstruction_analyzer.py", "ReconstructionAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load ReconstructionAnalyzer: {e}")

    class ReconstructionAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "ReconstructionAnalyzer"}
