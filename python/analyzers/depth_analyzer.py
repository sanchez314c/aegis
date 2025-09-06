"""AEGIS Wrapper — DepthAnalyzer"""
from ._loader import load_uap_class

try:
    DepthAnalyzer = load_uap_class("depth_analyzer.py", "DepthAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load DepthAnalyzer: {e}")

    class DepthAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "DepthAnalyzer"}
