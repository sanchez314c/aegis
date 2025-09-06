"""AEGIS Wrapper — LightReconstructionAnalyzer"""
from ._loader import load_uap_class

try:
    LightReconstructionAnalyzer = load_uap_class("light_reconstruction_analyzer.py", "LightReconstructionAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load LightReconstructionAnalyzer: {e}")

    class LightReconstructionAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "LightReconstructionAnalyzer"}
